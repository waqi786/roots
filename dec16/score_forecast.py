"""ROOTS - December 16: how good was the pre-registered acceptance forecast?

    python dec16/score_forecast.py <iclr2027_acceptance_forecast.csv> <iclr2027_decisions.csv> [out_dir]

1. checks the SHA-256 of the forecast file against the committed hash (file created 30 November 2026; hash in results/forecast/);
2. joins forecast and decisions on the OpenReview forum id (papers that were active at the snapshot);
3. for each of the five forecast models: ROC AUC (with 95% bootstrap CI), accuracy, precision, recall and F1 of the
   top-32% rule, Brier score of the probability, and AUC for oral/spotlight vs the other accepted papers;
4. paired bootstrap: is the tree-calibrated rating (M3) better than the raw mean (M1)? and M5 vs M4?
5. writes forecast_scores.csv, forecast_summary.json and fig_forecast_roc.png/.pdf (900 dpi).
"""
import hashlib, json, os, sys
import numpy as np
import pandas as pd

PUBLISHED = "e31c2b6c6d60720213e14151da08c68238c150aafbcbfc0b966b18259b67e50a"
MODELS = ["M1_raw_mean", "M2_confidence_weighted", "M3_tree_calibrated", "M4_multi_dimension", "M5_multi_dimension_tree_calibrated"]
NICE = {"M1_raw_mean": "M1 raw mean", "M2_confidence_weighted": "M2 confidence-weighted", "M3_tree_calibrated": "M3 tree-calibrated",
        "M4_multi_dimension": "M4 multi-dimension", "M5_multi_dimension_tree_calibrated": "M5 multi-dimension + tree"}
COL = {"M1_raw_mean": "#1f5fbf", "M2_confidence_weighted": "#e89a1c", "M3_tree_calibrated": "#2e7d32",
       "M4_multi_dimension": "#c62828", "M5_multi_dimension_tree_calibrated": "#6a3d9a"}


def auc(y, s):
    """Mann-Whitney AUC with ties counted as one half."""
    y = np.asarray(y, int); s = np.asarray(s, float)
    r = pd.Series(s).rank(method="average").values
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else float("nan")


def main(fc, dec, out):
    os.makedirs(out, exist_ok=True)
    h = hashlib.sha256(open(fc, "rb").read()).hexdigest()
    ok = h == PUBLISHED
    print(f"forecast SHA-256 {h}\n  published  {PUBLISHED}\n  -> {'MATCH: the forecast was not changed' if ok else 'DOES NOT MATCH'}")
    F = pd.read_csv(fc); Dd = pd.read_csv(dec)
    J = F.merge(Dd[["forum", "decision", "tier"]], on="forum", how="left")
    counts = J.decision.fillna("missing").value_counts().to_dict()
    S = J[J.decision.isin(["accept", "reject"])].copy()
    S["y"] = (S.decision == "accept").astype(int)
    rate = float(S.y.mean())
    print(f"forecast rows {len(F):,}; decisions found {counts}; scored (accept or reject) {len(S):,}; real accept rate {rate:.3f}")
    rng = np.random.default_rng(42); B = 2000; idx = [rng.integers(0, len(S), len(S)) for _ in range(B)]
    rows = []
    for m in MODELS:
        y, s, pa, pr = S.y.values, S[m].values, S[m + "_p_accept"].values, S[m + "_predict_accept"].values
        boots = [auc(y[i], s[i]) for i in idx]
        tp = int(((pr == 1) & (y == 1)).sum()); fp = int(((pr == 1) & (y == 0)).sum()); fn = int(((pr == 0) & (y == 1)).sum())
        prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
        A = S[S.y == 1]; top = A.tier.isin(["Oral", "Spotlight"]).astype(int).values
        rows.append({"model": m, "auc": auc(y, s), "auc_ci_lo": float(np.quantile(boots, .025)), "auc_ci_hi": float(np.quantile(boots, .975)),
                     "accuracy": float((pr == y).mean()), "precision": prec, "recall": rec, "f1": 2 * prec * rec / max(prec + rec, 1e-9),
                     "brier": float(np.mean((pa - y) ** 2)), "auc_oral_spotlight_vs_poster": auc(top, A[m].values) if top.sum() else float("nan")})
    R = pd.DataFrame(rows); R.to_csv(os.path.join(out, "forecast_scores.csv"), index=False)
    print(R.round(4).to_string(index=False))
    tests = {}
    for a, b in [("M3_tree_calibrated", "M1_raw_mean"), ("M5_multi_dimension_tree_calibrated", "M4_multi_dimension")]:
        d = np.array([auc(S.y.values[i], S[a].values[i]) - auc(S.y.values[i], S[b].values[i]) for i in idx])
        tests[f"{a} minus {b}"] = {"auc_difference": float(auc(S.y, S[a]) - auc(S.y, S[b])), "ci95": [float(np.quantile(d, .025)), float(np.quantile(d, .975))],
                                   "share_of_boots_above_0": float((d > 0).mean())}
    print(json.dumps(tests, indent=1))
    json.dump({"sha256": h, "matches_published": ok, "decision_counts": counts, "scored": int(len(S)), "real_accept_rate": rate,
               "assumed_accept_rate": 0.32, "scores": rows, "paired_tests": tests}, open(os.path.join(out, "forecast_summary.json"), "w"), indent=1)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.linewidth": 1.4, "axes.labelweight": "bold", "axes.titleweight": "bold"})
    fig, ax = plt.subplots(figsize=(7.4, 6.4))
    for m in MODELS:
        o = np.argsort(-S[m].values); y = S.y.values[o]
        tpr = np.concatenate([[0], np.cumsum(y) / y.sum()]); fpr = np.concatenate([[0], np.cumsum(1 - y) / (1 - y).sum()])
        ax.plot(fpr, tpr, lw=2.4, color=COL[m], label=f"{NICE[m]} (AUC {auc(S.y, S[m]):.3f})")
    ax.plot([0, 1], [0, 1], ls="--", color="black", lw=1.2, label="chance")
    ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02); ax.set_xlabel("False positive rate", labelpad=8); ax.set_ylabel("True positive rate", labelpad=8)
    ax.set_title(f"Pre-registered ICLR 2027 forecast vs real decisions ({len(S):,} papers)", pad=10)
    ax.legend(loc="lower right", frameon=True, edgecolor="black", fontsize=9); ax.grid(alpha=.3)
    for e in ("png", "pdf"):
        fig.savefig(os.path.join(out, f"fig_forecast_roc.{e}"), dpi=900, bbox_inches="tight")
    print("saved to", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "dec16/results")
