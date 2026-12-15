"""Three-way comparison of the ROOTS runs: baseline (w_sem=0.75), w_sem=0.5 and the level-aware prompt.

Every number is read from a file in this repository; nothing is typed by hand.
Inputs  : experiments/comparison/data/<run>/  (results.json, eval_per_level_s05.csv, describe_per_level_s04.csv,
          eval_nodes_s05.csv, navigation_llm_items.csv,
          intrusion_summary.csv, tree_md5.txt) and the topic_descriptions.csv of each run.
Outputs : experiments/comparison/headline_comparison.csv, per_level_comparison.csv, description_length_by_level.csv,
          figures/*.png (900 dpi) and figures/*.pdf.

Fairness rule: the baseline and w_sem=0.5 runs also have stage s14 (72B rewrite of the top 394-399 topics); in the
level-aware run s14 rewrote 227 topics and then stopped (GPU out of memory), so its s14 output is not final. So the description evaluation used here is the stage-s05 one for all three runs
(eval_per_level_v1.csv for baseline and w_sem=0.5), before any 72B rewrite. Levels 14-16 hold 1-3 nodes each and are
too noisy to average, so averages use levels 1-13. For the same reason the navigation and intrusion numbers of the
baseline and w_sem=0.5 runs are the stage-s08 ones (the *_v1 files), made before s14. The intrusion test is the one
exception: its s08 first pass is known to be broken (the 3-token answer is cut, about 98% of answers are empty in all
runs) and s14 re-scores it from option probabilities, so the s14 numbers are used and the level-aware value is invalid.

Run from the repository root:  python experiments/comparison/make_comparison.py
"""
import json
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CMP = os.path.join(ROOT, "experiments", "comparison")
FIG = os.path.join(CMP, "figures")
os.makedirs(FIG, exist_ok=True)

RUNS = ["baseline", "w_sem_0.5", "level_aware"]
NAME = {"baseline": "Baseline (w_sem 0.75)", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware prompt"}
COL = {"baseline": "#1f5fbf", "w_sem_0.5": "#e89a1c", "level_aware": "#0f6b38"}   # validated: no CVD fail
HATCH = {"baseline": "", "w_sem_0.5": "//", "level_aware": ".."}
MARK = {"baseline": "o", "w_sem_0.5": "s", "level_aware": "^"}
DESC = {"baseline": os.path.join(ROOT, "results", "tree", "topic_descriptions.csv"),
        "w_sem_0.5": os.path.join(ROOT, "experiments", "w_sem_0.5", "tree", "topic_descriptions.csv"),
        "level_aware": os.path.join(ROOT, "experiments", "level_aware", "tree", "topic_descriptions.csv")}
MAXL = 13

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "black", "axes.linewidth": 1.4,
                     "axes.titleweight": "bold", "axes.labelweight": "bold", "xtick.major.width": 1.2,
                     "ytick.major.width": 1.2, "legend.frameon": True, "legend.edgecolor": "black"})


def load(run, f):
    return os.path.join(CMP, "data", run, f)


R = {r: json.load(open(load(r, "results.json"))) for r in RUNS}
E = {r: pd.read_csv(load(r, "eval_per_level_s05.csv")) for r in RUNS}
MD5 = {r: open(load(r, "tree_md5.txt")).read().strip() for r in RUNS}


def get(r, path, default=np.nan):
    d = R[r]
    for k in path.split("/"):
        if isinstance(d, dict) and k in d:
            d = d[k]
        elif isinstance(d, list) and k.isdigit() and int(k) < len(d):
            d = d[int(k)]
        else:
            return default
    return d


def eval_avg(r, col, weighted):
    d = E[r][(E[r].level <= MAXL) & E[r][col].notna()]
    if weighted:
        return float(np.average(d[col], weights=d.nodes_evaluated))
    return float(d[col].mean())


def intrusion(r, variant):
    d = pd.read_csv(load(r, "intrusion_summary.csv"))
    d = d[(d.method == "tree") & (d.variant == variant)]
    return float(np.average(d.accuracy, weights=d.n))


def critic(r, m):
    return get(r, f"extras/critic/{m}/precision_at_3")


