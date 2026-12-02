"""Stage 10: publication figures (900 dpi PNG + vector PDF). Each figure is independent."""
import os, json
import numpy as np
import pandas as pd
from common import PROJ, CFG, D_PROC, O, log, jload, res_get, safe, mpl_setup, pad_axis, savefig, COL, PALETTE

plt = mpl_setup()
OA, OE, OT, OX = O["analysis"], O["eval"], O["tree"], O["taxonomy"]
MCOL = {"tree": COL["red"], "kmeans": COL["blue"], "balanced_kmeans": COL["green"], "ward": COL["orange"], "recursive_2means": COL["purple"],
        "random": COL["brown"]}
MNAME = {"tree": "Blossom tree (ours)", "kmeans": "k-means", "balanced_kmeans": "balanced k-means", "ward": "Ward", "recursive_2means": "recursive 2-means tree",
         "random": "random"}


def rd(p):
    return pd.read_csv(p) if os.path.exists(p) else None


def bar_style():
    return dict(edgecolor="black", linewidth=1.2)


def line_style(c):
    return dict(color=c, lw=2.0, marker="o", ms=5.5, markeredgecolor="black", markeredgewidth=1.0)


@safe("figure: tree levels")
def fig_levels():
    d = rd(os.path.join(OT, "tree_levels.csv"))
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.bar(d.level, d.nodes_out, color=COL["blue"], **bar_style(), label="nodes after the level")
    ax.set_yscale("log"); ax.set_xlabel("merge level"); ax.set_ylabel("number of nodes (log scale)")
    ax.set_xticks(d.level)
    if d.nn1_coverage.notna().any():
        ax2 = ax.twinx()
        m = d.nn1_coverage.notna()
        ax2.plot(d.level[m], d.nn1_coverage[m], **line_style(COL["red"]), label="nearest neighbour inside block")
        ax2.set_ylim(0, 1.08); ax2.set_ylabel("share in the same matching block")
        ax2.legend(loc="upper center")
    ax.legend(loc="upper right")
    ax.set_title(f"Blossom tree over {int(d.nodes_in.iloc[0]):,} ICLR 2027 submissions")
    savefig(fig, "fig01_tree_levels")


@safe("figure: description quality per level")
def fig_desc_quality():
    d = rd(os.path.join(OE, "eval_per_level.csv"))
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.6))
    ax = axs[0]
    for c, col, nm in [("faithfulness", COL["green"], "member papers fit"), ("outsider_fit", COL["red"], "nearest outside paper fits"),
                       ("informativeness", COL["blue"], "captures specific problem")]:
        ax.plot(d.level, d[c], **line_style(col), label=nm)
        ax.fill_between(d.level, d[c + "_ci_lo"], d[c + "_ci_hi"], color=col, alpha=0.18)
    ax.set_xlabel("tree level"); ax.set_ylabel("judge probability"); ax.set_title("Faithful and specific descriptions"); ax.legend(loc="best")
    pad_axis(ax)
    ax = axs[1]
    ax.plot(d.level, d.entail_min, **line_style(COL["orange"]), label="entailed by both children")
    ax.fill_between(d.level, d.entail_min_ci_lo, d.entail_min_ci_hi, color=COL["orange"], alpha=0.18)
    ax.plot(d.level, d.specificity_gap, **line_style(COL["purple"]), label="specificity gap (member - outsider)")
    ax.set_xlabel("tree level"); ax.set_ylabel("score"); ax.set_title("Entailment and specificity"); ax.legend(loc="best"); pad_axis(ax)
    ax = axs[2]
    kinds = [(c, n, col) for c, n, col in [("membership_auc_random", "random outside paper", COL["green"]),
                                            ("membership_auc_cousin", "neighbouring branch", COL["blue"]),
                                            ("membership_auc", "nearest to topic centre", COL["orange"])] if c in d]
    w = 0.8 / max(1, len(kinds))
    for k, (c, n, col) in enumerate(kinds):
        ax.bar(d.level + (k - (len(kinds) - 1) / 2) * w, d[c], w, color=col, label=n, **bar_style())
    ax.axhline(0.5, color=COL["red"], lw=1.6, ls="--", label="chance")
    ax.set_ylim(0, 1.08); ax.set_xlabel("tree level"); ax.set_ylabel("AUC member vs outside paper"); ax.set_title("Does the description separate members?")
    ax.legend(fontsize=7.5)
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig02_description_quality")


