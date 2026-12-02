"""vLLM server management, a cached concurrent client, and judge helpers.

Every finished LLM call is appended to a JSONL cache immediately, so an interrupted job
resumes exactly where it stopped without repeating any call.
"""
import os, sys, json, time, math, re, threading, subprocess, random, socket
from concurrent.futures import ThreadPoolExecutor
import requests
from common import PROJ, CFG, D_CACHE, log, sha1, STOP, StopRequested, FAKE_VLLM

MODELS = CFG["models"]
SERVER_SPECS = {
    # name: (model key, tensor parallel, gpus, client concurrency)
    "judge_a": ("judge", 2, "0,1", 160),
    "judge_b": ("judge", 2, "2,3", 160),
    "writer_0": ("writer", 1, "0", 128),
    "writer_1": ("writer", 1, "1", 128),
    "writer_2": ("writer", 1, "2", 128),
    "writer_3": ("writer", 1, "3", 128),
    "cross_2": ("cross", 1, "2", 128),
    "small_3": ("small", 1, "3", 128),
    "large_a": ("large", 2, "0,1", 96),
}


def _port(name):
    base = 20000 + (int(os.environ.get("SLURM_JOB_ID", "7")) % 15000)
    return base + list(SERVER_SPECS).index(name) * 7 + 1


class ServerManager:
    def __init__(self):
        self.procs = {}
        self.revive_lock = threading.Lock()
        self.revivals = 0

    def revive(self, name):
        """Restart a server that died in the middle of a stage (called by client threads; only one restarts it)."""
        with self.revive_lock:
            if name not in self.procs or self.procs[name][0].poll() is None:
                return
            if self.revivals >= 6:
                raise RuntimeError(f"server {name} keeps dying; giving up")
            self.revivals += 1
            log(f"server {name} died during the stage: restarting it")
            self.stop(name)
            self._start(name)
            self._wait(name)

    def url(self, name):
        return f"http://127.0.0.1:{_port(name)}"

    def alive(self, name):
        p = self.procs[name][0]
        if p.poll() is not None:
            return False
        try:
            return requests.get(self.url(name) + "/health", timeout=10).status_code == 200
        except Exception:
            return False

    def ensure(self, names):
        names = list(names)
        for n in list(self.procs):
            if n not in names or not self.alive(n):
                if n in names:
                    log(f"server {n} is not healthy: restarting it")
                self.stop(n)
        todo = [n for n in names if n not in self.procs]
        if todo:
            time.sleep(10)  # let the GPUs release memory of servers that were just stopped
        for n in todo:
            self._start(n)
        for n in todo:
            try:
                self._wait(n)
            except StopRequested:
                raise
            except Exception as e:
                log(f"server {n} failed to start ({e}); retrying once in 30 s")
                self.stop(n)
                time.sleep(30)
                self._start(n)
                self._wait(n)

    def _start(self, name):
        key, tp, gpus, _ = SERVER_SPECS[name]
        model = MODELS[key]
        port = _port(name)
        logf = open(os.path.join(PROJ, "logs", f"vllm_{name}_{os.environ.get('SLURM_JOB_ID', 'local')}.log"), "a")
        env = dict(os.environ)
        env["CUDA_VISIBLE_DEVICES"] = gpus
        env["HF_HUB_OFFLINE"] = "1"
        env["VLLM_CACHE_ROOT"] = os.path.join(PROJ, "cache", "vllm", name)
        if FAKE_VLLM:
            cmd = [sys.executable, os.path.join(PROJ, "src", "fake_server.py"), str(port), name]
        else:
            cmd = ["vllm", "serve", model, "--tensor-parallel-size", str(tp), "--max-model-len", "8192",
                   "--gpu-memory-utilization", "0.90", "--port", str(port), "--served-model-name", name]
        log(f"starting server {name}: {model} tp={tp} gpus={gpus} port={port}")
        self.procs[name] = (subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, env=env, start_new_session=True), logf, time.time())

    def _wait(self, name, timeout=1500):
        p, logf, t0 = self.procs[name]
        while time.time() - t0 < timeout:
            if STOP["flag"]:
                raise StopRequested()
            if p.poll() is not None:
                raise RuntimeError(f"server {name} exited during start (code {p.returncode}); see logs/vllm_{name}_*.log")
            try:
                if requests.get(self.url(name) + "/health", timeout=5).status_code == 200:
                    log(f"server {name} ready after {time.time() - t0:.0f}s")
                    return
            except Exception:
                pass
            time.sleep(5)
        raise RuntimeError(f"server {name} not ready after {timeout}s")

    def stop(self, name):
        if name not in self.procs:
            return
        p, logf, _ = self.procs.pop(name)
        try:
            os.killpg(os.getpgid(p.pid), 15)
            p.wait(timeout=60)
        except Exception:
            try:
                os.killpg(os.getpgid(p.pid), 9)
            except Exception:
                pass
        logf.close()
        log(f"stopped server {name}")
        time.sleep(3)

    def stop_all(self):
        for n in list(self.procs):
            self.stop(n)


