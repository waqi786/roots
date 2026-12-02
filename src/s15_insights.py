"""Stage 15: new review-science analyses that use the tree, the critique tags and the discussion threads.

(1) Fixable vs fatal criticism: which criticisms precede a reviewer saying they raised their score (rebuttal), and
    which precede withdrawal. Paper-level logistic models with area fixed effects and the paper's initial rating.
(2) What drives reviewer disagreement: rating spread within a paper explained by the criticisms raised.
(3) Why an area scores lower: the gap between an area's mean rating and the conference mean decomposed into the
    contribution of each criticism and praise (prevalence difference x rating cost).
(4) Review-content homogeneity: how much of each criticism's variance the tree explains vs k-means at the same K.
(5) Split-half replication of the area critique profiles (reviews split in two random halves).
(6) Critique profiles of the topic tree vs the 21 human primary areas (does the tree reveal structure inside areas?).
"""
import os
import numpy as np
import pandas as pd
from scipy import stats
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, res_update, rnd, safe, mpl_setup, pad_axis, savefig, COL, PALETTE
from treelib import Hier, level_partitions
from s06_taxonomy import WCATS, SCATS, WEAK, STRONG

OI = os.path.join(O["analysis"], "insights")
os.makedirs(OI, exist_ok=True)
CTX = {}


