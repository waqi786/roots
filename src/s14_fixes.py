"""Stage 14: quality upgrades after the first full run.

(1) Top-of-tree descriptions (topics with >= 128 papers) are rewritten bottom-up by the 72B model from the child
    statements, the subtopic labels below them and representative titles; the 32B judge scores every candidate
    (including the old statement) on entailment by both children, fit to member papers and NON-fit to nearby
    outside papers. A statement is replaced only when the new one scores higher.
(2) Description evaluation gets three kinds of outside papers: nearest to the topic centre (hardest), from the
    neighbouring branch ("cousin"), and random. Membership AUC is reported for all three.
(3) Odd-one-out (intrusion) test re-scored from the answer-token probabilities of options 1-5 (the first run cut
    answers off before the digit).
(4) LLM navigation re-run with the new top descriptions.
(5) Judge validation ladder repeated with cousin and random outside papers.
"""
import os, re, shutil, time
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, clip_words, res_update, rnd
from treelib import Hier, level_partitions
from llm import LLM, SM, msgs, entail_msgs, faith_msgs, info_msgs, YES
from s05_evaluate import pick_member_outsider, leaf_intervals, boot_ci, tokset

TOPMIN = 128
BANNED = ("advanced", "complex environments", "enhancing", "enhance", "various", "novel", "cutting-edge")


def backup(path):
    if os.path.exists(path):
        b = path.replace(".", "_v1.", 1) if "." in os.path.basename(path) else path + "_v1"
        b = os.path.join(os.path.dirname(path), os.path.basename(path).rsplit(".", 1)[0] + "_v1." + path.rsplit(".", 1)[1])
        if not os.path.exists(b):
            shutil.copy(path, b)


def nz(x):
    return 0.0 if (x is None or x < 0) else float(x)