SM = ServerManager()


class Cache:
    """Append-only JSONL cache, one file per namespace."""
    def __init__(self, ns):
        self.path = os.path.join(D_CACHE, ns + ".jsonl")
        self.d = {}
        self.lock = threading.Lock()
        if os.path.exists(self.path):
            with open(self.path) as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        self.d[r["k"]] = r["v"]
                    except Exception:
                        pass  # a half-written last line after a kill is simply skipped
        self.f = open(self.path, "a", buffering=1)

    def get(self, k):
        return self.d.get(k)

    def put(self, k, v):
        with self.lock:
            self.d[k] = v
            self.f.write(json.dumps({"k": k, "v": v}) + "\n")

    def close(self):
        try:
            self.f.close()
        except Exception:
            pass


_YES = {"yes", "y", "true"}
_NO = {"no", "n", "false"}


def _norm_tok(t):
    return re.sub(r"[^a-z]", "", t.lower())


class LLM:
    """Concurrent cached client. role -> list of server names (round-robin)."""
    def __init__(self, ns, roles):
        self.cache = Cache(ns)
        self.roles = roles
        self.rr = {r: 0 for r in roles}
        self.ex = {r: ThreadPoolExecutor(max_workers=sum(SERVER_SPECS[s][3] for s in v)) for r, v in roles.items()}
        self.lock = threading.Lock()
        self.pending = 0
        self.cv = threading.Condition()
        self.errors = 0
        self.calls = 0
        self.hits = 0
        self.t_last = time.time()

    def _server(self, role):
        with self.lock:
            v = self.roles[role]
            s = v[self.rr[role] % len(v)]
            self.rr[role] += 1
        return s

    def _post(self, server, body):
        url = SM.url(server) + "/v1/chat/completions"
        body = dict(body, model=server)
        delay = 2
        for attempt in range(8):
            if STOP["flag"]:
                raise StopRequested()
            try:
                r = requests.post(url, json=body, timeout=900)
                if r.status_code == 200:
                    return r.json()
                if r.status_code == 400:  # prompt too long or bad request: give up on this item
                    return {"error": r.text[:300]}
            except requests.RequestException:
                SM.revive(server)
            time.sleep(delay)
            delay = min(delay * 2, 60)
        return {"error": "max retries"}

    def _key(self, role, messages, params):
        return sha1(json.dumps([MODELS[SERVER_SPECS[self.roles[role][0]][0]], messages, params], sort_keys=True))

    def call(self, role, kind, messages, params):
        """kind: 'gen' -> list[str]; 'yes' -> float or None; 'ab' -> P(first option) using given tokens."""
        k = self._key(role, messages, dict(params, kind=kind))
        v = self.cache.get(k)
        if v is not None:
            self.hits += 1
            return v
        body = {"messages": messages}
        if kind == "gen":
            body.update(max_tokens=params.get("max_tokens", 80), temperature=params.get("temperature", 0.0),
                        top_p=params.get("top_p", 1.0), n=params.get("n", 1))
        else:
            body.update(max_tokens=1, temperature=0.0, logprobs=True, top_logprobs=20)
        j = self._post(self._server(role), body)
        self.calls += 1
        if "error" in j:  # failures are not cached, so a resumed job retries them
            self.errors += 1
            return [] if kind == "gen" else -1.0
        if kind == "gen":
            v = [clean_out(c["message"]["content"]) for c in j["choices"]]
        elif kind == "pick":
            v = parse_pick(j, params["options"])
        else:
            v = parse_choice(j, params.get("options", ("yes", "no")))
        self.cache.put(k, v)
        return v

    # ------------- async interface with callbacks -------------
    def submit(self, role, kind, messages, params, cb=None):
        with self.cv:
            self.pending += 1

        def run():
            try:
                v = self.call(role, kind, messages, params)
                if cb is not None:
                    cb(v)
            except StopRequested:
                pass
            except Exception as e:
                log(f"task error: {e}")
                self.errors += 1
            finally:
                with self.cv:
                    self.pending -= 1
                    self.cv.notify_all()
        self.ex[role].submit(run)

    def wait(self, label="", total=None):
        last = time.time()
        with self.cv:
            while self.pending > 0:
                self.cv.wait(timeout=10)
                if time.time() - last > 120:
                    last = time.time()
                    log(f"  {label}: pending {self.pending:,} | api calls {self.calls:,} | cache hits {self.hits:,} | errors {self.errors}")
        if STOP["flag"]:
            raise StopRequested()

    def map(self, role, kind, items, label=""):
        """items: list of (messages, params). Returns list of results in order."""
        out = [None] * len(items)

        def mk(i):
            def cb(v):
                out[i] = v
            return cb
        for i, (m, p) in enumerate(items):
            self.submit(role, kind, m, p, mk(i))
        self.wait(label, len(items))
        return out

    def close(self):
        for e in self.ex.values():
            e.shutdown(wait=False, cancel_futures=True)
        self.cache.close()