def load():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    TG = pd.read_parquet(os.path.join(O["taxonomy"], "review_tags.parquet"))
    TG = TG[TG.parsed == 1]
    RV = pd.read_parquet(os.path.join(D_PROC, "reviews.parquet"), columns=["ridx", "idx", "rating", "confidence", "review_words"])
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    parts = level_partitions(H)
    EL = jload(os.path.join(O["tree"], "eval_levels.json"))
    FP = dict(np.load(os.path.join(O["baselines"], "flat_partitions.npz")))
    PT = TG.groupby("idx")[WCATS + SCATS].mean().reindex(range(len(P)))       # share of a paper's reviews raising each category
    CTX.update(P=P, TG=TG, RV=RV, H=H, parts=parts, lvK=dict(zip(EL["eval_levels"], EL["K"])), FP=FP, PT=PT,
               R={r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"), [])})


def logit(y, X, names):
    import statsmodels.api as sm
    Xc = sm.add_constant(X)
    m = sm.Logit(y, Xc).fit(disp=0, maxiter=200, method="lbfgs")
    ci = np.asarray(m.conf_int())
    out = pd.DataFrame({"term": ["const"] + names, "coef": m.params, "ci_lo": ci[:, 0], "ci_hi": ci[:, 1], "p": m.pvalues})
    out["odds_ratio"] = np.exp(out.coef)
    return out[out.term != "const"].reset_index(drop=True), m


def design(P, PT, cats, extra):
    import pandas as pd
    D = pd.concat([PT[cats].fillna(0).reset_index(drop=True), P[extra].reset_index(drop=True)], axis=1)
    A = pd.get_dummies(P.paper_primary_area.astype(str).reset_index(drop=True), prefix="area", drop_first=True).astype(float)
    return pd.concat([D, A], axis=1).astype(float)


@safe("insight: fixable vs fatal criticism (rebuttal raise signal, withdrawal)")
def fixable():
    P, PT = CTX["P"], CTX["PT"]
    cats = WCATS + SCATS
    ok = PT[cats].notna().all(1).values
    Pa = P[ok].reset_index(drop=True); PTa = PT[ok].reset_index(drop=True)
    # raise signal among active papers whose authors responded (a raise is only possible after a rebuttal)
    m1 = (Pa.paper_status == CFG["statuses"][0]) & (Pa.has_author_response == 1)
    Xr = design(Pa[m1], PTa[m1], cats, ["rating_mean", "n_reviews"])
    tr, _ = logit((Pa[m1].sig_raise > 0).astype(int).values, Xr.values, list(Xr.columns))
    tr = tr[tr.term.isin(cats + ["rating_mean"])]
    tr.to_csv(os.path.join(OI, "raise_signal_logit.csv"), index=False)
    Xw = design(Pa, PTa, cats, ["rating_mean", "n_reviews"])
    tw, _ = logit(Pa.withdrawn.values.astype(int), Xw.values, list(Xw.columns))
    tw = tw[tw.term.isin(cats + ["rating_mean"])]
    tw.to_csv(os.path.join(OI, "withdrawal_logit.csv"), index=False)
    w = tr[tr.term.isin(WCATS)].sort_values("odds_ratio")
    ww = tw[tw.term.isin(WCATS)].sort_values("odds_ratio", ascending=False)
    res_update("insights", {"raise_signal_papers": int(m1.sum()), "raise_signal_rate": rnd((Pa[m1].sig_raise > 0).mean()),
                            "most_fixable_criticism": {r.term: {"odds_ratio": rnd(r.odds_ratio), "p": float(r.p)} for _, r in w.tail(3).iloc[::-1].iterrows()},
                            "least_fixable_criticism": {r.term: {"odds_ratio": rnd(r.odds_ratio), "p": float(r.p)} for _, r in w.head(3).iterrows()},
                            "withdrawal_criticism": {r.term: {"odds_ratio": rnd(r.odds_ratio), "p": float(r.p)} for _, r in ww.head(4).iterrows()},
                            "withdrawn_share": rnd(Pa.withdrawn.mean())})
    plt = mpl_setup()
    fig, axs = plt.subplots(1, 2, figsize=(14.5, 5.6))
    for ax, t, title in [(axs[0], tr, "After rebuttal: odds that a reviewer signals a raised score"), (axs[1], tw, "Odds that the paper is withdrawn")]:
        d = t[t.term.isin(WCATS)].sort_values("odds_ratio")
        y = np.arange(len(d))
        ax.errorbar(d.odds_ratio, y, xerr=[d.odds_ratio - np.exp(d.ci_lo), np.exp(d.ci_hi) - d.odds_ratio], fmt="none", ecolor="black", elinewidth=1.4, capsize=3)
        ax.scatter(d.odds_ratio, y, c=[COL["green"] if v > 1 else COL["red"] for v in d.odds_ratio], s=62, edgecolors="black", linewidths=1.0, zorder=3)
        ax.axvline(1, color="black", lw=1.2)
        ax.set_yticks(y); ax.set_yticklabels(d.term); ax.set_xscale("log"); ax.set_xlabel("odds ratio if all reviews raise it (95% CI, log)")
        ax.set_title(title); pad_axis(ax, "x")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig17_fixable_vs_fatal")
    log("fixable: " + ", ".join(f"{r.term} OR={r.odds_ratio:.2f}" for _, r in w.iterrows()))


@safe("insight: drivers of reviewer disagreement")
def disagreement():
    import statsmodels.api as sm
    P, PT = CTX["P"], CTX["PT"]
    cats = WCATS + SCATS
    ok = PT[cats].notna().all(1).values & (P.n_reviews.values >= 2)
    Xd = design(P[ok], PT[ok], cats, ["rating_mean", "n_reviews"])
    # a criticism raised by some but not all reviewers is what disagreement looks like: use p(1-p) as the 'split' feature
    split = (PT[ok][WCATS].fillna(0) * (1 - PT[ok][WCATS].fillna(0))).reset_index(drop=True)
    split.columns = ["split_" + c for c in WCATS]
    Xd = pd.concat([Xd, split], axis=1).astype(float)
    fit = sm.OLS(P[ok].rating_std.values, sm.add_constant(Xd.values)).fit(cov_type="HC1")
    names = ["const"] + list(Xd.columns)
    ci = np.asarray(fit.conf_int())
    co = pd.DataFrame({"term": names, "coef": fit.params, "ci_lo": ci[:, 0], "ci_hi": ci[:, 1], "p": fit.pvalues})
    co = co[co.term.str.startswith("split_") | co.term.isin(cats)]
    co.to_csv(os.path.join(OI, "disagreement_model.csv"), index=False)
    sp = co[co.term.str.startswith("split_")].sort_values("coef", ascending=False)
    res_update("insights", {"disagreement_r2": rnd(fit.rsquared),
                            "most_divisive_criticism": {r.term.replace("split_", ""): {"coef": rnd(r.coef), "p": float(r.p)} for _, r in sp.head(4).iterrows()}})
    log(f"disagreement model R2={fit.rsquared:.3f}; most divisive: {list(sp.term.head(3))}")


@safe("insight: why an area scores lower (rating-gap decomposition)")
def gap_decomposition():
    P, TG, RV, parts, R, H = CTX["P"], CTX["TG"], CTX["RV"], CTX["parts"], CTX["R"], CTX["H"]
    co = pd.read_csv(os.path.join(O["taxonomy"], "criticism_rating_model.csv")).set_index("term").coef
    cats = [c for c in WCATS + SCATS if c in co.index]
    L = min(parts, key=lambda l: abs(len(np.unique(parts[l][0])) - 20))
    lab, anc = parts[L]
    D = TG.merge(RV, on=["ridx", "idx"])
    D["node"] = lab[D.idx.values]
    glob_prev = D[cats].mean(); glob_r = D.rating.mean()
    rows = []
    for c_, g in D.groupby("node"):
        a = int(anc[lab == c_][0])
        dprev = g[cats].mean() - glob_prev
        contrib = dprev * co[cats]
        row = {"cluster": int(c_), "label": R.get(a, {}).get("label", f"area {c_}"), "reviews": len(g), "rating_gap": g.rating.mean() - glob_r,
               "explained_by_critiques": contrib.sum()}
        row.update({f"contrib_{k}": v for k, v in contrib.items()})
        rows.append(row)
    G = pd.DataFrame(rows).sort_values("rating_gap")
    G.to_csv(os.path.join(OI, "area_rating_gap_decomposition.csv"), index=False)
    r = stats.pearsonr(G.rating_gap, G.explained_by_critiques)[0]
    res_update("insights", {"gap_decomposition_level": int(L), "gap_decomposition_areas": int(len(G)), "gap_explained_correlation": rnd(r),
                            "lowest_area": {"label": G.iloc[0].label, "gap": rnd(G.iloc[0].rating_gap), "explained": rnd(G.iloc[0].explained_by_critiques)},
                            "highest_area": {"label": G.iloc[-1].label, "gap": rnd(G.iloc[-1].rating_gap), "explained": rnd(G.iloc[-1].explained_by_critiques)}})
    plt = mpl_setup()
    top_c = [c for c in cats]
    M = G[[f"contrib_{c}" for c in top_c]].values
    fig, ax = plt.subplots(figsize=(14, 0.42 * len(G) + 2.2))
    y = np.arange(len(G))
    pos_left = np.zeros(len(G)); neg_left = np.zeros(len(G))
    cols = {c: (COL["red"] if c in WCATS else COL["green"]) for c in top_c}
    shades = {}
    for k, c in enumerate(top_c):
        base = PALETTE[k % len(PALETTE)]
        shades[c] = base
    for k, c in enumerate(top_c):
        v = M[:, k]
        left = np.where(v >= 0, pos_left, neg_left)
        ax.barh(y, v, left=left, color=shades[c], edgecolor="black", linewidth=0.8, label=c.replace("s_", "praise: "))
        pos_left += np.where(v >= 0, v, 0); neg_left += np.where(v < 0, v, 0)
    ax.scatter(G.rating_gap, y, marker="D", s=46, color="black", zorder=4, label="observed rating gap")
    ax.axvline(0, color="black", lw=1.2)
    ax.set_yticks(y); ax.set_yticklabels([str(s)[:42] for s in G.label], fontsize=8)
    ax.set_xlabel("contribution to the area's rating gap vs the conference (rating points)")
    ax.set_title(f"Why research areas score differently: criticism and praise explain the gap (r = {r:.2f})")
    ax.legend(fontsize=6.5, ncol=4, loc="lower right"); pad_axis(ax, "x")
    savefig(fig, "fig18_area_gap_decomposition")
    log(f"gap decomposition: correlation between observed and critique-explained gap r={r:.3f}")


@safe("insight: review-content homogeneity, tree vs k-means vs primary areas")
def homogeneity():
    P, PT, parts, lvK, FP = CTX["P"], CTX["PT"], CTX["parts"], CTX["lvK"], CTX["FP"]
    from s09_analysis import eta2
    ok = PT[WCATS].notna().all(1).values
    rows = []
    for L, K in lvK.items():
        for meth, lab in [("tree", parts[L][0])] + [(m, FP[f"{m}_K{K}"]) for m in ["kmeans", "ward", "balanced_kmeans"] if f"{m}_K{K}" in FP]:
            for c in WCATS + SCATS:
                rows.append({"method": meth, "K": K, "category": c, "eta2": eta2(PT[c].values[ok], np.asarray(lab)[ok])})
    area = P.paper_primary_area.astype(str).values
    for c in WCATS + SCATS:
        rows.append({"method": "primary_area", "K": int(P.paper_primary_area.nunique()), "category": c, "eta2": eta2(PT[c].values[ok], area[ok])})
    Hm = pd.DataFrame(rows)
    Hm.to_csv(os.path.join(OI, "critique_homogeneity_eta2.csv"), index=False)
    s = Hm.groupby(["method", "K"]).eta2.mean().reset_index()
    t20 = s[(s.method == "tree")].iloc[(s[s.method == "tree"].K - 20).abs().argsort()[:1]]
    res_update("insights", {"critique_eta2_mean": {f"{r.method}_K{int(r.K)}": rnd(r.eta2) for _, r in s.iterrows()},
                            "tree_vs_area_at_K20": {"tree": rnd(t20.eta2.iloc[0]), "primary_area": rnd(s[s.method == "primary_area"].eta2.iloc[0])}})
    log("critique homogeneity (mean eta2 over 19 categories) computed")


@safe("insight: split-half replication of area critique profiles")
def replication():
    TG, parts = CTX["TG"], CTX["parts"]
    rng = np.random.default_rng(SEED + 15)
    rows = []
    for L in parts:
        K = len(np.unique(parts[L][0]))
        if not (10 <= K <= 400):
            continue
        lab = parts[L][0][TG.idx.values]
        half = rng.random(len(TG)) < 0.5
        A = pd.DataFrame(TG[WCATS + SCATS].values[half]).groupby(lab[half]).mean()
        B = pd.DataFrame(TG[WCATS + SCATS].values[~half]).groupby(lab[~half]).mean()
        A, B = A.align(B, join="inner", axis=0)
        la = np.log((A + 0.01) / (A.mean() + 0.01)); lb = np.log((B + 0.01) / (B.mean() + 0.01))
        r = np.corrcoef(la.values.ravel(), lb.values.ravel())[0, 1]
        rows.append({"level": L, "K": K, "split_half_r": r})
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OI, "critique_profile_split_half.csv"), index=False)
    res_update("insights", {"split_half_r_by_K": {int(r.K): rnd(r.split_half_r) for _, r in S.iterrows()}})
    log("split-half replication: " + ", ".join(f"K={int(r.K)} r={r.split_half_r:.2f}" for _, r in S.iterrows()))


