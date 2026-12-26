"""ROOTS Hype Trend - step 4. 900-dpi figures for the ICLR Hype Trend: hype penalty scatter and the fastest rising / declining sub-fields."""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.environ.get("HYPE_OUT", os.path.join(REPO, "cache", "hype", "out"))
REL = os.path.join(REPO, "results", "hype")
FIG = os.path.join(REL, "figures"); os.makedirs(FIG, exist_ok=True)
COL = {"red": "#d62728", "green": "#2ca02c", "blue": "#1f77b4", "orange": "#ff7f0e", "purple": "#9467bd", "brown": "#8c564b"}
TC = {"rising": COL["green"], "new": COL["orange"], "stable": COL["blue"], "declining": COL["red"]}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.linewidth": 1.6, "axes.edgecolor": "black",
                     "xtick.major.width": 1.3, "ytick.major.width": 1.3, "axes.labelweight": "bold", "axes.titleweight": "bold"})
TR = pd.read_csv(f"{OUT}/topic_trends_all_levels.csv")
PEN = pd.read_csv(f"{OUT}/hype_penalty_subfield.csv")
L = 8


def pad(ax, x, y, f=0.07):
    xr, yr = np.ptp(x) or 1, np.ptp(y) or 1
    ax.set_xlim(np.min(x) - f * xr, np.max(x) + f * xr); ax.set_ylim(np.min(y) - f * yr, np.max(y) + f * yr)


def save(fig, name):
    fig.savefig(f"{FIG}/{name}.png", dpi=900, bbox_inches="tight"); fig.savefig(f"{FIG}/{name}.pdf", bbox_inches="tight"); plt.close(fig)


# 1. growth vs rating scatter: last-year growth and 5-year growth score (log2 axis, labelled in %)
t = TR[(TR.level == L) & (TR.tree_size >= 4)].dropna(subset=["rating_z_2027"])
p = PEN[PEN.level == L].iloc[0]
fig, axs = plt.subplots(1, 2, figsize=(12.4, 5.2))
for ax, col, xlab, rho, lo, hi, nlo, nhi in (
        (axs[0], "log2_growth_26_27", "Growth in share from ICLR 2026 to 2027", p.rho_growth26_27_vs_rating, p.ci_g_lo, p.ci_g_hi, p.noise_g_yearshuffle_lo, p.noise_g_yearshuffle_hi),
        (axs[1], "slope", "Growth score: growth in share per year, 2023 to 2027", p.rho_slope_vs_rating, p.ci_lo, p.ci_hi, p.noise_yearshuffle_lo, p.noise_yearshuffle_hi)):
    x = t[col].values; y = t.rating_z_2027.values
    for lab in ["stable", "rising", "new", "declining"]:
        m = (t.trend == lab).values
        if m.any():
            ax.scatter(x[m], y[m], s=44, c=TC[lab], edgecolors="black", linewidths=0.9, label=f"{lab.capitalize()} ({int(m.sum())})", zorder=3)
    b, a0 = np.polyfit(x, y, 1); xx = np.linspace(x.min(), x.max(), 50)
    ax.plot(xx, a0 + b * xx, color=COL["purple"], lw=2.4, zorder=2, label="Straight-line fit")
    ax.axhline(0, color="black", lw=1.1, ls="--", zorder=1); ax.axvline(0, color="black", lw=1.1, ls="--", zorder=1)
    pad(ax, x, y)
    ticks = ax.get_xticks(); ax.set_xticks(ticks); ax.set_xticklabels([f"{(2 ** v - 1) * 100:+.0f}%" for v in ticks]); pad(ax, x, y)
    ax.set_xlabel(xlab + " (log scale)", labelpad=8); ax.set_ylabel("Mean ICLR 2027 rating of the sub-field (z)", labelpad=8)
    ax.set_title(f"Spearman rho = {rho:.2f} (95% CI {lo:.2f} to {hi:.2f})\nnoise baseline, years shuffled: {nlo:.2f} to {nhi:.2f}", fontsize=10, pad=8)
axs[0].legend(frameon=True, edgecolor="black", fontsize=8.5, loc="lower left")
fig.suptitle(f"ICLR topic growth vs rating over {int(p.topics)} sub-fields of the ROOTS tree (level {L})", fontweight="bold", y=1.02)
fig.tight_layout()
save(fig, "fig_growth_vs_rating_scatter")