def clean_out(t):
    t = (t or "").strip()
    t = re.sub(r"^(\*\*)?(statement|topic statement|answer|label|topic|shared topic|parent topic|output)(\*\*)?\s*[:\-]\s*", "", t, flags=re.I)
    t = t.strip().strip('"').strip("'").strip("*").strip()
    return t


def parse_choice(j, options):
    """Probability of options[0] vs options[1] from top logprobs of the first generated token."""
    try:
        c = j["choices"][0]
        tl = c["logprobs"]["content"][0]["top_logprobs"]
    except Exception:
        return -1.0
    a, b = options
    pa = sum(math.exp(t["logprob"]) for t in tl if _norm_tok(t["token"]) == a)
    pb = sum(math.exp(t["logprob"]) for t in tl if _norm_tok(t["token"]) == b)
    if pa + pb <= 1e-6:
        txt = _norm_tok(c.get("message", {}).get("content") or "")
        if txt.startswith(a):
            return 1.0
        if txt.startswith(b):
            return 0.0
        return -1.0  # unparsed
    return pa / (pa + pb)


def parse_pick(j, options):
    """Index of the most probable option among single-token options (e.g. '1'..'5'), from the first token's top logprobs."""
    try:
        c = j["choices"][0]
        tl = c["logprobs"]["content"][0]["top_logprobs"]
    except Exception:
        return -1
    probs = [0.0] * len(options)
    for t in tl:
        tok = re.sub(r"[^a-z0-9]", "", t["token"].lower())
        for k, o in enumerate(options):
            if tok == o:
                probs[k] += math.exp(t["logprob"])
    if max(probs) <= 1e-6:
        txt = re.sub(r"[^a-z0-9]", "", (c.get("message", {}).get("content") or "").lower())
        for k, o in enumerate(options):
            if txt.startswith(o):
                return k
        return -1
    return int(max(range(len(options)), key=lambda k: probs[k]))


def msgs(system, user):
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ---------------- shared prompts ----------------
SYS_NLI = ("You are a careful scientific entailment judge. Decide whether a topic statement is a correct description of a given text. "
           "A statement may be more general than the text, but it must not claim anything the text does not support. "
           "Reply with exactly one word: Yes or No.")


def entail_msgs(premise, hypothesis):
    # premise first so that several hypotheses share the cached prompt prefix
    return msgs(SYS_NLI, f"Text:\n{premise}\n\nTopic statement:\n{hypothesis}\n\n"
                         f"Is the topic statement a correct description of the text (possibly more general)? Answer Yes or No.")


def faith_msgs(desc, paper):
    return msgs(SYS_NLI, f"Topic statement:\n{desc}\n\nPaper:\n{paper}\n\n"
                         f"Does this paper fall under the research topic described by the statement? Answer Yes or No.")


def info_msgs(desc, paper):
    return msgs(SYS_NLI, f"Topic statement:\n{desc}\n\nPaper:\n{paper}\n\n"
                         f"Does the statement capture this paper's specific research problem or approach, not only its broad field? Answer Yes or No.")


YES = {"options": ("yes", "no")}
