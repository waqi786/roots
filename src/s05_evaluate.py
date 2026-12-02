"""Stage 5: post-hoc evaluation of node descriptions with the judge.

For every evaluated node: two random member papers and the nearest NON-member paper (hard negative).
faithfulness (member fits description), outsider fit (should be low), informativeness (description captures the paper's
specific problem or approach), specificity gap = faithfulness - outsider fit, membership AUC per level.
All nodes from level 3 up are evaluated; a stratified random share of levels 1-2 (reported with confidence intervals).
"""
import os
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, clip_words, res_update, rnd
from treelib import Hier
from llm import LLM, faith_msgs, info_msgs, YES


def leaf_intervals(H):
    pos = np.full(H.M, -1)
    leaves = [v for v in H.order if H.left[v] < 0]
    pos[leaves] = np.arange(len(leaves))
    lo = np.zeros(H.M, dtype=np.int64); hi = np.zeros(H.M, dtype=np.int64)
    for v in H.order:
        if H.left[v] < 0:
            lo[v] = hi[v] = pos[v]
        else:
            lo[v] = min(lo[H.left[v]], lo[H.right[v]]); hi[v] = max(hi[H.left[v]], hi[H.right[v]])
    return pos, lo, hi


def pick_member_outsider(H, X, C, nodes, seed, n_members=2):
    """Members: random leaves of the node. Outsider: nearest leaf (to the node centroid) that is not in the node."""
    import faiss
    pos, lo, hi = leaf_intervals(H)
    ix = faiss.IndexFlatIP(X.shape[1]); ix.add(X.astype(np.float32))
    _, I = ix.search(C[nodes].astype(np.float32), 256)
    rng = np.random.default_rng(seed)
    out = {}
    for r, v in enumerate(nodes):
        v = int(v)
        mem = H.leaves_of(v)
        rr = np.random.default_rng(seed * 1000003 + v)
        m = [int(x) for x in rr.choice(mem, min(n_members, len(mem)), replace=False)]
        cand = I[r]
        nonm = cand[(pos[cand] < lo[v]) | (pos[cand] > hi[v])]
        if len(nonm):
            o = int(nonm[0])
        else:
            smp = rng.choice(H.N, min(6000, H.N), replace=False)
            smp = smp[(pos[smp] < lo[v]) | (pos[smp] > hi[v])]
            o = int(smp[np.argmax(X[smp] @ C[v])]) if len(smp) else None  # the root has no outside papers
        out[v] = (m, o)
    return out


def boot_ci(x, n=1000, seed=0):
    x = np.asarray([y for y in x if y is not None and np.isfinite(y)])
    if len(x) < 3:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    b = rng.choice(x, (n, len(x))).mean(1)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def tokset(t):
    import re
    return set(re.findall(r"[a-z]{3,}", t.lower()))