# 2. fastest rising and declining sub-fields (sparkline-style share lines)
big = TR[(TR.level == L) & (TR.n_2027 >= 10)]
up = big.sort_values("slope", ascending=False).head(6); dn = big.sort_values("slope").head(6)
Y = [2023, 2024, 2025, 2026, 2027]
fig, axs = plt.subplots(1, 2, figsize=(11, 5.2), sharey=False)
for ax, part, title, col in ((axs[0], up, "Growing the fastest", COL["green"]), (axs[1], dn, "Declining the fastest", COL["red"])):
    pal = [COL[c] for c in ("red", "green", "blue", "orange", "purple", "brown")]
    for k, (_, r) in enumerate(part.iterrows()):
        sh = [r[f"share_{yy}"] * 100 for yy in Y]
        ax.plot(Y, sh, marker="o", lw=2.2, ms=6, color=pal[k], markeredgecolor="black", markeredgewidth=0.8,
                label=f"{r.label[:58]} ({(2 ** r.slope - 1) * 100:+.0f}%/yr)")
    vals = np.concatenate([[rr[f"share_{yy}"] * 100 for yy in Y] for _, rr in part.iterrows()])
    ax.set_xlim(2022.6, 2027.4); r_ = np.ptp(vals); ax.set_ylim(max(0, vals.min() - 0.08 * r_), vals.max() + 0.08 * r_)
    ax.set_xticks(Y); ax.set_title(title, color=col); ax.set_xlabel("ICLR year", labelpad=6); ax.set_ylabel("Share of papers (%)", labelpad=6)
    ax.legend(fontsize=7.2, frameon=True, edgecolor="black", loc="upper left", bbox_to_anchor=(0, -0.16), ncol=1)
fig.tight_layout()
save(fig, "fig_hype_top_topics")
print("figures saved in", FIG)

# 3. stacked area: share of each year's papers in the 5 and 10 top groups (levels 13 and 12)
import json as _json
V = _json.load(open(f"{REL}/hype_view.json"))
pal = [COL[c] for c in ("red", "orange", "blue", "green", "purple", "brown")]
fig, axs = plt.subplots(1, 2, figsize=(14.5, 6.4))
for ax, l, title in ((axs[0], "13", "Level 13: 5 top groups"), (axs[1], "12", "Level 12: 10 top groups")):
    S2 = V["stack"][l]; yrs = V["years"]; sh = np.array(S2["sh"]); sh = sh / sh.sum(0, keepdims=True) * 100
    o = np.argsort(-sh[:, -1]); base = np.zeros(len(yrs))
    for r, q in enumerate(o):
        top = base + sh[q]
        ax.fill_between(yrs, base, top, facecolor=pal[r % 6], edgecolor="black", linewidth=1.0,
                        hatch=None if r < 6 else "///", label=f"{S2['label'][q][:46]} ({S2['trend'][q]})")
        for j, yy in enumerate(yrs):
            if sh[q, j] >= 6:
                xx = yy + (0.18 if j == 0 else -0.18 if j == len(yrs) - 1 else 0)
                ax.text(xx, (base[j] + top[j]) / 2, f"{sh[q, j]:.0f}%", ha="center", va="center", fontsize=8.5, fontweight="bold", color="white",
                        path_effects=[__import__("matplotlib.patheffects", fromlist=["withStroke"]).withStroke(linewidth=2.2, foreground="black")])
        base = top
    ax.set_xlim(yrs[0], yrs[-1]); ax.set_ylim(0, 100); ax.set_xticks(yrs); ax.set_yticks(range(0, 101, 25))
    ax.set_xlabel("ICLR year", labelpad=6); ax.set_ylabel("% of that year's papers", labelpad=6); ax.set_title(title)
    ax.legend(fontsize=7.6, frameon=True, edgecolor="black", loc="upper left", bbox_to_anchor=(0, -0.13), ncol=2 if l == "12" else 1)
fig.suptitle("Where ICLR papers went, 2023 to 2027 (accepted or rejected papers placed on the ICLR 2027 ROOTS tree)", fontweight="bold", y=1.0)
fig.tight_layout()
save(fig, "fig_hype_stacked_area")
print("stacked area saved")
