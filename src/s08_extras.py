"""Stage 8: LLM-based comparisons and tools.

(a) common critiques and praise for every large node, (b) LLM descriptions for flat baselines at two granularities,
(c) membership test of tree vs baseline descriptions under one protocol, (d) odd-one-out (intrusion) test for the tree and
all baselines, (e) description-only navigation from the root, (f) pre-submission critic: predicting which weaknesses
reviewers will raise for held-out papers, with and without the tree's area context.
"""
import os, re
import numpy as np
import pandas as pd
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, clip_words, res_update, rnd
from treelib import Hier, level_partitions
from llm import LLM, msgs, faith_msgs, YES
from s06_taxonomy import WEAK, STRONG, WCATS, SCATS

METHODS = ["tree", "kmeans", "balanced_kmeans", "ward", "recursive_2means"]


def short(t, a, n=45):
    return f"{t} - {clip_words(a, n)}"


def main():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N = H.N
    C = l2n(H.aggregate(X).astype(np.float32))
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"))}
    EL = jload(os.path.join(O["tree"], "eval_levels.json"))
    parts = level_partitions(H)
    FP = dict(np.load(os.path.join(O["baselines"], "flat_partitions.npz")))
    titles = P.paper_title.fillna("").astype(str).tolist()
    abstracts = P.paper_abstract.fillna("").astype(str).tolist()
    ptext = [f"Title: {t}\nAbstract: {clip_words(a, 230)}" for t, a in zip(titles, abstracts)]
    TG = pd.read_parquet(os.path.join(O["taxonomy"], "review_tags.parquet"))
    TG = TG[TG.parsed == 1]
    rng = np.random.default_rng(SEED + 8)
    llm = LLM("extras", {"writer": ["writer_2", "writer_3"], "judge": ["judge_a"]})
    results = {}

    # ---------------- (a) common critiques and praise for large nodes ----------------
    PT = TG.groupby("idx")[WCATS + SCATS].mean()          # share of a paper's reviews raising each category
    paper_prof = np.zeros((N, len(WCATS + SCATS)))
    paper_prof[PT.index.values] = PT.values
    has = np.zeros(N); has[PT.index.values] = 1
    agg = H.aggregate(np.c_[paper_prof, has])
    glob = paper_prof[has == 1].mean(0)
    big = [v for v in R if R[v]["size"] >= CFG["critique_summary_min_size"]]
    W = TG.merge(pd.read_parquet(os.path.join(D_PROC, "reviews.parquet"), columns=["ridx", "critical_weaknesses", "critical_strengths"]), on="ridx")
    by_paper_w = W.groupby("idx").critical_weaknesses.apply(list).to_dict()
    by_paper_s = W.groupby("idx").critical_strengths.apply(list).to_dict()
    crit = {}
    for v in big:
        prof = agg[v, :-1] / max(agg[v, -1], 1)
        lift = prof / np.clip(glob, 1e-6, None)
        wtop = np.argsort(-lift[:len(WCATS)])[:4]
        stop = np.argsort(-lift[len(WCATS):])[:3]
        mem = np.array(H.leaves_of(v))
        smp = rng.choice(mem, min(8, len(mem)), replace=False)
        wsn = [clip_words(by_paper_w.get(int(i), [""])[0], 45) for i in smp if by_paper_w.get(int(i))]
        ssn = [clip_words(by_paper_s.get(int(i), [""])[0], 30) for i in smp[:5] if by_paper_s.get(int(i))]
        stats = ", ".join(f"{WEAK[i][1]} ({100 * prof[i]:.0f}% of reviews, {lift[i]:.2f}x the conference average)" for i in wtop)
        sstats = ", ".join(f"{STRONG[i][1]} ({100 * prof[len(WCATS) + i]:.0f}%)" for i in stop)
        user = (f"Research area ({R[v]['size']} ICLR 2027 submissions): {R[v]['core']}\n\nMost over-represented reviewer criticisms here: {stats}.\n"
                f"Most over-represented praise: {sstats}.\n\nSample weakness excerpts:\n" + "\n".join(f"- {s}" for s in wsn) +
                "\n\nSample strength excerpts:\n" + "\n".join(f"- {s}" for s in ssn) +
                "\n\nIn at most 3 sentences, tell a researcher submitting in this area what reviewers most often criticise and what they praise. "
                "Be concrete and specific to this area. Output only the sentences.")

        def mk(v):
            def cb(o):
                crit[v] = (o[0] if o else "").strip()
            return cb
        llm.submit("writer", "gen", msgs("You advise researchers using evidence from peer reviews.", user), {"max_tokens": 140, "temperature": 0.0}, mk(v))
    llm.wait("critique summaries")
    out_crit = {}
    for v in big:
        prof = agg[v, :-1] / max(agg[v, -1], 1)
        out_crit[int(v)] = {"text": crit.get(v, ""), "profile": {c: rnd(prof[i]) for i, c in enumerate(WCATS + SCATS)},
                            "lift": {c: rnd(prof[i] / max(glob[i], 1e-6)) for i, c in enumerate(WCATS + SCATS)}}
    jdump(out_crit, os.path.join(O["taxonomy"], "node_critique_summaries.json"))
    log(f"(a) critique summaries for {len(out_crit):,} nodes")

    # ---------------- (b) baseline descriptions at two granularities ----------------
    lvK = dict(zip(EL["eval_levels"], EL["K"]))
    targets = []
    for want in (160, 640):
        L = min(lvK, key=lambda l: abs(np.log(lvK[l] / want)))
        if L not in targets:
            targets.append(L)
    bdesc = {}
    for L in targets:
        K = lvK[L]
        for m in METHODS[1:]:
            lab = FP[f"{m}_K{K}"]
            for c in np.unique(lab):
                mem = np.where(lab == c)[0]
                cen = l2n(X[mem].mean(0))
                top = mem[np.argsort(-(X[mem] @ cen))[:12]]
                user = (f"These are the most central ICLR 2027 submissions of one cluster of {len(mem)} submissions:\n" +
                        "\n".join(f"- {short(titles[i], abstracts[i], 40)}" for i in top) +
                        "\n\nWrite one sentence of at most 30 words that states the research topic shared by this cluster, as specifically as is true "
                        "for all of them. Output only the sentence.")

                def mk(key):
                    def cb(o):
                        bdesc[key] = (o[0] if o else "").split("\n")[0].strip()
                    return cb
                llm.submit("writer", "gen", msgs("You write precise research-topic statements.", user), {"max_tokens": 70, "temperature": 0.0}, mk((m, K, int(c))))
    llm.wait("baseline descriptions")
    jdump({f"{m}|{K}|{c}": d for (m, K, c), d in bdesc.items()}, os.path.join(O["baselines"], "baseline_descriptions.json"))
    log(f"(b) {len(bdesc):,} baseline cluster descriptions")

    # tree descriptions of the clusters at those levels (representative node of each cluster)
    def tree_clusters(L):
        lab, anc = parts[L]
        out = {}
        for c in np.unique(lab):
            a = int(anc[lab == c][0])
            if a >= N:
                out[int(c)] = R[a]["core"]
        return lab, out

    # ---------------- (c) membership test under one protocol ----------------
    mem_rows = []
    mres = {}
    for L in targets:
        K = lvK[L]
        for m in METHODS:
            if m == "tree":
                lab, descs = tree_clusters(L)
            else:
                lab = FP[f"{m}_K{K}"]
                descs = {c: bdesc.get((m, K, c), "") for c in np.unique(lab)}
            for c, d in descs.items():
                if not d:
                    continue
                mem = np.where(lab == c)[0]
                if len(mem) < 2:
                    continue
                cen = l2n(X[mem].mean(0))
                mi = int(rng.choice(mem))
                cand = np.argsort(-(X @ cen))[:len(mem) + 50]
                outs = [int(i) for i in cand if lab[i] != c]
                if not outs:
                    continue
                o = outs[0]
                key = (m, K, int(c))
                mem_rows.append({"method": m, "K": K, "cluster": int(c), "member": mi, "outsider": o})

                def mk(key, t):
                    def cb(p):
                        mres[(key, t)] = p
                    return cb
                llm.submit("judge", "yes", faith_msgs(d, ptext[mi]), YES, mk(key, "m"))
                llm.submit("judge", "yes", faith_msgs(d, ptext[o]), YES, mk(key, "o"))
    llm.wait("membership test (tree vs baselines)")
    from sklearn.metrics import roc_auc_score
    MR = pd.DataFrame(mem_rows)
    MR["p_member"] = [mres.get(((r.method, r.K, r.cluster), "m"), -1) for r in MR.itertuples()]
    MR["p_outsider"] = [mres.get(((r.method, r.K, r.cluster), "o"), -1) for r in MR.itertuples()]
    MR = MR[(MR.p_member >= 0) & (MR.p_outsider >= 0)]
    MR.to_csv(os.path.join(O["eval"], "membership_tree_vs_baselines_items.csv"), index=False)
    msum = []
    for (m, K), g in MR.groupby(["method", "K"]):
        y = np.r_[np.ones(len(g)), np.zeros(len(g))]
        msum.append({"method": m, "K": K, "clusters": len(g), "p_member": g.p_member.mean(), "p_outsider": g.p_outsider.mean(),
                     "gap": (g.p_member - g.p_outsider).mean(), "auc": roc_auc_score(y, np.r_[g.p_member, g.p_outsider])})
    MS = pd.DataFrame(msum)
    MS.to_csv(os.path.join(O["eval"], "membership_tree_vs_baselines.csv"), index=False)
    results["membership_tree_vs_baselines"] = MS.round(4).to_dict(orient="records")
    log("(c) membership test:\n" + MS.round(3).to_string(index=False))

    # ---------------- (d) intrusion (odd-one-out) test ----------------
    int_levels = [L for L in EL["eval_levels"] if 30 <= lvK[L] <= 3000]
    qrows = []
    ires = {}
    nq = CFG["intrusion_per_cell"]
    for L in int_levels:
        K = lvK[L]
        for m in METHODS:
            lab = parts[L][0] if m == "tree" else FP[f"{m}_K{K}"]
            if m == "tree":
                _, tdesc = tree_clusters(L)
            variants = ["papers"]
            if m == "tree" or (L in targets):
                variants.append("with_description")
            cnt = np.bincount(lab)
            okc = np.where(cnt >= 4)[0]
            if len(okc) < 2:
                continue
            for q in range(nq):
                c = int(rng.choice(okc))
                mem = rng.choice(np.where(lab == c)[0], 4, replace=False)
                other = int(rng.choice(np.where(lab != c)[0]))
                seq = list(mem) + [other]
                order = rng.permutation(5)
                seq = [int(seq[i]) for i in order]
                ans = int(np.where(order == 4)[0][0]) + 1
                listing = "\n".join(f"{i + 1}. {short(titles[p], abstracts[p], 45)}" for i, p in enumerate(seq))
                for var in variants:
                    if var == "with_description":
                        d = tdesc.get(c, "") if m == "tree" else bdesc.get((m, K, c), "")
                        if not d:
                            continue
                        pre = f"The group of four is described as: {d}\n\n"
                    else:
                        pre = ""
                    user = (f"{pre}Five ICLR 2027 submissions are listed. Four belong to the same research group and one does not.\n\n{listing}\n\n"
                            f"Which submission does NOT belong with the others? Answer with the number 1-5.")
                    key = (L, m, var, q)
                    qrows.append({"level": L, "K": K, "method": m, "variant": var, "q": q, "answer": ans})

                    def mk(key):
                        def cb(o):
                            ires[key] = o[0] if o else ""
                        return cb
                    llm.submit("judge", "gen", msgs("You are an expert in machine learning research.", user), {"max_tokens": 3, "temperature": 0.0}, mk(key))
    llm.wait("intrusion test")
    Q = pd.DataFrame(qrows)

    def first_digit(t):
        mm = re.search(r"[1-5]", t or "")
        return int(mm.group(0)) if mm else -1
    Q["pred"] = [first_digit(ires.get((r.level, r.method, r.variant, r.q), "")) for r in Q.itertuples()]
    Q["correct"] = (Q.pred == Q.answer).astype(int)
    Q.to_csv(os.path.join(O["eval"], "intrusion_items.csv"), index=False)
    IS = Q.groupby(["method", "variant", "level", "K"]).correct.agg(["mean", "count"]).reset_index().rename(columns={"mean": "accuracy", "count": "n"})
    IS.to_csv(os.path.join(O["eval"], "intrusion_summary.csv"), index=False)
    results["intrusion"] = Q.groupby(["method", "variant"]).correct.mean().round(4).reset_index().to_dict(orient="records")
    log("(d) intrusion accuracy (chance 0.20):\n" + Q.groupby(["method", "variant"]).correct.mean().round(3).to_string())

    # ---------------- (e) description-only navigation from the root ----------------
    test = np.where(P.split.values == "test")[0]
    navp = rng.choice(test, min(CFG["nav_papers"], len(test)), replace=False)
    pos_anc = {}
    nav_items = []
    for p in navp:
        path = []
        u = int(p)
        while H.parent[u] >= 0:
            path.append(int(H.parent[u])); u = int(H.parent[u])
        path = path[::-1]                          # root ... parent(p)
        for depth, v in enumerate(path):
            l, r = int(H.left[v]), int(H.right[v])
            nxt = path[depth + 1] if depth + 1 < len(path) else int(p)
            if l < N or r < N or H.size[nxt] < 16:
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
        llm.submit("judge", "yes", msgs("You are an expert in machine learning research. Reply with exactly one letter: A or B.", user),
                   {"options": ("a", "b")}, mk(k))
    llm.wait("navigation")
    NV = pd.DataFrame(nav_items)
    if len(NV):
        NV["p_a"] = [nres.get(k, -1) for k in range(len(NV))]
        NV = NV[NV.p_a >= 0]
        NV["llm_right"] = (((NV.p_a >= 0.5) & (NV.correct == "a")) | ((NV.p_a < 0.5) & (NV.correct == "b"))).astype(int)
        NV.to_csv(os.path.join(O["eval"], "navigation_llm_items.csv"), index=False)
        results["navigation_llm_accuracy"] = rnd(NV.llm_right.mean())
        results["navigation_llm_by_depth"] = NV.groupby("depth").llm_right.mean().round(4).to_dict()
        # fraction of papers routed correctly all the way down to nodes of >= 16 papers
        results["navigation_llm_full_path"] = rnd(NV.groupby("paper").llm_right.min().mean())
        log(f"(e) navigation: step accuracy {NV.llm_right.mean():.3f}, full-path accuracy {NV.groupby('paper').llm_right.min().mean():.3f}")

    # ---------------- (f) pre-submission critic on held-out papers ----------------
    train_mask = (P.split.values == "train")
    trT = TG[TG.idx.isin(np.where(train_mask)[0])]
    trP = trT.groupby("idx")[WCATS].max()                     # paper-level: raised by at least one reviewer
    prof_train = np.zeros((N, len(WCATS))); hp = np.zeros(N)
    prof_train[trP.index.values] = trP.values; hp[trP.index.values] = 1
    aggT = H.aggregate(np.c_[prof_train, hp])
    gprior = prof_train[hp == 1].mean(0)
    Lc = min(parts, key=lambda l: abs(np.log(max(len(np.unique(parts[l][0])), 1) / (N / 128))))
    teP = TG[TG.idx.isin(test)].groupby("idx")[WCATS].max()
    cands = teP.index.values
    cp = rng.choice(cands, min(CFG["critic_papers"], len(cands)), replace=False)
    menu = "\n".join(f"{i + 1}. {d}" for i, (_, d) in enumerate(WEAK))
    cres = {}
    rows = []
    for p in cp:
        a = int(parts[Lc][1][p])
        anc_big = a
        while H.parent[anc_big] >= 0 and H.size[anc_big] < 8 * max(H.size[a], 1):
            anc_big = int(H.parent[anc_big])
        cnt = aggT[a, :-1]; nn_ = max(aggT[a, -1], 1)
        prof = cnt / nn_
        top5 = np.argsort(-prof)[:5]
        ctx = ""
        if a >= N:
            ctx = (f"Context from the research map: this submission sits in the area '{R[a]['core']}' (inside the broader area '{R[anc_big]['core'] if anc_big >= N else ''}'). "
                   f"In this area, reviewers of other submissions most often raised: " +
                   ", ".join(f"{WEAK[i][1]} ({100 * prof[i]:.0f}%)" for i in top5) + ".\n\n")
        for var, pre in [("with_tree", ctx), ("abstract_only", "")]:
            user = (f"Submission:\n{ptext[p]}\n\n{pre}Weakness categories:\n{menu}\n\nWhich 3 weakness categories will reviewers most likely raise for this "
                    f"submission? Answer only with the 3 category numbers separated by commas.")

            def mk(key):
                def cb(o):
                    cres[key] = o[0] if o else ""
                return cb
            llm.submit("judge", "gen", msgs("You are an experienced area chair at a machine learning conference.", user), {"max_tokens": 12, "temperature": 0.0},
                       mk((int(p), var)))
        rows.append({"paper": int(p), "node": a, "profile_top3": list(np.argsort(-prof)[:3]), "prior_top3": list(np.argsort(-gprior)[:3])})
    llm.wait("pre-submission critic")
    llm.close()

    def nums(t):
        out = []
        for x in re.findall(r"\d+", t or ""):
            x = int(x) - 1
            if 0 <= x < len(WCATS) and x not in out:
                out.append(x)
        return out[:3]
    crow = []
    for r in rows:
        truth = set(np.where(teP.loc[r["paper"]].values > 0)[0])
        if not truth:
            continue
        preds = {"llm_with_tree": nums(cres.get((r["paper"], "with_tree"))), "llm_abstract_only": nums(cres.get((r["paper"], "abstract_only"))),
                 "tree_profile_only": r["profile_top3"], "conference_prior": r["prior_top3"]}
        for k, pr in preds.items():
            hit = len(set(pr) & truth)
            crow.append({"paper": r["paper"], "method": k, "precision_at_3": hit / 3, "recall_at_3": hit / len(truth)})
    CR = pd.DataFrame(crow)
    CR.to_csv(os.path.join(O["eval"], "critic_items.csv"), index=False)
    if len(CR):
        cs = CR.groupby("method")[["precision_at_3", "recall_at_3"]].mean()
        cs.to_csv(os.path.join(O["eval"], "critic_summary.csv"))
        results["critic"] = {"level": int(Lc), "papers": int(CR.paper.nunique()), **{m: {k: rnd(v) for k, v in r.items()} for m, r in cs.iterrows()}}
        log("(f) pre-submission critic (held-out papers):\n" + cs.round(3).to_string())
    res_update("extras", results)


if __name__ == "__main__":
    main()
