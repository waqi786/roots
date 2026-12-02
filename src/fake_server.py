"""Tiny OpenAI-compatible stand-in for vLLM, used only for offline testing (FAKE_VLLM=1)."""
import sys, json, math, random, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

port, name = int(sys.argv[1]), sys.argv[2]
rng = random.Random(port)


def words(t):
    return set(re.findall(r"[a-z]{4,}", t.lower()))


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send({"ok": True})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(n))
        user = req["messages"][-1]["content"]
        if req.get("logprobs"):
            if "Answer A or B" in user:
                p = rng.random()
                toks = [("A", p), ("B", 1 - p)]
            elif "number 1-5" in user:
                toks = [(str(rng.randint(1, 5)), 0.9), ("1", 0.05)]
            else:
                parts = re.split(r"\n\n", user)
                a, b = words(parts[0]), words(" ".join(parts[1:]))
                ov = len(a & b) / max(1, min(len(a), len(b)))
                p = min(0.98, max(0.02, 0.15 + 2.5 * ov + rng.uniform(-0.15, 0.15)))
                toks = [("Yes", p), ("No", 1 - p)]
            top = [{"token": t, "logprob": math.log(max(q, 1e-9))} for t, q in toks]
            self._send({"choices": [{"message": {"content": toks[0][0]}, "logprobs": {"content": [{"token": toks[0][0], "top_logprobs": top}]}}],
                        "usage": {"prompt_tokens": len(user) // 4, "completion_tokens": 1}})
            return
        outs = []
        for i in range(req.get("n", 1)):
            if "number 1-5" in user:
                txt = str(rng.randint(1, 5))
            elif "W:" in user and "S:" in user:
                w = sorted(rng.sample(range(1, 12), rng.randint(1, 3)))
                s = sorted(rng.sample(range(1, 9), rng.randint(0, 2)))
                txt = f"W: {', '.join(map(str, w)) or '0'}\nS: {', '.join(map(str, s)) or '0'}"
            elif "category numbers" in user:
                txt = ", ".join(map(str, sorted(rng.sample(range(1, 12), 3))))
            elif "topic label" in user.lower():
                txt = " ".join(rng.sample(sorted(words(user)) or ["topic"], min(3, len(words(user)) or 1))).title()
            else:
                ws = sorted(words(user))
                txt = "Methods for " + " ".join(rng.sample(ws, min(8, len(ws)))) + " in machine learning."
            outs.append({"message": {"content": txt}})
        self._send({"choices": outs, "usage": {"prompt_tokens": len(user) // 4, "completion_tokens": 30}})


ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
