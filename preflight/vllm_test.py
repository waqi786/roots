import sys, time, json, math, requests
from concurrent.futures import ThreadPoolExecutor
url, name, tag = sys.argv[1], sys.argv[2], sys.argv[3]
H = {"Content-Type": "application/json"}
def chat(msgs, **kw):
    r = requests.post(url + "/v1/chat/completions", headers=H, json={"model": name, "messages": msgs, **kw}, timeout=600)
    r.raise_for_status()
    return r.json()
out = {"tag": tag}
j = chat([{"role": "user", "content": "In one sentence, what is gradient descent?"}], max_tokens=60, temperature=0)
out["sample"] = j["choices"][0]["message"]["content"]
j = chat([{"role": "user", "content": "Premise: The paper trains a transformer on protein sequences.\nHypothesis: The paper studies protein modelling.\nDoes the premise entail the hypothesis? Answer Yes or No."}],
         max_tokens=1, temperature=0, logprobs=True, top_logprobs=10)
tl = j["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
py = sum(math.exp(t["logprob"]) for t in tl if t["token"].strip().lower() == "yes")
pn = sum(math.exp(t["logprob"]) for t in tl if t["token"].strip().lower() == "no")
out["p_yes"] = round(py / max(py + pn, 1e-9), 4)
j = chat([{"role": "user", "content": "Name one topic in machine learning."}], max_tokens=20, temperature=0.8, n=4)
out["n4_distinct"] = len({c["message"]["content"] for c in j["choices"]})
filler = " ".join(["We study representation learning for graphs with message passing and evaluate on standard benchmarks."] * 45)
def one(i):
    t = time.time()
    j = chat([{"role": "user", "content": f"Paper {i}: {filler}\nSummarize the shared research topic in 40 words."}], max_tokens=80, temperature=0)
    return j["usage"]["prompt_tokens"], j["usage"]["completion_tokens"]
t = time.time()
with ThreadPoolExecutor(96) as ex:
    res = list(ex.map(one, range(384)))
dt = time.time() - t
out["throughput"] = {"requests": len(res), "seconds": round(dt, 1), "req_per_s": round(len(res) / dt, 2),
                     "prompt_tok_per_s": round(sum(a for a, b in res) / dt), "gen_tok_per_s": round(sum(b for a, b in res) / dt)}
print("VLLM_TEST " + json.dumps(out), flush=True)