same_tree = MD5["level_aware"] == MD5["baseline"]
rows = []


def add(stage, metric, better, vals, source, note=""):
    rows.append({"stage": stage, "metric": metric, "better": better,
                 **{r: vals[r] for r in RUNS}, "source": source, "note": note})


# ---- tree structure (stage s03) ----
add("s03 tree", "Tree MD5", "-", MD5, "outputs/tree/tree_main.npz",
    "level-aware reuses the baseline tree (same MD5)" if same_tree else "")
for key, lab, better in [("dasgupta", "Dasgupta cost (normalised)", "lower"),
                         ("dendrogram_purity_area", "Dendrogram purity vs primary area", "higher"),
                         ("kfree_area_micro", "K-free area agreement (micro)", "higher"),
                         ("kfree_keyword_micro", "K-free keyword agreement (micro)", "higher")]:
    v = {r: get(r, f"structure/hierarchy/tree/{key}") for r in RUNS}
    if same_tree:
        v["level_aware"] = v["baseline"]
    add("s03 tree", lab, better, v, f"results.json structure.hierarchy.tree.{key}",
        "level-aware = baseline tree" if same_tree else "")
v = {r: get(r, "structure/stability_mean_NMI/bootstrap90_1") for r in RUNS}
if same_tree:
    v["level_aware"] = v["baseline"]
add("s03 tree", "Stability: bootstrap 90% mean NMI", "higher", v, "results.json structure.stability_mean_NMI.bootstrap90_1")

# ---- descriptions (stage s04, before the s14 72B rewrite; describe_per_level_v1.csv) ----
S4 = {r: pd.read_csv(load(r, "describe_per_level_s04.csv")) for r in RUNS}
for col, lab, better in [("entail_min", "Entailment at writing time (node weighted)", "higher"),
                         ("rewritten", "Share of descriptions rewritten after a failed check", "lower"),
                         ("words", "Words per description (node weighted)", "-")]:
    add("s04 describe", lab, better, {r: float(np.average(S4[r][col], weights=S4[r].nodes)) for r in RUNS},
        "describe_per_level_s04.csv", "all levels, weighted by number of topics")

# ---- description evaluation (stage s05, before any 72B rewrite) ----
for col, lab, better in [("faithfulness", "Faithfulness", "higher"), ("entail_min", "Entailment (min of children)", "higher"),
                         ("outsider_fit", "Outsider fit (fits a nearby non-member)", "lower"),
                         ("specificity_gap", "Specificity gap (member minus outsider)", "higher"),
                         ("informativeness", "Informativeness", "higher"),
                         ("membership_auc", "Membership AUC", "higher")]:
    add("s05 evaluate", f"{lab} - level average (L1-13)", better, {r: eval_avg(r, col, False) for r in RUNS},
        "eval_per_level_s05.csv", "mean over levels 1-13")
    add("s05 evaluate", f"{lab} - node weighted (L1-13)", better, {r: eval_avg(r, col, True) for r in RUNS},
        "eval_per_level_s05.csv", "weighted by nodes evaluated")

# ---- extras (stage s08) ----
NAVI = {r: pd.read_csv(load(r, "navigation_llm_items.csv")) for r in RUNS}   # stage-s08 items (before s14)
add("s08 extras", "LLM navigation step accuracy", "higher", {r: float(NAVI[r].llm_right.mean()) for r in RUNS},
    "navigation_llm_items.csv (stage s08, before s14)")
add("s08 extras", "LLM navigation full-path accuracy", "higher",
    {r: float(NAVI[r].groupby("paper").llm_right.min().mean()) for r in RUNS},
    "navigation_llm_items.csv", "share of papers where every step is right")
add("s08 extras", "Critic precision@3, tree profile only", "higher",
    {r: critic(r, "tree_profile_only") for r in RUNS}, "results.json extras.critic")
add("s08 extras", "Critic precision@3, LLM with tree", "higher",
    {r: critic(r, "llm_with_tree") for r in RUNS}, "results.json extras.critic")