@safe("figure: structure vs human labels")
def fig_structure():
    d = rd(os.path.join(OT, "structure_flat_metrics.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6))
    for ax, col, yl in [(axs[0], "NMI_area", "NMI with OpenReview primary area"), (axs[1], "keyword_jaccard_idf", "author-keyword overlap (idf-weighted)")]:
        for m in ["tree", "kmeans", "balanced_kmeans", "ward", "recursive_2means", "random"]:
            g = d[d.method == m].sort_values("K")
            ax.plot(g.K, g[col], **line_style(MCOL[m]), label=MNAME[m])
        ax.set_xscale("log"); ax.set_xlabel("number of clusters K (log scale)"); ax.set_ylabel(yl); pad_axis(ax, "y")
    axs[0].legend(loc="best"); axs[0].set_title("Agreement with human area labels"); axs[1].set_title("Keyword coherence of clusters")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig03_structure_vs_labels")


@safe("figure: hierarchy metrics")
def fig_hier():
    d = rd(os.path.join(OT, "structure_hierarchy_metrics.csv"))
    cols = [("dendrogram_purity_area", "dendrogram purity (areas)"), ("kfree_area_macro", "K-free best-node IoU (areas)"),
            ("dasgupta_vs_random", "Dasgupta cost / random (lower better)")]
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(d))]
    for ax, (c, t) in zip(axs, cols):
        ax.barh(d.hierarchy, d[c], color=colors, **bar_style())
        ax.set_title(t); ax.invert_yaxis(); pad_axis(ax, "x", 0.05)
        for i, v in enumerate(d[c]):
            ax.text(v, i, f" {v:.3f}", va="center", fontsize=8)
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig04_hierarchy_metrics")


@safe("figure: review scores")
def fig_scores():
    d = rd(os.path.join(OA, "review_scores_eta2.csv"))
    r = d[d.dim == "rating_mean"]
    fig, axs = plt.subplots(1, 2, figsize=(13.5, 4.8))
    ax = axs[0]
    t = r[r.method == "tree"].sort_values("K")
    ax.plot(t.K, t.eta2, **line_style(MCOL["tree"]), label=MNAME["tree"])
    ax.plot(t.K, t.null_mean, color=COL["brown"], lw=1.8, ls="--", label="random grouping (same sizes)")
    for m in ["kmeans", "balanced_kmeans", "ward", "recursive_2means"]:
        g = r[r.method == m].sort_values("K")
        if len(g):
            ax.plot(g.K, g.eta2, **line_style(MCOL[m]), label=MNAME[m])
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("number of research areas K (log)"); ax.set_ylabel("eta squared of mean rating (log)")
    ax.set_title("Share of rating variance explained"); ax.legend(fontsize=7.5)
    ax = axs[1]
    t2 = d[(d.method == "tree")]
    for i, dim in enumerate(["rating_mean", "soundness_mean", "presentation_mean", "informativeness_mean", "rating_std", "withdrawn"]):
        g = t2[t2.dim == dim].sort_values("K")
        ax.plot(g.K, g.excess, **line_style(PALETTE[i % 6]), label=dim.replace("_mean", ""))
    ax.axhline(0, color="black", lw=1.2)
    ax.set_xscale("log"); ax.set_xlabel("number of research areas K (log)"); ax.set_ylabel("eta squared above random grouping")
    ax.set_title("Tree areas explain every review dimension"); ax.legend(fontsize=7.5); pad_axis(ax, "y")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig05_review_scores")


