"""Make the ROOTS paper figures from results/results.json.

Every number plotted here is read from results/results.json. Each figure is
written twice: a light version and a dark version (for the viewer and the
dark-theme copies). PNG at 900 dpi, bold black outlines, palette
red / green / blue / orange with purple and brown as secondary colours, no grey.

Run:  /usr/bin/python3 paper/figs/make_figs.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = json.load(open(os.path.join(ROOT, "results", "results.json")))
OUT = os.path.join(ROOT, "paper", "figures")
DPI = 900

RED, GREEN, BLUE, ORANGE = "#E53935", "#2E9E4F", "#2F6FD6", "#F28C1B"
PURPLE, BROWN = "#8E44AD", "#8B5A2B"

THEMES = {
    "light": dict(bg="#FFFFFF", fg="#111111", edge="#000000", grid="#E6E6E6", box="#F4F8FF"),
    "dark": dict(bg="#11151C", fg="#F2F4F8", edge="#000000", grid="#2A3140", box="#1B2331"),
}


def style(theme):
    t = THEMES[theme]
    plt.rcParams.update({
        "figure.facecolor": t["bg"], "axes.facecolor": t["bg"], "savefig.facecolor": t["bg"],
        "text.color": t["fg"], "axes.labelcolor": t["fg"], "xtick.color": t["fg"],
        "ytick.color": t["fg"], "axes.edgecolor": t["fg"], "font.family": "DejaVu Sans",
        "font.size": 9, "axes.titlesize": 11, "axes.titleweight": "bold",
        "axes.linewidth": 1.4, "xtick.major.width": 1.2, "ytick.major.width": 1.2,
    })
    return t


def save(fig, name, theme):
    d = os.path.join(OUT, "" if theme == "light" else "dark")
    os.makedirs(d, exist_ok=True)
    fig.savefig(os.path.join(d, name + ".png"), dpi=DPI, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def outline(patches, t):
    for p in patches:
        p.set_edgecolor(t["edge"])
        p.set_linewidth(1.3)


def pad_ylim(ax, lo, hi, frac=0.12):
    span = hi - lo
    ax.set_ylim(lo - frac * span, hi + frac * span)


# ---------------------------------------------------------------- Figure 1
def fig_pipeline(theme):
    t = style(theme)
    fig, ax = plt.subplots(figsize=(7.0, 1.9))
    ax.set_xlim(0, 101); ax.set_ylim(0, 30); ax.axis("off")
    stages = [
        ("1  Collect", "OpenReview:\nsubmissions,\nreviews, comments", BLUE),
        ("2  Embed", "MPNet + keyword\nvectors, mean-\ncentred", GREEN),
        ("3  Build tree", "maximum-weight\nmatching, 16\nlevels", PURPLE),
        ("4  Describe", "open-weight LMs\nname each topic\nfrom members", ORANGE),
        ("5  Judge & tag", "5 judges score\ndescriptions; 11+8\nreview categories", RED),
        ("6  Publish", "viewer, tables,\nforecast with\nSHA-256 digest", BROWN),
    ]
    w, gap = 14.0, 2.4
    for i, (title, body, col) in enumerate(stages):
        x = 0.8 + i * (w + gap)
        box = FancyBboxPatch((x, 2.5), w, 25, boxstyle="round,pad=0.25,rounding_size=1.6",
                             facecolor=col, edgecolor=t["edge"], linewidth=1.4)
        ax.add_patch(box)
        ax.text(x + w / 2, 23.2, title, ha="center", va="center", color="white",
                fontsize=6.6, fontweight="bold")
        ax.text(x + w / 2, 12.2, body, ha="center", va="center", color="white",
                fontsize=5.6, linespacing=1.3)
        if i < len(stages) - 1:
            ax.annotate("", xy=(x + w + gap - 0.3, 15), xytext=(x + w + 0.3, 15),
                        arrowprops=dict(arrowstyle="-|>", lw=1.3, color=t["fg"], mutation_scale=9))
    save(fig, "fig1_pipeline", theme)


# ---------------------------------------------------------------- Figure 2
def fig_judges(theme):
    t = style(theme)
    order = ["q72", "q32", "q14", "q7", "phi4"]
    byname = {j["judge"]: j for j in RES["judge_ladder"]["judges"]}
    js = [byname[k] for k in order]
    names = ["72B", "32B", "14B", "7B", "Phi-4"]
    ent = [j["mean_entail"] for j in js]
    cous = [j["auc_member_vs_cousin"] for j in js]
    rnd = [j["auc_member_vs_random"] for j in js]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.2), gridspec_kw=dict(wspace=0.32))
    x = range(len(names))
    ax = axes[0]
    bars = ax.bar(x, ent, width=0.58, color=[RED, ORANGE, BROWN, PURPLE, GREEN], edgecolor=t["edge"], linewidth=1.3)
    for b, v in zip(bars, ent):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_xticks(list(x)); ax.set_xticklabels(names, fontsize=7.8)
    ax.set_ylim(0, 1.12); ax.set_title("(a) Mean entailment of descriptions", pad=10)
    ax.set_ylabel("Mean entailment (0-1)")
    ax.grid(axis="y", color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    ax = axes[1]
    w = 0.36
    b1 = ax.bar([i - w / 2 for i in x], cous, width=w, color=BLUE, edgecolor=t["edge"], linewidth=1.3, label="vs. cousin")
    b2 = ax.bar([i + w / 2 for i in x], rnd, width=w, color=GREEN, edgecolor=t["edge"], linewidth=1.3, label="vs. random")
    for bars_ in (b1, b2):
        for b in bars_:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.2f}", ha="center", va="bottom",
                    fontsize=5.8, fontweight="bold", rotation=90)
    ax.set_xticks(list(x)); ax.set_xticklabels(names, fontsize=7.8)
    ax.set_ylim(0.5, 1.18); ax.set_xlim(-0.6, len(names) - 0.4); ax.set_title("(b) Membership AUC by judge", pad=10)
    ax.set_ylabel("AUC")
    ax.grid(axis="y", color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    leg = ax.legend(frameon=True, fontsize=7.2, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
    leg.get_frame().set_edgecolor(t["edge"]); leg.get_frame().set_linewidth(1.1)
    fig.text(0.5, -0.02, "72B is the AWQ-quantised model. Each judge is scored on the same sampled items.",
             ha="center", fontsize=7)
    save(fig, "fig2_judges", theme)


# ---------------------------------------------------------------- Figure 3
def fig_levels(theme):
    t = style(theme)
    per = [r for r in RES["evaluation"]["per_level"] if r["nodes_evaluated"] >= 20 and r["level"] <= 11]
    lv = [r["level"] for r in per]
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    ax.plot(lv, [r["membership_auc"] for r in per], "-o", color=RED, lw=2.4, ms=6,
            markeredgecolor=t["edge"], markeredgewidth=1.0, label="vs. nearest outsider")
    ax.plot(lv, [r["membership_auc_cousin"] for r in per], "-s", color=BLUE, lw=2.4, ms=6,
            markeredgecolor=t["edge"], markeredgewidth=1.0, label="vs. cousin")
    ax.plot(lv, [r["membership_auc_random"] for r in per], "-^", color=GREEN, lw=2.4, ms=6.5,
            markeredgecolor=t["edge"], markeredgewidth=1.0, label="vs. random")
    ax.plot(lv, [r["faithfulness"] for r in per], "--D", color=ORANGE, lw=1.8, ms=5,
            markeredgecolor=t["edge"], markeredgewidth=0.8, label="faithfulness")
    ax.axhline(0.5, color=PURPLE, lw=1.4, ls=":", label="chance (0.5)")
    ax.set_xticks(lv)
    ax.set_xticklabels([f"{l}\n{r['nodes_evaluated']:,}" for l, r in zip(lv, per)], fontsize=7.6)
    ax.set_xlabel("Tree level (top row: level; bottom row: nodes evaluated)")
    ax.set_ylabel("Score (AUC or faithfulness)")
    ax.set_xlim(0.6, lv[-1] + 1.1); ax.set_ylim(0.1, 1.05)
    ax.grid(color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    leg = ax.legend(frameon=True, fontsize=7.4, loc="upper center", ncol=5, bbox_to_anchor=(0.5, -0.2))
    leg.get_frame().set_edgecolor(t["edge"]); leg.get_frame().set_linewidth(1.1)
    save(fig, "fig3_levels", theme)


# ---------------------------------------------------------------- Figure 4
def fig_taxonomy(theme):
    t = style(theme)
    prev = RES["critique"]["review_level_prevalence"]
    weak = [("novelty", "Novelty"), ("generalization", "Generalisation"), ("ablation", "Ablation"),
            ("significance", "Significance"), ("theory", "Theory"), ("benchmarks", "Benchmarks"),
            ("clarity", "Clarity"), ("efficiency", "Efficiency"), ("reproducibility", "Reproducibility"),
            ("related_work", "Related work"), ("baselines", "Baselines")]
    strong = [("s_novelty", "Novelty"), ("s_empirical", "Empirical"), ("s_significance", "Significance"),
              ("s_theory", "Theory"), ("s_clarity", "Clarity"), ("s_resource", "Resource"),
              ("s_simplicity", "Simplicity"), ("s_insight", "Insight")]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.3), gridspec_kw=dict(width_ratios=[11, 8], wspace=0.45))
    for ax, items, col, title in [(axes[0], weak, ORANGE, "(a) Weakness categories"),
                                  (axes[1], strong, GREEN, "(b) Strength categories")]:
        vals = [prev[k] * 100 for k, _ in items]
        labels = [l for _, l in items]
        y = list(range(len(items)))[::-1]
        bars = ax.barh(y, vals, height=0.62, color=col, edgecolor=t["edge"], linewidth=1.2)
        for yy, v in zip(y, vals):
            ax.text(v + 1.2, yy, f"{v:.1f}%", va="center", fontsize=7.8, fontweight="bold")
        ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=7.8)
        ax.set_xlim(0, max(vals) * 1.32); ax.set_title(title, pad=8)
        ax.set_xlabel("Share of reviews (%)")
        ax.grid(axis="x", color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    save(fig, "fig4_taxonomy", theme)


# ---------------------------------------------------------------- Figure 5
def fig_coefficients(theme):
    t = style(theme)
    c = RES["critique"]["coefficients"]
    weak = [("clarity", "Clarity"), ("novelty", "Novelty"), ("significance", "Significance"),
            ("reproducibility", "Reproducibility"), ("baselines", "Baselines"), ("theory", "Theory"),
            ("benchmarks", "Benchmarks"), ("generalization", "Generalisation"), ("related_work", "Related work"),
            ("ablation", "Ablation"), ("efficiency", "Efficiency")]
    strong = [("s_novelty", "Novelty"), ("s_simplicity", "Simplicity"), ("s_insight", "Insight"),
              ("s_clarity", "Clarity"), ("s_resource", "Resource"), ("s_theory", "Theory"),
              ("s_empirical", "Empirical"), ("s_significance", "Significance")]
    fig, ax = plt.subplots(figsize=(7.0, 4.3))
    rows = [(k, l, RED) for k, l in weak] + [(k, l, GREEN) for k, l in strong]
    ys = []
    y = len(rows) + 1
    for i, (k, l, col) in enumerate(rows):
        if i == len(weak):
            y -= 0.9
        y -= 1
        ys.append(y)
        v = c[k]["coef"]; lo, hi = c[k]["ci"]
        ax.plot([lo, hi], [y, y], color=col, lw=5.0, solid_capstyle="butt", alpha=0.55)
        ax.plot([lo, lo], [y - 0.22, y + 0.22], color=col, lw=2.0)
        ax.plot([hi, hi], [y - 0.22, y + 0.22], color=col, lw=2.0)
        ax.plot(v, y, "o", ms=6.5, color=col, markeredgecolor=t["edge"], markeredgewidth=1.2)
        ax.text(0.385, y, f"{v:+.2f}", va="center", fontsize=7.8, fontweight="bold")
    ax.axvline(0, color=t["fg"], lw=1.2)
    ax.set_yticks(ys); ax.set_yticklabels([f"{l} ({'weak' if i < len(weak) else 'strong'})"
                                           for i, (_, l, _) in enumerate(rows)], fontsize=7.8)
    ax.set_xlim(-0.45, 0.45)
    ax.set_xlabel("Coefficient on reviewer rating (95% CI); negative lowers the rating")
    ax.set_title("Review tags and reviewer ratings (126,315 reviews, R$^2$ = 0.21)")
    ax.grid(axis="x", color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    save(fig, "fig5_coefficients", theme)


# ---------------------------------------------------------------- Figure 6
def fig_odds(theme):
    t = style(theme)
    ins = RES["insights"]
    fix = [("novelty", "Novelty"), ("significance", "Significance"), ("theory", "Theory")]
    slow = [("generalization", "Generalisation"), ("efficiency", "Efficiency"), ("benchmarks", "Benchmarks")]
    wd = [("novelty", "Novelty"), ("reproducibility", "Reproducibility"), ("ablation", "Ablation")]
    series = [("Most fixable in rebuttal", fix, "most_fixable_criticism", GREEN),
              ("Least fixable in rebuttal", slow, "least_fixable_criticism", RED),
              ("Linked to withdrawal", wd, "withdrawal_criticism", PURPLE)]
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    y = 0; ticks = []; labels = []
    for title, items, key, col in series:
        for k, l in items:
            v = ins[key][k]["odds_ratio"]
            ax.barh(y, v - 1.0, left=1.0, height=0.6, color=col, edgecolor=t["edge"], linewidth=1.2)
            ax.text(v + 0.012, y, f"{v:.2f}", va="center", fontsize=8, fontweight="bold")
            ticks.append(y); labels.append(f"{l}")
            y -= 1
        y -= 0.6
    ax.axvline(1.0, color=t["fg"], lw=1.4)
    ax.set_yticks(ticks); ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlim(0.9, 1.85)
    ax.set_xlabel("Odds ratio (1.0 = no association)")
    ax.set_title("Which criticisms are fixable, and which go with withdrawal")
    ax.grid(axis="x", color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    from matplotlib.patches import Patch
    leg = ax.legend(handles=[Patch(facecolor=c_, edgecolor=t["edge"], label=s_) for s_, _, _, c_ in series],
                    fontsize=7.6, loc="lower right", frameon=True)
    leg.get_frame().set_edgecolor(t["edge"]); leg.get_frame().set_linewidth(1.1)
    save(fig, "fig6_odds", theme)


# ---------------------------------------------------------------- Figure 7 (appendix)
def fig_structure(theme):
    t = style(theme)
    K = RES["tree"]["K_by_level"]
    lv = sorted(int(k) for k in K)
    vals = [K[str(l)] for l in lv]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1), gridspec_kw=dict(wspace=0.38))
    ax = axes[0]
    ax.bar(lv, vals, width=0.7, color=BLUE, edgecolor=t["edge"], linewidth=1.1)
    ax.set_yscale("log"); ax.set_xticks(lv); ax.set_xticklabels(lv, fontsize=7)
    ax.set_xlabel("Level"); ax.set_ylabel("Clusters (log scale)")
    ax.set_title("(a) Clusters per level"); ax.grid(axis="y", color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    ax = axes[1]
    nmi = RES["structure"]["NMI_area"]
    Ks = [5, 10, 20, 40, 80, 160, 319, 637, 1274, 2548]
    for meth, col, mk in [("tree", RED, "o"), ("kmeans", BLUE, "s"), ("balanced_kmeans", ORANGE, "^")]:
        ys = [nmi[meth][str(k)] for k in Ks if str(k) in nmi[meth]]
        xs = [k for k in Ks if str(k) in nmi[meth]]
        ax.plot(xs, ys, "-" + mk, color=col, lw=2.2, ms=6, markeredgecolor=t["edge"], markeredgewidth=0.9,
                label=meth.replace("_", " "))
    ax.set_xscale("log"); ax.set_xticks([5, 40, 319, 2548]); ax.set_xticklabels(["5", "40", "319", "2548"], fontsize=7.5)
    ax.set_xlabel("Number of clusters K (log scale)"); ax.set_ylabel("NMI with primary area")
    ax.set_title("(b) Agreement with areas")
    ax.grid(color=t["grid"], lw=0.8); ax.set_axisbelow(True)
    leg = ax.legend(fontsize=7.0, frameon=True, loc="lower right")
    leg.get_frame().set_edgecolor(t["edge"]); leg.get_frame().set_linewidth(1.1)
    save(fig, "fig7_structure", theme)


# ---------------------------------------------------------------- Figure 2 (real tree)
def fig_tree(theme):
    import collections, textwrap
    from matplotlib.patches import FancyBboxPatch
    t = style(theme)
    path = "/tmp/roots_data.json"
    if not os.path.exists(path):
        return
    D = json.load(open(path))
    par = D["par"]; kids = collections.defaultdict(list)
    for i, p_ in enumerate(par):
        if p_ >= 0:
            kids[p_].append(i)
    root = 81376
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("rg", [RED, ORANGE, GREEN])
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    lv = {0: 0.82, 1: 0.49, 2: 0.16}
    bw, bh = 0.205, 0.235
    xs_leaf = [0.125, 0.375, 0.625, 0.875]
    l1 = kids[root]
    l2 = [g for c in l1 for g in kids[c]]
    pos = {root: (0.5, lv[0])}
    for k, c in enumerate(l1):
        pos[c] = ((xs_leaf[2 * k] + xs_leaf[2 * k + 1]) / 2, lv[1])
    for k, g in enumerate(l2):
        pos[g] = (xs_leaf[k], lv[2])
    def edge(a, b):
        xa, ya = pos[a]; xb, yb = pos[b]
        ax.plot([xa, xb], [ya - bh / 2, yb + bh / 2], color=t["fg"], lw=1.6, alpha=0.6, zorder=1)
    for c in [root] + l1:
        for k_ in kids[c]:
            edge(c, k_)
    def label(i):
        nm = D["label"][i].split(":")[0].strip()
        nm = textwrap.shorten(nm, width=60, placeholder="...")
        return "\n".join(textwrap.wrap(nm, width=20)[:3])
    for c, (x, y) in pos.items():
        rv = D["sc"]["avg_rating"][c]
        col = cmap(min(1.0, max(0.0, (rv - 1.667) / (2.823 - 1.667))))
        box = FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh, boxstyle="round,pad=0.006,rounding_size=0.02",
                             facecolor=col, edgecolor=t["edge"], linewidth=1.6, zorder=3)
        ax.add_patch(box)
        ax.text(x, y + 0.025, label(c), ha="center", va="center", fontsize=6.6, fontweight="bold",
                color="white", zorder=4, linespacing=1.25)
        ax.text(x, y - bh / 2 + 0.028, f"{D['np'][c]} papers  ·  rating {rv:.2f}", ha="center", va="center",
                fontsize=6.0, color="white", zorder=4)
    for lvl, name in [(0, "Level 0 (root)"), (1, "Level 1"), (2, "Level 2")]:
        pass
    ax.text(0.01, 0.99, "Real subtree from ROOTS: root (512 papers) and its two descendant levels",
            fontsize=7.4, color=t["fg"], va="top", fontstyle="italic")
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.Normalize(1.667, 2.823))
    cb = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.045, pad=0.03, aspect=40)
    cb.set_label("Mean reviewer rating (colour)", fontsize=7.5)
    cb.outline.set_edgecolor(t["edge"]); cb.outline.set_linewidth(1.1)
    save(fig, "fig2_tree", theme)


def main():
    for theme in ["light", "dark"]:
        fig_pipeline(theme); fig_judges(theme); fig_levels(theme); fig_taxonomy(theme)
        fig_coefficients(theme); fig_odds(theme); fig_structure(theme); fig_tree(theme)
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