iv = {r: intrusion(r, "with_description") for r in RUNS}
add("s14 fixes", "Intrusion accuracy, tree + description (chance 0.20)", "higher", iv, "intrusion_summary.csv (s14 version)",
    "level-aware INVALID: the s08 first pass cuts the answer (98% empty in every run); s14 re-scores it, and s14 did not finish for level-aware")

# ---- analysis (stage s09) ----
add("s09 analysis", "Levels with significant rating signal", "higher",
    {r: f"{get(r, 'review_scores/levels_significant_p<0.05')}/{get(r, 'review_scores/levels_total')}" for r in RUNS},
    "results.json review_scores")
add("s09 analysis", "Mixed model ICC (level 7, K=319)", "higher", {r: get(r, "mixed_model/ICC") for r in RUNS},
    "results.json mixed_model.ICC")
add("s09 analysis", "Mixed model p-value", "lower", {r: get(r, "mixed_model/p") for r in RUNS}, "results.json mixed_model.p")
add("s09 analysis", "Rating eta2 at K=160 (tree)", "higher",
    {r: get(r, "review_scores/tree_rating_eta2_by_K/160/eta2") for r in RUNS}, "results.json review_scores")
add("s09 analysis", "Rating model R2 (tree independent)", "-",
    {r: get(r, "critique/rating_model_r2") for r in RUNS}, "results.json critique.rating_model_r2", "same reviews, same tags")
add("s06 taxonomy", "Taxonomy kappa q14 vs q32 (tree independent)", "-",
    {r: get(r, "taxonomy/mean_kappa_q14_q32", get("baseline", "taxonomy/mean_kappa_q14_q32")) for r in RUNS},
    "results.json taxonomy.mean_kappa_q14_q32", "taxonomy does not depend on the tree")
add("s09 analysis", "Compass: share of papers with a suggestion", "-",
    {r: get(r, "compass/share") for r in RUNS}, "results.json compass.share")

H = pd.DataFrame(rows)
H.to_csv(os.path.join(CMP, "headline_comparison.csv"), index=False)

# ---- per level table ----
pl = []
for r in RUNS:
    d = E[r][["level", "nodes_evaluated", "faithfulness", "faithfulness_ci_lo", "faithfulness_ci_hi", "entail_min",
              "outsider_fit", "specificity_gap", "informativeness"]].copy()
    d.insert(0, "run", r)
    pl.append(d)
PL = pd.concat(pl)
PL.to_csv(os.path.join(CMP, "per_level_comparison.csv"), index=False)

# ---- description length and change per level ----
D = {r: pd.read_csv(DESC[r], usecols=["id", "level", "core", "words"]) for r in RUNS}
W = pd.concat([S4[r].set_index("level").words.rename(r) for r in RUNS], axis=1)   # stage s04 texts (fair)
m = D["baseline"].merge(D["level_aware"], on="id", suffixes=("_b", "_l"))
W["level_aware_changed_share_final_text"] = m.assign(ch=m.core_b != m.core_l).groupby("level_b").ch.mean()
W.index.name = "level"
W.round(4).to_csv(os.path.join(CMP, "description_length_by_level.csv"))


# ---------------------------------------------------------------- figures
def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".png"), dpi=900, bbox_inches="tight")
    fig.savefig(os.path.join(FIG, name + ".pdf"), bbox_inches="tight")
    plt.close(fig)


def padded(ax, lo, hi, frac=0.08):
    span = hi - lo if hi > lo else 1.0
    ax.set_ylim(lo - frac * span, hi + frac * span)


# fig A: grouped bars of key quality metrics
pick = [("Faithfulness - node weighted (L1-13)", "Faithfulness"),
        ("Entailment (min of children) - node weighted (L1-13)", "Entailment"),
        ("Outsider fit (fits a nearby non-member) - node weighted (L1-13)", "Outsider fit\n(lower = better)"),
        ("LLM navigation step accuracy", "Navigation\naccuracy"),
        ("Critic precision@3, LLM with tree", "Critic\nprecision@3")]