@safe("figure: taxonomy")
def fig_taxonomy():
    d = rd(os.path.join(OX, "taxonomy_agreement.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(15, 5.2))
    ax = axs[0]
    cols = [COL["red"] if t == "weakness" else COL["green"] for t in d.type]
    ax.bar(range(len(d)), d.prevalence_q14_all, color=cols, **bar_style())
    ax.set_xticks(range(len(d))); ax.set_xticklabels(d.category.str.replace("s_", "+"), rotation=55, ha="right")
    ax.set_ylabel("share of reviews"); ax.set_title("What reviewers criticise (red) and praise (green)"); pad_axis(ax, "y")
    ax = axs[1]
    x = np.arange(len(d)); w = 0.27
    for i, (c, nm, col) in enumerate([("kappa_q14_q32", "14B vs 32B", COL["blue"]), ("kappa_q14_phi4", "14B vs phi-4", COL["orange"]),
                                      ("kappa_q14_vs_majority_of_3", "14B vs majority of 3", COL["purple"])]):
        ax.bar(x + (i - 1) * w, d[c], w, color=col, label=nm, **bar_style())
    ax.set_xticks(x); ax.set_xticklabels(d.category.str.replace("s_", "+"), rotation=55, ha="right")
    ax.set_ylabel("Cohen's kappa"); ax.set_title("Tagging agreement across models"); ax.legend(); pad_axis(ax, "y")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig06_taxonomy")


@safe("figure: criticism-rating model")
def fig_forest():
    d = rd(os.path.join(OX, "criticism_rating_model.csv"))
    d = d[~d.term.isin(["confidence", "log_words"])].sort_values("coef")
    fig, ax = plt.subplots(figsize=(7.8, 6.4))
    cols = [COL["red"] if not t.startswith("s_") else COL["green"] for t in d.term]
    y = np.arange(len(d))
    ax.errorbar(d.coef, y, xerr=[d.coef - d.ci_lo, d.ci_hi - d.coef], fmt="none", ecolor="black", elinewidth=1.4, capsize=3)
    ax.scatter(d.coef, y, c=cols, s=60, edgecolors="black", linewidths=1.0, zorder=3)
    ax.axvline(0, color="black", lw=1.2)
    ax.set_yticks(y); ax.set_yticklabels(d.term.str.replace("s_", "praise: "))
    ax.set_xlabel("change in review rating (95% CI, area fixed effects)"); ax.set_title("Which criticism costs points")
    pad_axis(ax, "x")
    savefig(fig, "fig07_criticism_rating")


@safe("figure: area critique profiles")
def fig_profiles():
    d = rd(os.path.join(OX, "node_critique_profiles.csv"))
    if d is None or not len(d):
        return
    from s06_taxonomy import WCATS
    Ks = sorted(d.K.unique())
    K = min(Ks, key=lambda k: abs(k - 20))
    g = d[(d.K == K) & d.category.isin(WCATS)]
    M = g.pivot_table(index="cluster", columns="category", values="lift")
    S = g.pivot_table(index="cluster", columns="category", values="significant")
    parts = np.load(os.path.join(OT, "parts_tree.npz"))
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"), [])}
    L = int(g.level.iloc[0])
    lab, anc = parts[f"L{L}"], parts[f"A{L}"]
    names = []
    for c in M.index:
        a = int(anc[lab == c][0])
        names.append((R.get(a, {}).get("label") or f"area {c}")[:38])
    fig, ax = plt.subplots(figsize=(1.0 + 0.62 * M.shape[1], 1.2 + 0.36 * M.shape[0]))
    im = ax.imshow(np.log2(M.values.clip(0.25, 4)), cmap="RdBu_r", vmin=-1.2, vmax=1.2, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            star = "*" if S.values[i, j] == 1 else ""
            ax.text(j, i, f"{v:.1f}{star}", ha="center", va="center", fontsize=7, color="black")
    ax.set_xticks(range(M.shape[1])); ax.set_xticklabels(M.columns, rotation=50, ha="right")
    ax.set_yticks(range(M.shape[0])); ax.set_yticklabels(names, fontsize=8)
    cb = fig.colorbar(im, ax=ax, fraction=0.03); cb.set_label("log2 lift vs conference average")
    ax.set_title(f"Critique profile of the {M.shape[0]} top-level research areas (* = FDR q < 0.05)")
    savefig(fig, "fig08_area_critique_profiles")


@safe("figure: intrusion")
def fig_intrusion():
    d = rd(os.path.join(OE, "intrusion_summary.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(13.5, 4.7))
    ax = axs[0]
    for m in ["tree", "kmeans", "balanced_kmeans", "ward", "recursive_2means"]:
        g = d[(d.method == m) & (d.variant == "papers")].sort_values("K")
        if len(g):
            ax.plot(g.K, g.accuracy, **line_style(MCOL[m]), label=MNAME[m])
    g = d[(d.method == "tree") & (d.variant == "with_description")].sort_values("K")
    if len(g):
        ax.plot(g.K, g.accuracy, color=MCOL["tree"], lw=2.2, ls="--", marker="s", ms=6, markeredgecolor="black", label="tree + its description")
    ax.axhline(0.2, color="black", lw=1.2, ls=":", label="chance")
    ax.set_xscale("log"); ax.set_xlabel("K (log)"); ax.set_ylabel("odd-one-out accuracy"); ax.set_title("Can a judge spot the paper that does not belong?")
    ax.legend(fontsize=7.5); pad_axis(ax, "y")
    ax = axs[1]
    s = d.groupby(["method", "variant"]).apply(lambda x: np.average(x.accuracy, weights=x.n), include_groups=False).reset_index(name="acc")
    lbl = [f"{MNAME.get(a, a)}\n{b.replace('_', ' ')}" for a, b in zip(s.method, s.variant)]
    ax.bar(range(len(s)), s.acc, color=[MCOL.get(m, COL["blue"]) for m in s.method], **bar_style())
    ax.set_xticks(range(len(s))); ax.set_xticklabels(lbl, rotation=60, ha="right", fontsize=7.5)
    ax.axhline(0.2, color="black", lw=1.2, ls=":")
    ax.set_ylabel("accuracy (all levels)"); ax.set_title("Overall"); pad_axis(ax, "y")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig09_intrusion")


@safe("figure: judge ladder")
def fig_ladder():
    a = rd(os.path.join(OE, "judge_ladder_agreement.csv")); s = rd(os.path.join(OE, "judge_ladder_summary.csv"))
    js = list(s.judge)
    M = a.pivot(index="judge_a", columns="judge_b", values="spearman").loc[js, js]
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.8))
    ax = axs[0]
    im = ax.imshow(M.values, cmap="viridis", vmin=0, vmax=1)
    for i in range(len(js)):
        for j in range(len(js)):
            ax.text(j, i, f"{M.values[i, j]:.2f}", ha="center", va="center", color="white" if M.values[i, j] < 0.6 else "black", fontsize=9)
    ax.set_xticks(range(len(js))); ax.set_xticklabels(js); ax.set_yticks(range(len(js))); ax.set_yticklabels(js)
    fig.colorbar(im, ax=ax, fraction=0.045); ax.set_title("Spearman agreement between judges")
    ax = axs[1]
    cols = [(c, n, col) for c, n, col in [("auc_member_vs_random", "vs random outside paper", COL["green"]),
                                           ("auc_member_vs_cousin", "vs neighbouring branch", COL["blue"]),
                                           ("member_vs_outsider_auc", "vs nearest outside paper", COL["orange"])] if c in s]
    x = np.arange(len(js)); w = 0.8 / max(1, len(cols))
    for k, (c, n, col) in enumerate(cols):
        ax.bar(x + (k - (len(cols) - 1) / 2) * w, s[c], w, color=col, label=n, **bar_style())
    ax.set_xticks(x); ax.set_xticklabels(js)
    ax.axhline(0.5, color=COL["red"], ls="--", lw=1.5, label="chance")
    ax.set_ylim(0, 1.08); ax.set_ylabel("AUC"); ax.set_title("Every judge separates member papers"); ax.legend(fontsize=7.5)
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig10_judge_ladder")


@safe("figure: held-out utility")
def fig_utility():
    d = rd(os.path.join(OA, "utility_heldout.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(13.5, 4.7))
    for ax, col, yl in [(axs[0], "rating_spearman", "Spearman with true mean rating"), (axs[1], "weakness_mean_auc", "mean AUC over weakness categories")]:
        if col not in d:
            continue
        for m in ["tree", "kmeans"]:
            g = d[d.method == m].sort_values("K")
            ax.plot(g.K, g[col], **line_style(MCOL[m]), label=MNAME[m])
        for m, c, ls in [("primary_area", COL["green"], "--"), ("nearest_20_papers", COL["orange"], "-."), ("conference_mean", COL["brown"], ":")]:
            v = d[d.method == m][col]
            if len(v) and np.isfinite(v.iloc[0]):
                ax.axhline(v.iloc[0], color=c, ls=ls, lw=1.8, label=m.replace("_", " "))
        ax.set_xscale("log"); ax.set_xlabel("K (log)"); ax.set_ylabel(yl); pad_axis(ax, "y")
    axs[0].set_title("Predicting held-out papers' ratings from their area"); axs[1].set_title("Predicting which weaknesses reviewers raise")
    axs[0].legend(fontsize=7.5)
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig11_heldout_utility")


@safe("figure: navigation")
def fig_nav():
    e = rd(os.path.join(OA, "navigation_embedding_by_depth.csv"))
    l = rd(os.path.join(OE, "navigation_llm_items.csv"))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if e is not None:
        ax.plot(e.depth, e.right, **line_style(COL["blue"]), label="embedding match to child descriptions")
    if l is not None and len(l):
        g = l.groupby("depth").llm_right.mean()
        ax.plot(g.index, g.values, **line_style(COL["red"]), label="LLM reads the two child descriptions")
    ax.axhline(0.5, color="black", ls=":", lw=1.2, label="chance")
    ax.set_xlabel("depth below the root"); ax.set_ylabel("correct branch chosen"); ax.set_title("Navigating held-out papers using descriptions only")
    ax.legend(); pad_axis(ax)
    savefig(fig, "fig12_navigation")


@safe("figure: stability")
def fig_stability():
    d = rd(os.path.join(OT, "stability.csv"))
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    for i, (v, g) in enumerate(d.groupby("variant")):
        g = g.sort_values("K")
        ax.plot(g.K, g.NMI, **line_style(PALETTE[i % 6]), label=v.replace("_", " "))
    ax.set_xscale("log"); ax.set_xlabel("K (log)"); ax.set_ylabel("NMI with the main tree"); ax.set_title("Robustness of the tree")
    ax.legend(fontsize=7.5); pad_axis(ax, "y")
    savefig(fig, "fig13_stability")


@safe("figure: crowdedness and novelty")
def fig_crowd():
    d = rd(os.path.join(O["radar"], "crowdedness.csv"))
    if d is None or "novelty_rate" not in d:
        return
    d = d.dropna(subset=["novelty_rate"])
    d["dec"] = pd.qcut(d.density_z, 10, labels=False, duplicates="drop")
    g = d.groupby("dec").agg(nov=("novelty_rate", "mean"), se=("novelty_rate", lambda x: x.std() / np.sqrt(len(x))), rat=("rating_mean", "mean"))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.errorbar(g.index + 1, g.nov, yerr=1.96 * g.se, **line_style(COL["red"]), capsize=3, label="share of reviews citing limited novelty")
    ax.set_xlabel("crowdedness decile (1 = most isolated, 10 = most crowded)"); ax.set_ylabel("novelty criticism rate")
    ax2 = ax.twinx(); ax2.plot(g.index + 1, g.rat, **line_style(COL["blue"]), label="mean rating"); ax2.set_ylabel("mean rating")
    ax.set_title("Crowded topics draw more novelty criticism"); ax.legend(loc="upper left"); ax2.legend(loc="lower right")
    pad_axis(ax)
    savefig(fig, "fig14_crowdedness")


@safe("figure: critic and membership")
def fig_critic():
    c = rd(os.path.join(OE, "critic_summary.csv")); m = rd(os.path.join(OE, "membership_tree_vs_baselines.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.7))
    if c is not None:
        ax = axs[0]
        ax.bar(c.method.str.replace("_", " "), c.recall_at_3, color=PALETTE[:len(c)], **bar_style())
        ax.set_ylabel("recall@3 of raised weakness categories"); ax.set_title("Pre-submission critic on held-out papers")
        ax.tick_params(axis="x", rotation=25); pad_axis(ax, "y")
    if m is not None:
        ax = axs[1]
        ks = sorted(m.K.unique())
        x = np.arange(len(ks)); meths = [mm for mm in ["tree", "kmeans", "balanced_kmeans", "ward", "recursive_2means"] if mm in set(m.method)]
        w = 0.8 / max(1, len(meths))
        for i, mm in enumerate(meths):
            g = m[m.method == mm].set_index("K").reindex(ks)
            ax.bar(x + (i - len(meths) / 2 + 0.5) * w, g.auc, w, color=MCOL[mm], label=MNAME[mm], **bar_style())
        ax.axhline(0.5, color="black", ls=":", lw=1.2)
        ax.set_xticks(x); ax.set_xticklabels([f"K = {k}" for k in ks]); ax.set_ylabel("member vs outsider AUC")
        ax.set_title("Descriptions: tree vs baseline clusters"); ax.legend(fontsize=7.5); pad_axis(ax, "y")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig15_critic_membership")


@safe("figure: calibration and discussion")
def fig_cal():
    c = rd(os.path.join(O["calibration"], "calibrated_scores.csv"))
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
    ax = axs[0]
    if c is not None:
        hb = ax.hexbin(c.rating_mean, c.calibrated_tree, gridsize=40, cmap="viridis", mincnt=1, bins="log", edgecolors="none")
        lo, hi = c.rating_mean.min(), c.rating_mean.max()
        ax.plot([lo, hi], [lo, hi], color=COL["red"], lw=1.6, ls="--")
        fig.colorbar(hb, ax=ax, fraction=0.045).set_label("papers (log)")
        ax.set_xlabel("raw mean rating"); ax.set_ylabel("tree-calibrated rating"); ax.set_title("Empirical-Bayes calibration"); pad_axis(ax)
    ax = axs[1]
    P["bin"] = pd.cut(P.rating_mean, [0, 1.5, 2.0, 2.5, 3.0, 4.1], labels=["<=1.5", "1.5-2", "2-2.5", "2.5-3", ">3"])
    g = P.groupby("bin", observed=True).agg(resp=("has_author_response", "mean"), rais=("sig_raise", lambda x: (x > 0).mean()))
    x = np.arange(len(g)); w = 0.38
    ax.bar(x - w / 2, g.resp, w, color=COL["blue"], label="author responded", **bar_style())
    ax.bar(x + w / 2, g.rais, w, color=COL["green"], label="a reviewer signals a raised score", **bar_style())
    ax.set_xticks(x); ax.set_xticklabels(g.index); ax.set_xlabel("mean rating"); ax.set_ylabel("share of papers"); ax.set_title("Rebuttal engagement")
    ax.legend(); pad_axis(ax, "y")
    fig.tight_layout(w_pad=3)
    savefig(fig, "fig16_calibration_discussion")


def main():
    for f in [fig_levels, fig_desc_quality, fig_structure, fig_hier, fig_scores, fig_taxonomy, fig_forest, fig_profiles, fig_intrusion, fig_ladder,
              fig_utility, fig_nav, fig_stability, fig_crowd, fig_critic, fig_cal]:
        f()
    log(f"figures in {O['figures']}: {len([x for x in os.listdir(O['figures']) if x.endswith('.png')])} PNG files")


if __name__ == "__main__":
    main()
