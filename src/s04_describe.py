"""Stage 4: write an entailment-checked description for every internal node of the tree, bottom-up.

For each node: best-of-N drafts from the writer; the judge scores whether each draft is entailed by BOTH children;
from level 3 up the judge also scores the draft against the nearest outside node (hard negative) and too-generic
drafts are penalised; failed nodes get a feedback rewrite; finally a short label is written. Dual description =
entailed core statement + an index of the subtopics two levels below.
"""
import os, re, time, threading
import numpy as np
import pandas as pd
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, clip_words, res_update, rnd, STOP, StopRequested, check_stop
from treelib import Hier, level_partitions
from llm import LLM, msgs, entail_msgs, YES

SYS_W = ("You write precise research-topic statements for a hierarchical map of all ICLR 2027 submissions. Each statement must be true "
         "for every input it summarizes and as specific as that allows.")
BAN = re.compile(r"^(this work|this paper|these papers|these works|both papers|both works|both inputs|the papers|papers|research|studies)\s+(on|that|about|which|in)?\s*", re.I)


def word_limit(L):
    return 35 if L <= 2 else 30 if L <= 6 else 25 if L <= 10 else 20


def clean_draft(t, w):
    t = (t or "").strip().split("\n")[0].strip()
    t = BAN.sub("", t).strip()
    if t:
        t = t[0].upper() + t[1:]
    ws = t.split()
    if len(ws) > w + 15:
        t = " ".join(ws[: w + 15])
    if t and t[-1] not in ".!?":
        t += "."
    return t


def nz(x):
    return 0.0 if (x is None or x < 0) else float(x)


# LEVEL_AWARE_PATCH: port of the NeurIPS level-aware prompt experiment (env SUMMARY_PROMPT=level_aware)
LEVEL_OLD = ("name the shared problem, setting, data or method family as specifically as possible; prefer what is "
             "common over what is unique to one input;")