def main():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N = H.N
    C = l2n(H.aggregate(X).astype(np.float32))
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"))}
    ptext = [f"Title: {t}\nAbstract: {clip_words(a, 230)}" for t, a in zip(P.paper_title.fillna("").astype(str), P.paper_abstract.fillna("").astype(str))]
    rng = np.random.default_rng(SEED)
    nodes = []
    for v, r in R.items():
        if r["level"] >= CFG["eval_full_min_level"] or rng.random() < CFG["eval_frac_low"]:
            nodes.append(v)
    nodes = np.array(sorted(nodes))
    log(f"evaluating {len(nodes):,} of {len(R):,} nodes")
    MO = pick_member_outsider(H, X, C, nodes, SEED)
    llm = LLM("evaluate", {"judge": ["judge_a", "judge_b"]})
    out = {int(v): {} for v in nodes}

    def put(v, k):
        def cb(p):
            out[v][k] = p
        return cb
    for v in nodes:
        v = int(v)
        r = R[v]
        (m, o) = MO[v]
        d = r["core"]
        for i, mi in enumerate(m):
            llm.submit("judge", "yes", faith_msgs(d, ptext[mi]), YES, put(v, f"faith_m{i}"))
            llm.submit("judge", "yes", info_msgs(d, ptext[mi]), YES, put(v, f"info_m{i}"))
        if o is not None:
            llm.submit("judge", "yes", faith_msgs(d, ptext[o]), YES, put(v, "faith_out"))
        if r["level"] >= CFG["dual_min_level"]:
            for i, mi in enumerate(m):
                llm.submit("judge", "yes", faith_msgs(r["dual"], ptext[mi]), YES, put(v, f"dual_faith_m{i}"))
            if o is not None:
                llm.submit("judge", "yes", faith_msgs(r["dual"], ptext[o]), YES, put(v, "dual_faith_out"))
    llm.wait("evaluation")
    llm.close()

    def g(dct, k):
        x = dct.get(k)
        return np.nan if x is None or x < 0 else float(x)
    rows = []
    for v in nodes:
        v = int(v)
        r, d = R[v], out[v]
        m, o = MO[v]
        fm = np.nanmean([g(d, "faith_m0"), g(d, "faith_m1")])
        im = np.nanmean([g(d, "info_m0"), g(d, "info_m1")])
        ch_txt = [ptext[c] if c < N else R[c]["core"] for c in r["children"]]
        jac = max(len(tokset(r["core"]) & tokset(t)) / max(1, len(tokset(r["core"]) | tokset(t))) for t in ch_txt)
        row = {"id": v, "level": r["level"], "size": r["size"], "faithfulness": fm, "informativeness": im, "outsider_fit": g(d, "faith_out"),
               "specificity_gap": fm - g(d, "faith_out"), "near_copy": int(jac >= 0.8),
               "entail_min": min([x for x in [r.get("e1"), r.get("e2")] if x is not None and x >= 0] or [np.nan]),
               "member_ps": [g(d, "faith_m0"), g(d, "faith_m1")], "outsider": o}
        if r["level"] >= CFG["dual_min_level"]:
            row["dual_faithfulness"] = np.nanmean([g(d, "dual_faith_m0"), g(d, "dual_faith_m1")])
            row["dual_outsider_fit"] = g(d, "dual_faith_out")
        rows.append(row)
    E = pd.DataFrame(rows)
    E.drop(columns=["member_ps"]).to_csv(os.path.join(O["eval"], "eval_nodes.csv"), index=False)
    per = []
    for L, grp in E.groupby("level"):
        mp = np.concatenate([np.array(x) for x in grp.member_ps])
        op = grp.outsider_fit.values
        ok_m, ok_o = mp[np.isfinite(mp)], op[np.isfinite(op)]
        auc = roc_auc_score(np.r_[np.ones(len(ok_m)), np.zeros(len(ok_o))], np.r_[ok_m, ok_o]) if len(ok_m) and len(ok_o) else np.nan
        row = {"level": L, "nodes_evaluated": len(grp), "mean_size": grp["size"].mean()}
        for c in ["entail_min", "faithfulness", "informativeness", "outsider_fit", "specificity_gap"]:
            row[c] = grp[c].mean()
            lo, hi = boot_ci(grp[c].values, seed=L)
            row[c + "_ci_lo"], row[c + "_ci_hi"] = lo, hi
        row["membership_auc"] = auc
        row["near_copy_share"] = grp.near_copy.mean()
        if "dual_faithfulness" in grp and grp.dual_faithfulness.notna().any():
            row["dual_faithfulness"] = grp.dual_faithfulness.mean(); row["dual_outsider_fit"] = grp.dual_outsider_fit.mean()
            row["dual_gap"] = (grp.dual_faithfulness - grp.dual_outsider_fit).mean()
        per.append(row)
    PL = pd.DataFrame(per)
    PL.to_csv(os.path.join(O["eval"], "eval_per_level.csv"), index=False)
    mp = np.concatenate([np.array(x) for x in E.member_ps]); op = E.outsider_fit.values
    mp, op = mp[np.isfinite(mp)], op[np.isfinite(op)]
    auc_all = roc_auc_score(np.r_[np.ones(len(mp)), np.zeros(len(op))], np.r_[mp, op])
    # level-weighted overall means (each level counts once, so the many low-level nodes do not dominate)
    summ = {"nodes_evaluated": int(len(E)), "membership_auc_all": rnd(auc_all)}
    for c in ["entail_min", "faithfulness", "informativeness", "outsider_fit", "specificity_gap"]:
        summ[c + "_level_avg"] = rnd(PL[c].mean())
        summ[c + "_node_avg"] = rnd(E[c].mean())
    if "dual_faithfulness" in PL:
        d = PL.dropna(subset=["dual_faithfulness"])
        summ.update({"dual_faithfulness": rnd(d.dual_faithfulness.mean()), "core_faithfulness_same_levels": rnd(d.faithfulness.mean()),
                     "dual_gap": rnd(d.dual_gap.mean()), "core_gap_same_levels": rnd(d.specificity_gap.mean())})
    summ["near_copy_share"] = rnd(E.near_copy.mean())
    summ["per_level"] = PL.round(4).to_dict(orient="records")
    res_update("evaluation", summ)
    log("evaluation: " + ", ".join(f"{k}={v}" for k, v in summ.items() if k != "per_level"))


if __name__ == "__main__":
    main()