fig, ax = plt.subplots(figsize=(10.5, 5.2))
x = np.arange(len(pick)); bw = 0.26
for i, r in enumerate(RUNS):
    vals = [float(H.loc[H.metric == k, r].iloc[0]) for k, _ in pick]
    bars = ax.bar(x + (i - 1) * bw, vals, bw, color=COL[r], edgecolor="black", linewidth=1.4, hatch=HATCH[r],
                  label=NAME[r], zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.5,
                rotation=90, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([l for _, l in pick], fontweight="bold")
ax.set_ylim(0, 1.08); ax.set_ylabel("Score"); ax.grid(axis="y", alpha=0.35, zorder=0)
ax.set_title("Key quality numbers for the three runs (stage s05, before any 72B rewrite)", pad=12)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3)
save(fig, "cmp01_key_metrics")


# fig B/C/D: per-level lines
def per_level(col, title, ylabel, name, ci=False, note=None):
    fig, ax = plt.subplots(figsize=(10, 5))
    lo, hi = np.inf, -np.inf
    for r in RUNS:
        d = E[r][E[r].level <= MAXL]
        ax.plot(d.level, d[col], marker=MARK[r], ms=7, lw=2.2, color=COL[r], mec="black", mew=1.1, label=NAME[r], zorder=3)
        lo, hi = min(lo, d[col].min()), max(hi, d[col].max())
        if ci and f"{col}_ci_lo" in d:
            ax.fill_between(d.level, d[f"{col}_ci_lo"], d[f"{col}_ci_hi"], color=COL[r], alpha=0.18, lw=0)
            lo, hi = min(lo, d[f"{col}_ci_lo"].min()), max(hi, d[f"{col}_ci_hi"].max())
    padded(ax, lo, hi)
    ax.set_xlim(0.5, MAXL + 0.5); ax.set_xticks(range(1, MAXL + 1))
    ax.set_xlabel("Tree level (1 = pairs of papers, 13 = 5 broad areas)", labelpad=8); ax.set_ylabel(ylabel, labelpad=8)
    ax.set_title(title, pad=12); ax.grid(alpha=0.35, zorder=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)
    if note:
        ax.text(0.01, 0.02, note, transform=ax.transAxes, fontsize=8, style="italic")
    save(fig, name)


per_level("faithfulness", "Faithfulness by tree level", "Faithfulness (higher = better)", "cmp02_faithfulness_by_level",
          ci=True, note="Shaded band = 95% bootstrap CI. Levels 14-16 hold 1-3 topics and are left out.")
per_level("entail_min", "Entailment (both children must support the parent) by level", "Entailment (higher = better)",
          "cmp03_entailment_by_level")
per_level("outsider_fit", "Outsider fit by level: how often the description also fits a nearby non-member",
          "Outsider fit (lower = more specific)", "cmp04_outsider_fit_by_level")

# fig E: description length
fig, ax = plt.subplots(figsize=(10, 5))
for r in RUNS:
    w = W[r].loc[W.index <= MAXL]
    ax.plot(w.index, w.values, marker=MARK[r], ms=7, lw=2.2, color=COL[r], mec="black", mew=1.1, label=NAME[r], zorder=3)
padded(ax, W.loc[W.index <= MAXL, RUNS].values.min(), W.loc[W.index <= MAXL, RUNS].values.max())
ax.set_xlim(0.5, MAXL + 0.5); ax.set_xticks(range(1, MAXL + 1))
ax.set_xlabel("Tree level", labelpad=8); ax.set_ylabel("Mean words per description", labelpad=8)
ax.set_title("Description length by level (level-aware writes shorter, more general text near the top)", pad=12)
ax.grid(alpha=0.35, zorder=0); ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)
save(fig, "cmp05_description_length")

# fig F: navigation by depth
fig, ax = plt.subplots(figsize=(10, 5))
lo, hi = np.inf, -np.inf
for r in RUNS:
    g = NAVI[r].groupby("depth").llm_right.mean()
    g = g[NAVI[r].groupby("depth").size() >= 100]
    k = g.index.tolist(); v = g.values.tolist()
    ax.plot(k, v, marker=MARK[r], ms=7, lw=2.2, color=COL[r], mec="black", mew=1.1, label=NAME[r], zorder=3)
    lo, hi = min(lo, min(v)), max(hi, max(v))