@safe("insight figure: homogeneity and replication")
def fig_homog():
    Hm = pd.read_csv(os.path.join(OI, "critique_homogeneity_eta2.csv"))
    S = pd.read_csv(os.path.join(OI, "critique_profile_split_half.csv"))
    plt = mpl_setup()
    fig, axs = plt.subplots(1, 2, figsize=(13.5, 4.8))
    s = Hm.groupby(["method", "K"]).eta2.mean().reset_index()
    cmap = {"tree": COL["red"], "kmeans": COL["blue"], "ward": COL["orange"], "balanced_kmeans": COL["green"]}
    for m, c in cmap.items():
        g = s[s.method == m].sort_values("K")
        axs[0].plot(g.K, g.eta2, color=c, lw=2, marker="o", ms=5.5, markeredgecolor="black", label=m.replace("_", " "))
    pa = s[s.method == "primary_area"]
    if len(pa):
        axs[0].scatter(pa.K, pa.eta2, marker="*", s=220, color=COL["purple"], edgecolors="black", zorder=5, label="21 human primary areas")
    axs[0].set_xscale("log"); axs[0].set_xlabel("K (log)"); axs[0].set_ylabel("mean eta squared over 19 critique categories")
    axs[0].set_title("Research areas explain what reviewers write"); axs[0].legend(fontsize=8); pad_axis(axs[0], "y")
    axs[1].plot(S.K, S.split_half_r, color=COL["green"], lw=2.2, marker="o", ms=6, markeredgecolor="black")
    axs[1].set_xscale("log"); axs[1].set_ylim(0, 1.05); axs[1].set_xlabel("K (log)"); axs[1].set_ylabel("correlation of area profiles between halves")
    axs[1].set_title("Area critique profiles replicate on held-out reviews")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig19_critique_homogeneity_replication")


def main():
    load()
    fixable()
    disagreement()
    gap_decomposition()
    homogeneity()
    replication()
    fig_homog()


if __name__ == "__main__":
    main()