def level_text(L, size, w):
    """Level guidance for a node at level L (the NeurIPS code calls this level_idx = L - 1). Levels 1-2 keep the default prompt."""
    k = L - 1
    if k < 2:
        return None
    n = max(size // 2, 1)
    if k <= 4:
        scope = "the shared research problem or family of methods (a sub-field)"
        detail = "Drop specific model names, datasets, numbers and results."
    elif k <= 7:
        scope = "the broad research area that both groups belong to"
        detail = "Do not name specific techniques, models or datasets unless BOTH A and B are centrally about them."
    else:
        scope = f"the most general research theme that both groups share, in at most {min(w, 25)} words"
        detail = "Do not list techniques or methods as examples; describe the theme itself."
    return (f"it must describe {scope}. Input A and Input B each already summarize a group of about {n} submissions. "
            f"{detail} Give A and B equal weight: the statement must fit both groups, not mainly one of them;")


def main():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N = H.N
    C = l2n(H.aggregate(X).astype(np.float32))
    titles = P.paper_title.fillna("").astype(str).tolist()
    ptext = [f"Title: {t}\nAbstract: {clip_words(a, 230)}" for t, a in zip(titles, P.paper_abstract.fillna("").astype(str))]
    parts = level_partitions(H)
    Lmax = int(H.level.max())
    core, label = {}, {}
    rec = {}
    nd, minL, lam = CFG["n_drafts"], CFG["outsider_select_min_level"], CFG["outsider_penalty"]
    llm = LLM("describe", {"writer": ["writer_2", "writer_3"], "judge": ["judge_a"]})

    def text(v):
        return ptext[v] if v < N else core[v]

    stop_flag = threading.Event()

    def saver():
        while not stop_flag.wait(900):  # checkpoint every 15 minutes
            try:
                jdump({"done_nodes": len(core), "time": time.strftime("%Y-%m-%d %H:%M:%S")}, os.path.join(PROJ, "state", "describe_progress.json"))
                log(f"checkpoint: {len(core):,} node descriptions so far (all LLM calls are already on disk)")
            except Exception:
                pass
    th = threading.Thread(target=saver, daemon=True)
    th.start()
    try:
        for L in range(1, Lmax + 1):
            t0 = time.time()
            nodes = np.where(H.level == L)[0]
            nodes = nodes[nodes >= N]
            w = word_limit(L)
            # hard negative: nearest node among those available at the previous level, excluding the node's own children
            outs = {}
            if L >= minL:
                Rprev = np.unique(parts[L - 1][1]) if L - 1 in parts else np.arange(N)
                CR = C[Rprev]
                for s in range(0, len(nodes), 2048):
                    blk = nodes[s:s + 2048]
                    Sm = C[blk] @ CR.T
                    for r, v in enumerate(blk):
                        for ch in (H.left[v], H.right[v]):
                            j = np.searchsorted(Rprev, ch)
                            if j < len(Rprev) and Rprev[j] == ch:
                                Sm[r, j] = -9
                        j = int(np.argmax(Sm[r]))
                        if Sm[r, j] > -9:  # the top levels may have no other node left
                            outs[int(v)] = int(Rprev[j])
            done = threading.Event()
            lock = threading.Lock()
            remaining = {"n": len(nodes)}

            def finish(v, best):
                rec[v].update(best)
                core[v] = best["core"]

                def got_label(o):
                    lab = (o[0] if o else "").split("\n")[0].strip().strip(".").strip('"')[:80]
                    label[v] = lab or " ".join(core[v].split()[:5])
                    rec[v]["label"] = label[v]
                llm.submit("writer", "gen", msgs("You name research topics concisely.",
                                                 f"Research topic: {core[v]}\n\nGive a short topic label of 2 to 6 words (title case, no final punctuation). Output only the label."),
                           {"max_tokens": 16, "temperature": 0.0}, got_label)

            def judge_drafts(v, drafts, after):
                a, b = int(H.left[v]), int(H.right[v])
                o = outs.get(v)
                premises = [text(a), text(b)] + ([text(o)] if o is not None else [])
                res = {}
                need = len(drafts) * len(premises)
                if need == 0:
                    after({})
                    return
                cnt = {"n": 0}

                def mk(i, j):
                    def cb(p):
                        with lock:
                            res[(i, j)] = p
                            cnt["n"] += 1
                            last = cnt["n"] == need
                        if last:
                            after(res)
                    return cb
                for j, prem in enumerate(premises):  # premise-major order lets the server reuse the cached prefix
                    for i, d in enumerate(drafts):
                        llm.submit("judge", "yes", entail_msgs(prem, d), YES, mk(i, j))

            def score_set(drafts, res, has_out):
                best = None
                for i, d in enumerate(drafts):
                    e1, e2 = res.get((i, 0), -1), res.get((i, 1), -1)
                    po = res.get((i, 2), -1) if has_out else -1
                    s = min(nz(e1), nz(e2)) - (lam * nz(po) if has_out else 0.0)
                    cand = {"core": d, "e1": e1, "e2": e2, "p_out": po, "score": s}
                    if best is None or s > best["score"]:
                        best = cand
                return best

            def start(v):
                a, b = int(H.left[v]), int(H.right[v])
                kind = "papers" if (a < N and b < N) else ("research topics" if (a >= N and b >= N) else "inputs (a paper and a research topic)")
                ground = ""
                if H.size[v] >= 4:
                    mem = np.array(H.leaves_of(v))
                    top = mem[np.argsort(-(X[mem] @ C[v]))[:6]]
                    ground = "Representative submission titles under this parent:\n" + "\n".join(f"- {titles[i]}" for i in top) + "\n\n"
                user = (f"Two {kind} are merged into one parent topic covering {H.size[v]} submissions.\n\nInput A:\n{text(a)}\n\nInput B:\n{text(b)}\n\n"
                        f"{ground}Write one sentence of at most {w} words that states the research topic shared by A and B. Requirements: it must be "
                        f"true for both A and B; name the shared problem, setting, data or method family as specifically as possible; prefer what is "
                        f"common over what is unique to one input; no citations, no numbers, and do not start with 'This work' or 'These papers'. "
                        f"Output only the sentence.")
                if os.environ.get("SUMMARY_PROMPT", CFG.get("summary_prompt", "default")) == "level_aware":
                    lt = level_text(L, int(H.size[v]), w)
                    if lt is not None:
                        assert LEVEL_OLD in user, "prompt wording changed, level-aware patch cannot apply"
                        user = user.replace(LEVEL_OLD, lt)
                rec[v] = {"id": int(v), "level": L, "size": int(H.size[v]), "children": [a, b], "outsider": outs.get(v)}

                def got_drafts(o):
                    drafts = list(dict.fromkeys(clean_draft(t, w) for t in (o or []) if t and t.strip()))
                    if not drafts:
                        drafts = [clean_draft(titles[a] if a < N else core[a], w)]
                    rec[v]["drafts"] = drafts
                    rec[v]["n_unique_drafts"] = len(drafts)
                    has_out = outs.get(v) is not None

                    def after1(res):
                        best = score_set(drafts, res, has_out)
                        best["rewritten"] = False
                        if min(nz(best["e1"]), nz(best["e2"])) >= CFG["rewrite_below"]:
                            finish(v, best)
                            return
                        fb = user + f"\n\nA previous attempt was judged NOT true for one of the inputs: \"{best['core']}\". Write a new statement that is true for both inputs; broaden only as much as needed."

                        def got_rew(o2):
                            d2 = list(dict.fromkeys(clean_draft(t, w) for t in (o2 or []) if t and t.strip()))
                            if not d2:
                                finish(v, best)
                                return

                            def after2(res2):
                                b2 = score_set(d2, res2, has_out)
                                if b2 is not None and b2["score"] > best["score"]:
                                    b2["rewritten"] = True
                                    finish(v, b2)
                                else:
                                    finish(v, best)
                            judge_drafts(v, d2, after2)
                        llm.submit("writer", "gen", msgs(SYS_W, fb), {"max_tokens": 90, "temperature": 0.7, "top_p": 0.95, "n": 2}, got_rew)
                    judge_drafts(v, drafts, after1)
                llm.submit("writer", "gen", msgs(SYS_W, user), {"max_tokens": 90, "temperature": 0.8, "top_p": 0.95, "n": nd}, got_drafts)

            for v in nodes:
                start(int(v))
            llm.wait(f"level {L} ({len(nodes):,} nodes)")
            missing = [int(v) for v in nodes if int(v) not in core]
            if missing:
                if STOP["flag"]:
                    raise StopRequested()
                raise RuntimeError(f"level {L}: {len(missing)} nodes without description")
            lv = [rec[int(v)] for v in nodes]
            em = np.mean([min(nz(r["e1"]), nz(r["e2"])) for r in lv])
            log(f"level {L}: {len(nodes):,} nodes described in {time.time() - t0:.0f}s | mean min-entailment {em:.3f} | "
                f"rewritten {sum(r['rewritten'] for r in lv):,} | api calls {llm.calls:,} cache hits {llm.hits:,} errors {llm.errors}")
            jdump({"levels_done": L, "nodes": len(core)}, os.path.join(PROJ, "state", "describe_progress.json"))
    finally:
        stop_flag.set()
        llm.close()

    # ---------- dual description: subtopic index from the labels two levels below ----------
    def short_title(i):
        return " ".join(titles[i].split()[:8])
    for v, r in rec.items():
        subs = []
        for c in r["children"]:
            if c < N:
                subs.append(short_title(c))
            else:
                for g in (H.left[c], H.right[c]):
                    subs.append(short_title(int(g)) if g < N else label.get(int(g), ""))
        subs = [s for s in subs if s]
        r["index"] = "; ".join(subs[:4])
        r["dual"] = f"{r['core']} Subtopics: {r['index']}." if r["level"] >= 3 else r["core"]
    out = [rec[v] for v in sorted(rec)]
    jdump(out, os.path.join(O["llm"], "descriptions.json"), indent=None)
    D = pd.DataFrame([{k: r.get(k) for k in ["id", "level", "size", "core", "label", "e1", "e2", "p_out", "score", "rewritten", "n_unique_drafts"]} for r in out])
    for c in ["e1", "e2", "p_out"]:
        D[c] = pd.to_numeric(D[c], errors="coerce").where(lambda s: s >= 0)
    D["entail_min"] = D[["e1", "e2"]].min(axis=1)
    D["words"] = D.core.str.split().str.len()
    D.to_csv(os.path.join(O["llm"], "descriptions.csv"), index=False)
    per = D.groupby("level").agg(nodes=("id", "size"), words=("words", "mean"), entail_min=("entail_min", "mean"), entail_mean=("e1", "mean"),
                                 p_outsider=("p_out", "mean"), rewritten=("rewritten", "mean"), unique_drafts=("n_unique_drafts", "mean")).reset_index()
    per.to_csv(os.path.join(O["llm"], "describe_per_level.csv"), index=False)
    root = int(H.root)
    res_update("describe", {"n_nodes": len(out), "mean_entail_min": rnd(D.entail_min.mean()), "share_entail_min_ge_0.5": rnd((D.entail_min >= 0.5).mean()),
                            "rewritten_share": rnd(D.rewritten.mean()), "root_description": rec[root]["core"], "root_label": rec[root].get("label"),
                            "per_level": per.round(4).to_dict(orient="records")})
    log(f"descriptions saved: {len(out):,} nodes; root: {rec[root]['core']}")


if __name__ == "__main__":
    main()