padded(ax, lo, hi)
ax.set_xlabel("Depth from the root (0 = first choice at the top)", labelpad=8)
ax.set_ylabel("LLM picks the right child (share)", labelpad=8)
ax.set_title("Top-down navigation: can an LLM find a paper's branch from the descriptions?", pad=12)
ax.grid(alpha=0.35, zorder=0); ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)
save(fig, "cmp06_navigation_by_depth")

# fig G: tree structure baseline vs w_sem 0.5
keys = [("dasgupta", "Dasgupta cost\n(lower = better)"), ("dendrogram_purity_area", "Dendrogram purity\n(area)"),
        ("kfree_area_micro", "K-free area\nagreement"), ("kfree_keyword_micro", "K-free keyword\nagreement")]
fig, ax = plt.subplots(figsize=(9.5, 5))
x = np.arange(len(keys)); bw = 0.36
for i, r in enumerate(["baseline", "w_sem_0.5"]):
    vals = [get(r, f"structure/hierarchy/tree/{k}") for k, _ in keys]
    bars = ax.bar(x + (i - 0.5) * bw, vals, bw, color=COL[r], edgecolor="black", linewidth=1.4, hatch=HATCH[r],
                  label=NAME[r], zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.004, f"{v:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([l for _, l in keys], fontweight="bold")
ax.set_ylim(0, 0.29); ax.set_ylabel("Score"); ax.grid(axis="y", alpha=0.35, zorder=0)
ax.set_title("Tree structure: baseline vs w_sem 0.5 (the level-aware run uses the baseline tree)", pad=12)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
save(fig, "cmp07_tree_structure")

print(H[["metric"] + RUNS].to_string())
print("figures:", sorted(os.listdir(FIG)))

# ---------------------------------------------------------------- significance tests
# (1) baseline vs level-aware share the same tree, so each topic node can be compared with itself (paired bootstrap).
rng = np.random.default_rng(42)
A = pd.read_csv(load("baseline", "eval_nodes_s05.csv"))
B = pd.read_csv(load("level_aware", "eval_nodes_s05.csv"))
P = A.merge(B, on=["id", "level"], suffixes=("_b", "_l"))
P = P[P.level <= MAXL]
tests = []
for col in ["faithfulness", "entail_min", "outsider_fit", "specificity_gap", "informativeness"]:
    for lev_lo, lev_hi, tag in [(1, 2, "levels 1-2 (prompt unchanged)"), (3, MAXL, "levels 3-13 (prompt changed)")]:
        d = P[(P.level >= lev_lo) & (P.level <= lev_hi)][[f"{col}_b", f"{col}_l"]].dropna()
        diff = (d[f"{col}_l"] - d[f"{col}_b"]).values
        boots = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(2000)])
        tests.append({"test": "paired bootstrap over topic nodes (level-aware minus baseline)", "metric": col, "levels": tag,
                      "n_nodes": len(diff), "mean_baseline": d[f"{col}_b"].mean(), "mean_run": d[f"{col}_l"].mean(),
                      "difference": diff.mean(), "ci95_lo": np.quantile(boots, 0.025), "ci95_hi": np.quantile(boots, 0.975)})


# (2) navigation accuracy: two-proportion z test against the baseline
def nav(r):
    return NAVI[r].llm_right.mean(), len(NAVI[r])


from math import erf, sqrt
pb, nb = nav("baseline")
for r in ["w_sem_0.5", "level_aware"]:
    pr, nr = nav(r)
    pp = (pb * nb + pr * nr) / (nb + nr)
    z = (pr - pb) / sqrt(pp * (1 - pp) * (1 / nb + 1 / nr))
    pval = 2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2))))
    tests.append({"test": "two-proportion z test (run minus baseline)", "metric": "LLM navigation step accuracy",
                  "levels": r, "n_nodes": nr, "mean_baseline": pb, "mean_run": pr, "difference": pr - pb,
                  "z": z, "p_value": pval})
T = pd.DataFrame(tests)
T.to_csv(os.path.join(CMP, "significance_tests.csv"), index=False)
print(T.round(4).to_string())