def main():
    t0 = time.time()
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N, M = H.N, H.M
    C = l2n(H.aggregate(X).astype(np.float32))
    dpath = os.path.join(O["llm"], "descriptions.json")
    backup(dpath)   # the first run keeps the original descriptions as descriptions_v1.json
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions_v1.json"))}   # always start from the original: reruns are idempotent
    titles = P.paper_title.fillna("").astype(str).tolist()
    ptext = [f"Title: {t}\nAbstract: {clip_words(a, 230)}" for t, a in zip(titles, P.paper_abstract.fillna("").astype(str))]
    pos, lo, hi = leaf_intervals(H)
    rng = np.random.default_rng(SEED + 14)

    def members(v):
        return np.array(H.leaves_of(v))

    def sibling(v):
        p = H.parent[v]
        if p < 0:
            return -1
        return int(H.right[p]) if int(H.left[p]) == v else int(H.left[p])

    def cousin_leaves(v, k, rr):
        """k random papers from the neighbouring branch: the sibling of the node's parent (falls back to any outside paper)."""
        p = H.parent[v]
        u = sibling(int(p)) if p >= 0 else -1
        pool = members(u) if u >= 0 else None
        if pool is None or len(pool) == 0:
            return random_outside(v, k, rr)
        return [int(x) for x in rr.choice(pool, min(k, len(pool)), replace=False)]

    def random_outside(v, k, rr):
        out = []
        if hi[v] - lo[v] + 1 >= N:   # the root has no outside papers
            return out
        while len(out) < k:
            x = int(rr.integers(N))
            if pos[x] < lo[v] or pos[x] > hi[v]:
                out.append(x)
        return out

    # ====================================================== (1) top-of-tree descriptions
    SM.ensure(["large_a", "judge_b"])
    llm = LLM("fixes_top", {"writer": ["large_a"], "judge": ["judge_b"]})
    top = sorted([v for v in R if R[v]["size"] >= TOPMIN], key=lambda v: (H.level[v], v))
    log(f"(1) rewriting the descriptions of {len(top)} top topics (>= {TOPMIN} papers), bottom-up")
    levels = sorted({int(H.level[v]) for v in top})
    n_replaced = 0
    for L in levels:
        nodes = [v for v in top if int(H.level[v]) == L]
        drafts, scores = {}, {}
        prompts = {}
        for v in nodes:
            a, b = int(H.left[v]), int(H.right[v])

            def desc_of(c):
                if c < N:
                    return titles[c]
                r = R[c]
                subs = []
                for g in (H.left[c], H.right[c]):
                    g = int(g)
                    if g >= 0:
                        subs.append(titles[g] if g < N else R[g].get("label", ""))
                return f"{r.get('label', '')}: {r['core']}" + (f" (subtopics: {'; '.join(s for s in subs if s)})" if subs else "")
            mem = members(v)
            cen = mem[np.argsort(-(X[mem] @ C[v]))[:15]]
            user = (f"A parent research topic covers {R[v]['size']:,} ICLR 2027 submissions. It merges two child topics:\n\n"
                    f"Child A: {desc_of(a)}\n\nChild B: {desc_of(b)}\n\nRepresentative submission titles under the parent:\n" +
                    "\n".join(f"- {titles[i]}" for i in cen) +
                    "\n\nWrite ONE sentence of at most 25 words that names the research area shared by both children. It must be true for "
                    "every subtopic above. Name the concrete shared problem, data type or method family (for example 'reinforcement learning "
                    "for language-model reasoning'), not vague praise. Avoid filler words such as 'advanced', 'enhancing', 'complex "
                    "environments' or 'various'. Do not mention security, efficiency or any theme unless both children are about it. "
                    "Output only the sentence.")
            prompts[v] = user

            def mk(v):
                def cb(o):
                    drafts[v] = [re.sub(r"\s+", " ", t).strip().strip('"') for t in (o or []) if t and t.strip()]
                return cb
            llm.submit("writer", "gen", msgs("You write precise, factual research-topic statements for a map of a machine learning conference.", user),
                       {"max_tokens": 80, "temperature": 0.8, "top_p": 0.95, "n": 4}, mk(v))
        llm.wait(f"top level {L}: drafts")
        jobs = []
        for v in nodes:
            cands = list(dict.fromkeys([R[v]["core"]] + drafts.get(v, [])))
            a, b = int(H.left[v]), int(H.right[v])
            rr = np.random.default_rng(SEED * 7 + v)
            mem = [int(x) for x in rr.choice(members(v), 4, replace=False)]
            outs = cousin_leaves(v, 2, rr)
            prem = [ptext[a] if a < N else R[a]["core"], ptext[b] if b < N else R[b]["core"]]
            for ci, d in enumerate(cands):
                for j, pr in enumerate(prem):
                    jobs.append((v, ci, f"e{j}", entail_msgs(pr, d)))
                for j, m in enumerate(mem):
                    jobs.append((v, ci, f"m{j}", faith_msgs(d, ptext[m])))
                for j, o in enumerate(outs):
                    jobs.append((v, ci, f"o{j}", faith_msgs(d, ptext[o])))
            drafts[v] = cands
        res = {}

        def mk2(key):
            def cb(p):
                res[key] = p
            return cb
        for v, ci, k, m in jobs:
            llm.submit("judge", "yes", m, YES, mk2((v, ci, k)))
        llm.wait(f"top level {L}: judging {len(jobs):,} items")
        for v in nodes:
            best, bs = None, -9
            for ci, d in enumerate(drafts[v]):
                e = [nz(res.get((v, ci, f"e{j}"))) for j in range(2)]
                mf = np.mean([nz(res.get((v, ci, f"m{j}"))) for j in range(4)])
                ov = [nz(res.get((v, ci, f"o{j}"))) for j in range(2) if (v, ci, f"o{j}") in res]
                of = float(np.mean(ov)) if ov else 0.0
                pen = 0.05 * sum(w in d.lower() for w in BANNED)
                s = min(e) + 0.5 * mf - 0.5 * of - pen
                if s > bs:
                    bs, best = s, (ci, d, e, mf, of)
            ci, d, e, mf, of = best
            r = R[v]
            r["top_score_old"] = None
            if ci != 0:
                r["core_v1"] = r["core"]; r["core"] = d; r["e1"], r["e2"] = e; r["rewritten_top"] = True
                n_replaced += 1
            else:
                r["rewritten_top"] = False
            r["top_member_fit"], r["top_outsider_fit"] = rnd(mf), rnd(of)
        # new labels for replaced nodes
        lab = {}
        for v in nodes:
            if R[v].get("rewritten_top"):
                def mk3(v):
                    def cb(o):
                        lab[v] = (o[0] if o else "").split("\n")[0].strip().strip(".").strip('"')[:80]
                    return cb
                llm.submit("writer", "gen", msgs("You name research topics concisely.",
                                                 f"Research topic: {R[v]['core']}\n\nGive a short topic label of 2 to 6 words (title case, no final punctuation). Output only the label."),
                           {"max_tokens": 16, "temperature": 0.0}, mk3(v))
        llm.wait(f"top level {L}: labels")
        for v, l in lab.items():
            if l:
                R[v]["label_v1"] = R[v].get("label"); R[v]["label"] = l
        log(f"  level {L}: {len(nodes)} topics, {sum(R[v].get('rewritten_top', False) for v in nodes)} replaced")
    root = int(H.root)
    log(f"(1) replaced {n_replaced} of {len(top)} top descriptions; new root: {R[root]['label']}: {R[root]['core']}")

    # rebuild subtopic index and dual description for every node (labels may have changed)
    def short_title(i):
        return " ".join(titles[i].split()[:8])
    for v, r in R.items():
        subs = []
        for c in r["children"]:
            if c < N:
                subs.append(short_title(c))
            else:
                for g in (H.left[c], H.right[c]):
                    subs.append(short_title(int(g)) if g < N else R.get(int(g), {}).get("label", ""))
        r["index"] = "; ".join([s for s in subs if s][:4])
        r["dual"] = f"{r['core']} Subtopics: {r['index']}." if r["level"] >= 3 else r["core"]
    out = [R[v] for v in sorted(R)]
    jdump(out, dpath, indent=None)
    D = pd.DataFrame([{k: r.get(k) for k in ["id", "level", "size", "core", "label", "e1", "e2", "p_out", "score", "rewritten", "n_unique_drafts", "rewritten_top"]} for r in out])
    for c in ["e1", "e2", "p_out"]:
        D[c] = pd.to_numeric(D[c], errors="coerce").where(lambda s: s >= 0)
    D["entail_min"] = D[["e1", "e2"]].min(axis=1)
    D["words"] = D.core.str.split().str.len()
    backup(os.path.join(O["llm"], "descriptions.csv")); D.to_csv(os.path.join(O["llm"], "descriptions.csv"), index=False)
    per = D.groupby("level").agg(nodes=("id", "size"), words=("words", "mean"), entail_min=("entail_min", "mean"), entail_mean=("e1", "mean"),
                                 p_outsider=("p_out", "mean"), rewritten=("rewritten", "mean"), unique_drafts=("n_unique_drafts", "mean"),
                                 top_rewritten=("rewritten_top", lambda s: s.fillna(False).astype(float).mean())).reset_index()
    backup(os.path.join(O["llm"], "describe_per_level.csv")); per.to_csv(os.path.join(O["llm"], "describe_per_level.csv"), index=False)
    res_update("describe", {"root_description": R[root]["core"], "root_label": R[root]["label"], "top_rewritten": n_replaced, "top_candidates": len(top),
                            "mean_entail_min": rnd(D.entail_min.mean()), "per_level": per.round(4).to_dict(orient="records")})

    # ====================================================== (5a) judge ladder items (built with the new descriptions)
    ids = np.array(sorted(R)); ids = ids[ids != root]
    lv = np.array([R[i]["level"] for i in ids]); wts = 1.0 / np.bincount(lv)[lv]; wts /= wts.sum()
    lrng = np.random.default_rng(SEED + 55)
    items = []
    for v in lrng.choice(ids, min(400, len(ids)), replace=False, p=wts):
        c = R[v]["children"][lrng.integers(2)]
        items.append(("entail", int(v), entail_msgs(ptext[c] if c < N else R[c]["core"], R[v]["core"])))
    for v in lrng.choice(ids, min(400, len(ids)), replace=False, p=wts):
        v = int(v); rr = np.random.default_rng(SEED * 11 + v)
        m = int(rr.choice(members(v)))
        items.append(("member", v, faith_msgs(R[v]["core"], ptext[m])))
        items.append(("cousin", v, faith_msgs(R[v]["core"], ptext[cousin_leaves(v, 1, rr)[0]])))
        items.append(("random", v, faith_msgs(R[v]["core"], ptext[random_outside(v, 1, rr)[0]])))
    JUDGES = [("q72", "large_a"), ("q32", "judge_b"), ("phi4", "cross_2"), ("q7", "small_3"), ("q14", "writer_0")]
    lscores = {}

    def run_ladder(phase):
        llmL = LLM("ladder_v2", {j: [s] for j, s in JUDGES if j in phase})
        for j in phase:
            lscores[j] = [None] * len(items)

            def mk(j, i):
                def cb(p):
                    lscores[j][i] = p
                return cb
            for i, (_, _, m) in enumerate(items):
                llmL.submit(j, "yes", m, YES, mk(j, i))
        llmL.wait("judge ladder " + "+".join(phase))
        llmL.close()
    llm.close()
    run_ladder(["q72", "q32"])

    # ====================================================== (2) evaluation with three kinds of outside papers
    SM.ensure(["judge_a", "judge_b"])
    E1 = pd.read_csv(os.path.join(O["eval"], "eval_nodes.csv"))
    nodes = np.array(sorted(E1.id.astype(int).tolist()))
    MO = pick_member_outsider(H, X, C, nodes, SEED)
    llmE = LLM("evaluate", {"judge": ["judge_a", "judge_b"]})
    ev = {int(v): {} for v in nodes}
    extra = {}

    def put(v, k):
        def cb(p):
            ev[v][k] = p
        return cb
    for v in nodes:
        v = int(v); r = R[v]; (m, o) = MO[v]; d = r["core"]
        rr = np.random.default_rng(SEED * 13 + v)
        cz = cousin_leaves(v, 2, rr) if v != root else []
        rz = random_outside(v, 2, rr) if v != root else []
        extra[v] = (cz, rz)
        for i, mi in enumerate(m):
            llmE.submit("judge", "yes", faith_msgs(d, ptext[mi]), YES, put(v, f"faith_m{i}"))
            llmE.submit("judge", "yes", info_msgs(d, ptext[mi]), YES, put(v, f"info_m{i}"))
        if o is not None:
            llmE.submit("judge", "yes", faith_msgs(d, ptext[o]), YES, put(v, "faith_out"))
        for i, x in enumerate(cz):
            llmE.submit("judge", "yes", faith_msgs(d, ptext[x]), YES, put(v, f"cousin{i}"))
        for i, x in enumerate(rz):
            llmE.submit("judge", "yes", faith_msgs(d, ptext[x]), YES, put(v, f"random{i}"))
        if r["level"] >= CFG["dual_min_level"]:
            for i, mi in enumerate(m):
                llmE.submit("judge", "yes", faith_msgs(r["dual"], ptext[mi]), YES, put(v, f"dual_faith_m{i}"))
            if o is not None:
                llmE.submit("judge", "yes", faith_msgs(r["dual"], ptext[o]), YES, put(v, "dual_faith_out"))
            for i, x in enumerate(rz):
                llmE.submit("judge", "yes", faith_msgs(r["dual"], ptext[x]), YES, put(v, f"dual_random{i}"))
    llmE.wait("evaluation v2 (nearest, cousin and random outside papers)")
    llmE.close()

    def g(dct, k):
        x = dct.get(k)
        return np.nan if x is None or x < 0 else float(x)
    rows = []
    for v in nodes:
        v = int(v); r, dd = R[v], ev[int(v)]
        fm = np.nanmean([g(dd, "faith_m0"), g(dd, "faith_m1")])
        im = np.nanmean([g(dd, "info_m0"), g(dd, "info_m1")])
        fc = np.nanmean([g(dd, "cousin0"), g(dd, "cousin1")]) if extra[v][0] else np.nan
        fr = np.nanmean([g(dd, "random0"), g(dd, "random1")]) if extra[v][1] else np.nan
        ch_txt = [ptext[c] if c < N else R[c]["core"] for c in r["children"]]
        jac = max(len(tokset(r["core"]) & tokset(t)) / max(1, len(tokset(r["core"]) | tokset(t))) for t in ch_txt)
        e = [x for x in [r.get("e1"), r.get("e2")] if x is not None and x >= 0]
        row = {"id": v, "level": r["level"], "size": r["size"], "faithfulness": fm, "informativeness": im, "outsider_fit": g(dd, "faith_out"),
               "outsider_fit_cousin": fc, "outsider_fit_random": fr, "specificity_gap": fm - g(dd, "faith_out"),
               "gap_cousin": fm - fc, "gap_random": fm - fr, "near_copy": int(jac >= 0.8), "entail_min": min(e) if e else np.nan,
               "outsider": MO[v][1], "_m": [g(dd, "faith_m0"), g(dd, "faith_m1")], "_c": [g(dd, "cousin0"), g(dd, "cousin1")],
               "_r": [g(dd, "random0"), g(dd, "random1")], "rewritten_top": bool(r.get("rewritten_top", False))}
        if r["level"] >= CFG["dual_min_level"]:
            row["dual_faithfulness"] = np.nanmean([g(dd, "dual_faith_m0"), g(dd, "dual_faith_m1")])
            row["dual_outsider_fit"] = g(dd, "dual_faith_out")
            row["dual_outsider_fit_random"] = np.nanmean([g(dd, "dual_random0"), g(dd, "dual_random1")])
        rows.append(row)
    E = pd.DataFrame(rows)
    for f in ["eval_nodes.csv", "eval_per_level.csv"]:
        backup(os.path.join(O["eval"], f))
    E.drop(columns=["_m", "_c", "_r"]).to_csv(os.path.join(O["eval"], "eval_nodes.csv"), index=False)

    def auc(mp, op):
        mp = np.array([x for x in mp if np.isfinite(x)]); op = np.array([x for x in op if np.isfinite(x)])
        if not len(mp) or not len(op):
            return np.nan
        return roc_auc_score(np.r_[np.ones(len(mp)), np.zeros(len(op))], np.r_[mp, op])
    per = []
    for L, grp in E.groupby("level"):
        mp = np.concatenate([np.array(x) for x in grp._m])
        row = {"level": L, "nodes_evaluated": len(grp), "mean_size": grp["size"].mean()}
        for c in ["entail_min", "faithfulness", "informativeness", "outsider_fit", "outsider_fit_cousin", "outsider_fit_random", "specificity_gap",
                  "gap_cousin", "gap_random"]:
            row[c] = grp[c].mean()
            lo_, hi_ = boot_ci(grp[c].values, seed=int(L))
            row[c + "_ci_lo"], row[c + "_ci_hi"] = lo_, hi_
        row["membership_auc"] = auc(mp, grp.outsider_fit.values)
        row["membership_auc_cousin"] = auc(mp, np.concatenate([np.array(x) for x in grp._c]))
        row["membership_auc_random"] = auc(mp, np.concatenate([np.array(x) for x in grp._r]))
        row["near_copy_share"] = grp.near_copy.mean()
        if "dual_faithfulness" in grp and grp.dual_faithfulness.notna().any():
            row["dual_faithfulness"] = grp.dual_faithfulness.mean(); row["dual_outsider_fit"] = grp.dual_outsider_fit.mean()
            row["dual_outsider_fit_random"] = grp.dual_outsider_fit_random.mean()
            row["dual_gap"] = (grp.dual_faithfulness - grp.dual_outsider_fit).mean()
            row["dual_gap_random"] = (grp.dual_faithfulness - grp.dual_outsider_fit_random).mean()
        per.append(row)
    PL = pd.DataFrame(per)
    PL.to_csv(os.path.join(O["eval"], "eval_per_level.csv"), index=False)
    mp_all = np.concatenate([np.array(x) for x in E._m])
    summ = {"nodes_evaluated": int(len(E)),
            "membership_auc_all": rnd(auc(mp_all, E.outsider_fit.values)),
            "membership_auc_cousin_all": rnd(auc(mp_all, np.concatenate([np.array(x) for x in E._c]))),
            "membership_auc_random_all": rnd(auc(mp_all, np.concatenate([np.array(x) for x in E._r]))),
            "near_copy_share": rnd(E.near_copy.mean())}
    for c in ["entail_min", "faithfulness", "informativeness", "outsider_fit", "outsider_fit_cousin", "outsider_fit_random", "specificity_gap",
              "gap_cousin", "gap_random"]:
        summ[c + "_level_avg"] = rnd(PL[c].mean()); summ[c + "_node_avg"] = rnd(E[c].mean())
    d_ = PL.dropna(subset=["dual_faithfulness"]) if "dual_faithfulness" in PL else PL.iloc[0:0]
    if len(d_):
        summ.update({"dual_faithfulness": rnd(d_.dual_faithfulness.mean()), "core_faithfulness_same_levels": rnd(d_.faithfulness.mean()),
                     "dual_gap": rnd(d_.dual_gap.mean()), "core_gap_same_levels": rnd(d_.specificity_gap.mean()),
                     "dual_gap_random": rnd(d_.dual_gap_random.mean()), "core_gap_random_same_levels": rnd(d_.gap_random.mean())})
    tr = E[E.rewritten_top]
    if len(tr):
        summ["rewritten_top_nodes_evaluated"] = int(len(tr))
    summ["per_level"] = PL.round(4).to_dict(orient="records")
    res_update("evaluation", summ)
    log("(2) evaluation v2: " + ", ".join(f"{k}={v}" for k, v in summ.items() if k != "per_level"))

    # ====================================================== (3) intrusion test with option-probability scoring
    parts = level_partitions(H)
    EL = jload(os.path.join(O["tree"], "eval_levels.json")); lvK = dict(zip(EL["eval_levels"], EL["K"]))
    FP = dict(np.load(os.path.join(O["baselines"], "flat_partitions.npz")))
    bd = jload(os.path.join(O["baselines"], "baseline_descriptions.json"), {})
    bdesc = {(k.split("|")[0], int(k.split("|")[1]), int(k.split("|")[2])): v for k, v in bd.items()}
    targets = sorted({K for (_, K, _) in bdesc})
    abstracts = P.paper_abstract.fillna("").astype(str).tolist()
    short = lambda i: f"{titles[i]} - {clip_words(abstracts[i], 45)}"

    def tree_desc(L):
        lab, anc = parts[L]
        out = {}
        for c in np.unique(lab):
            a = int(anc[lab == c][0])
            if a >= N:
                out[int(c)] = R[a]["core"]
        return out
    llmI = LLM("fixes_intrusion", {"judge": ["judge_a", "judge_b"]})
    irng = np.random.default_rng(SEED + 8)
    qrows, ires = [], {}
    for L in [l for l in EL["eval_levels"] if 30 <= lvK[l] <= 3000]:
        K = lvK[L]
        for meth in ["tree", "kmeans", "balanced_kmeans", "ward", "recursive_2means"]:
            lab = parts[L][0] if meth == "tree" else FP[f"{meth}_K{K}"]
            tdesc = tree_desc(L) if meth == "tree" else None
            variants = ["papers"] + (["with_description"] if (meth == "tree" or K in targets) else [])
            cnt = np.bincount(lab); okc = np.where(cnt >= 4)[0]
            if len(okc) == 0:
                continue
            for q in range(CFG["intrusion_per_cell"]):
                c = int(irng.choice(okc))
                mem = irng.choice(np.where(lab == c)[0], 4, replace=False)
                other = int(irng.choice(np.where(lab != c)[0]))
                seq = list(mem) + [other]; order = irng.permutation(5); seq = [int(seq[i]) for i in order]
                ans = int(np.where(order == 4)[0][0]) + 1
                listing = "\n".join(f"{i + 1}. {short(p)}" for i, p in enumerate(seq))
                for var in variants:
                    pre = ""
                    if var == "with_description":
                        d = tdesc.get(c, "") if meth == "tree" else bdesc.get((meth, K, c), "")
                        if not d:
                            continue
                        pre = f"The group of four is described as: {d}\n\n"
                    user = (f"{pre}Five ICLR 2027 submissions are listed. Four belong to the same research group and one does not.\n\n{listing}\n\n"
                            f"Which submission does NOT belong with the others? Answer with the number 1-5.")
                    key = (L, meth, var, q)
                    qrows.append({"level": L, "K": K, "method": meth, "variant": var, "q": q, "answer": ans})

                    def mk(key):
                        def cb(p):
                            ires[key] = p
                        return cb
                    llmI.submit("judge", "pick", msgs("You are an expert in machine learning research. Reply with a single digit from 1 to 5.", user),
                                {"options": ["1", "2", "3", "4", "5"]}, mk(key))
    llmI.wait("intrusion v2")
    Q = pd.DataFrame(qrows)
    Q["pred"] = [ires.get((r.level, r.method, r.variant, r.q), -1) + 1 if ires.get((r.level, r.method, r.variant, r.q), -1) >= 0 else -1 for r in Q.itertuples()]
    Q["correct"] = (Q.pred == Q.answer).astype(int)
    for f in ["intrusion_items.csv", "intrusion_summary.csv"]:
        backup(os.path.join(O["eval"], f))
    Q.to_csv(os.path.join(O["eval"], "intrusion_items.csv"), index=False)
    IS = Q.groupby(["method", "variant", "level", "K"]).correct.agg(["mean", "count"]).reset_index().rename(columns={"mean": "accuracy", "count": "n"})
    IS.to_csv(os.path.join(O["eval"], "intrusion_summary.csv"), index=False)
    log(f"(3) intrusion parsed {(Q.pred > 0).mean():.3f} of answers; accuracy (chance 0.20):\n" + Q.groupby(["method", "variant"]).correct.mean().round(3).to_string())

    # ====================================================== (4) navigation with the new descriptions
    test = np.where(P.split.values == "test")[0]
    nrng = np.random.default_rng(SEED + 8)
    navp = nrng.choice(test, min(CFG["nav_papers"], len(test)), replace=False)
    nav_items = []
    for p in navp:
        path = []; u = int(p)
        while H.parent[u] >= 0:
            path.append(int(H.parent[u])); u = int(H.parent[u])
        path = path[::-1]
        for depth, v in enumerate(path):
            l, r_ = int(H.left[v]), int(H.right[v])
            nxt = path[depth + 1] if depth + 1 < len(path) else int(p)
            if l < N or r_ < N or H.size[nxt] < 16:
                break
            nav_items.append({"paper": int(p), "depth": depth, "node": v, "correct": "a" if nxt == l else "b"})
    nres = {}
    for k, it in enumerate(nav_items):
        v = it["node"]
        user = (f"Submission:\n{ptext[it['paper']]}\n\nTopic A: {R[int(H.left[v])]['core']}\nTopic B: {R[int(H.right[v])]['core']}\n\n"
                f"Which topic does this submission belong to? Answer A or B.")

        def mk(k):
            def cb(pv):
                nres[k] = pv
            return cb
        llmI.submit("judge", "yes", msgs("You are an expert in machine learning research. Reply with exactly one letter: A or B.", user), {"options": ("a", "b")}, mk(k))
    llmI.wait("navigation v2")
    llmI.close()
    NV = pd.DataFrame(nav_items)
    nav_res = {}
    if len(NV):
        NV["p_a"] = [nres.get(k, -1) for k in range(len(NV))]
        NV = NV[NV.p_a >= 0]
        NV["llm_right"] = (((NV.p_a >= 0.5) & (NV.correct == "a")) | ((NV.p_a < 0.5) & (NV.correct == "b"))).astype(int)
        backup(os.path.join(O["eval"], "navigation_llm_items.csv")); NV.to_csv(os.path.join(O["eval"], "navigation_llm_items.csv"), index=False)
        nav_res = {"navigation_llm_accuracy": rnd(NV.llm_right.mean()), "navigation_llm_by_depth": NV.groupby("depth").llm_right.mean().round(4).to_dict(),
                   "navigation_llm_full_path": rnd(NV.groupby("paper").llm_right.min().mean())}
    res_update("extras", {"intrusion": Q.groupby(["method", "variant"]).correct.mean().round(4).reset_index().to_dict(orient="records"),
                          "intrusion_parse_rate": rnd((Q.pred > 0).mean()), **nav_res})

    # ====================================================== (5b) rest of the judge ladder
    SM.ensure(["cross_2", "small_3", "writer_0"])
    run_ladder(["phi4", "q7", "q14"])
    Dl = pd.DataFrame({"type": [t for t, _, _ in items], "node": [v for _, v, _ in items]})
    js = [j for j, _ in JUDGES]
    for j in js:
        Dl[j] = [np.nan if (x is None or x < 0) else x for x in lscores[j]]
    for f in ["judge_ladder_items.csv", "judge_ladder_agreement.csv", "judge_ladder_summary.csv"]:
        backup(os.path.join(O["eval"], f))
    Dl.to_csv(os.path.join(O["eval"], "judge_ladder_items.csv"), index=False)
    from scipy.stats import pearsonr, spearmanr
    rows = []
    for a in js:
        for b in js:
            if a == b:
                rows.append({"judge_a": a, "judge_b": b, "n": int(Dl[a].notna().sum()), "pearson": 1.0, "spearman": 1.0}); continue
            m = Dl[[a, b]].dropna()
            rows.append({"judge_a": a, "judge_b": b, "n": len(m), "pearson": pearsonr(m[a], m[b])[0] if len(m) > 2 else np.nan,
                         "spearman": spearmanr(m[a], m[b])[0] if len(m) > 2 else np.nan})
    A = pd.DataFrame(rows); A.to_csv(os.path.join(O["eval"], "judge_ladder_agreement.csv"), index=False)
    jr = []
    for j in js:
        def auc2(t):
            mo = Dl[Dl.type.isin(["member", t])][["type", j]].dropna()
            return roc_auc_score((mo.type == "member").astype(int), mo[j]) if mo.type.nunique() == 2 else np.nan
        jr.append({"judge": j, "unparsed_share": float(Dl[j].isna().mean()), "mean_entail": Dl.loc[Dl.type == "entail", j].mean(),
                   "mean_member": Dl.loc[Dl.type == "member", j].mean(), "mean_cousin": Dl.loc[Dl.type == "cousin", j].mean(),
                   "mean_random": Dl.loc[Dl.type == "random", j].mean(), "auc_member_vs_cousin": auc2("cousin"), "auc_member_vs_random": auc2("random"),
                   "spearman_with_q72": A[(A.judge_a == j) & (A.judge_b == "q72")].spearman.iloc[0],
                   "spearman_with_phi4": A[(A.judge_a == j) & (A.judge_b == "phi4")].spearman.iloc[0]})
    J = pd.DataFrame(jr); J.to_csv(os.path.join(O["eval"], "judge_ladder_summary.csv"), index=False)
    res_update("judge_ladder", {"items": int(len(Dl)), "judges": J.round(4).to_dict(orient="records")})
    log("(5) judge ladder v2:\n" + J.round(3).to_string(index=False))
    log(f"stage 14 finished in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
