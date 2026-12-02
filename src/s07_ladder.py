"""Stage 7: judge validation ladder. The same items are scored by five judges: Qwen2.5 7B / 14B / 32B (main judge) /
72B (AWQ), and phi-4 (a different model family). Reports agreement and, as an objective criterion that needs no human
labels, how well each judge separates member papers from nearest outside papers (AUC)."""
import os
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import roc_auc_score
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, clip_words, res_update, rnd
from treelib import Hier
from llm import LLM, SM, entail_msgs, faith_msgs, YES
from s05_evaluate import pick_member_outsider

JUDGES = [("q7", "small_3"), ("q14", "writer_2"), ("q32", "judge_a"), ("phi4", "cross_2"), ("q72", "large_a")]


def main():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N = H.N
    C = l2n(H.aggregate(X).astype(np.float32))
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"))}
    ptext = [f"Title: {t}\nAbstract: {clip_words(a, 230)}" for t, a in zip(P.paper_title.fillna("").astype(str), P.paper_abstract.fillna("").astype(str))]
    rng = np.random.default_rng(SEED + 5)
    n = CFG["ladder_per_type"]
    ids = np.array(sorted(R))
    ids = ids[ids != H.root]
    # stratify over levels so that high levels are represented
    lv = np.array([R[i]["level"] for i in ids])
    wts = 1.0 / np.bincount(lv)[lv]; wts /= wts.sum()
    pick = rng.choice(ids, min(n, len(ids)), replace=False, p=wts)
    items = []
    for v in pick:
        c = R[v]["children"][rng.integers(2)]
        items.append(("entail", int(v), entail_msgs(ptext[c] if c < N else R[c]["core"], R[v]["core"])))
    pick2 = rng.choice(ids, min(n, len(ids)), replace=False, p=wts)
    MO = pick_member_outsider(H, X, C, pick2, SEED + 5, n_members=1)
    for v in pick2:
        m, o = MO[int(v)]
        items.append(("member", int(v), faith_msgs(R[v]["core"], ptext[m[0]])))
        if o is not None:
            items.append(("outsider", int(v), faith_msgs(R[v]["core"], ptext[o])))
    log(f"judge ladder: {len(items):,} items x {len(JUDGES)} judges")
    scores = {}
    for phase in [["q32", "phi4", "q7"], ["q72", "q14"]]:
        servers = [s for j, s in JUDGES if j in phase]
        SM.ensure(servers)
        llm = LLM("ladder", {j: [s] for j, s in JUDGES if j in phase})
        for j in phase:
            scores[j] = [None] * len(items)

            def mk(j, i):
                def cb(p):
                    scores[j][i] = p
                return cb
            for i, (_, _, m) in enumerate(items):
                llm.submit(j, "yes", m, YES, mk(j, i))
        llm.wait("judge ladder " + "+".join(phase))
        llm.close()
    D = pd.DataFrame({"type": [t for t, _, _ in items], "node": [v for _, v, _ in items]})
    for j, _ in JUDGES:
        D[j] = [np.nan if (x is None or x < 0) else x for x in scores[j]]
    D.to_csv(os.path.join(O["eval"], "judge_ladder_items.csv"), index=False)
    js = [j for j, _ in JUDGES]
    rows = []
    for a in js:
        for b in js:
            if a == b:
                rows.append({"judge_a": a, "judge_b": b, "n": int(D[a].notna().sum()), "pearson": 1.0, "spearman": 1.0})
                continue
            m = D[[a, b]].dropna()
            rows.append({"judge_a": a, "judge_b": b, "n": len(m), "pearson": pearsonr(m[a], m[b])[0] if len(m) > 2 else np.nan,
                         "spearman": spearmanr(m[a], m[b])[0] if len(m) > 2 else np.nan})
    A = pd.DataFrame(rows)
    A.to_csv(os.path.join(O["eval"], "judge_ladder_agreement.csv"), index=False)
    jrows = []
    for j in js:
        mo = D[D.type.isin(["member", "outsider"])][["type", j]].dropna()
        auc = roc_auc_score((mo.type == "member").astype(int), mo[j]) if mo.type.nunique() == 2 else np.nan
        jrows.append({"judge": j, "unparsed_share": float(D[j].isna().mean()), "mean_entail": D.loc[D.type == "entail", j].mean(),
                      "mean_member": D.loc[D.type == "member", j].mean(), "mean_outsider": D.loc[D.type == "outsider", j].mean(),
                      "member_vs_outsider_auc": auc,
                      "spearman_with_q72": A[(A.judge_a == j) & (A.judge_b == "q72")].spearman.iloc[0],
                      "spearman_with_phi4": A[(A.judge_a == j) & (A.judge_b == "phi4")].spearman.iloc[0]})
    J = pd.DataFrame(jrows)
    J.to_csv(os.path.join(O["eval"], "judge_ladder_summary.csv"), index=False)
    res_update("judge_ladder", {"items": int(len(D)), "judges": J.round(4).to_dict(orient="records")})
    log("judge ladder:\n" + J.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
