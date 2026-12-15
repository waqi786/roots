"""Critique heatmap: for each of the 20 research areas at tree level 11, how much more (red) or less (blue) often
reviewers raise each weakness and strength category than in the rest of the conference.

Colour = log2(lift), where lift = rate inside the area / rate in the rest. A black dot marks cells that stay
significant after FDR correction (q < 0.05). Data: results/tables/taxonomy/node_critique_profiles.csv (stage s09),
area names: results/tree/topic_descriptions.csv, tree: results/tree/tree_main.npz.
Run from the repository root:  python extra_visuals/make_critique_heatmap.py
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.setdefault("PROJ", ROOT)
from treelib import Hier, level_partitions  # noqa: E402

LEVEL = 11
OUT = os.path.join(ROOT, "extra_visuals", "figures")
os.makedirs(OUT, exist_ok=True)

z = np.load(os.path.join(ROOT, "results", "tree", "tree_main.npz"))
H = Hier(int(z["N"]), z["left"], z["right"], z["level"])
lab, anc = level_partitions(H)[LEVEL]
reps = np.unique(anc)                                    # cluster k -> tree node reps[k] (same rule as s09)
desc = pd.read_csv(os.path.join(ROOT, "results", "tree", "topic_descriptions.csv"), usecols=["id", "label", "size"]).set_index("id")
P = pd.read_csv(os.path.join(ROOT, "results", "tables", "taxonomy", "node_critique_profiles.csv"))
P = P[P.level == LEVEL]

weak = ["novelty", "baselines", "generalization", "ablation", "significance", "theory", "benchmarks", "clarity",
        "efficiency", "reproducibility", "related_work"]
strong = ["s_novelty", "s_empirical", "s_significance", "s_theory", "s_clarity", "s_resource", "s_simplicity", "s_insight"]
cats = [c for c in weak + strong if c in set(P.category)]
M = P.pivot(index="cluster", columns="category", values="lift")[cats]
Q = P.pivot(index="cluster", columns="category", values="q")[cats]
L2 = np.log2(M.clip(lower=1e-3))


def name(k):
    v = int(reps[k])
    if v in desc.index:
        return f"{desc.loc[v, 'label']}  ({int(desc.loc[v, 'size']):,})"
    return f"paper {v}"


order = L2[weak[:3]].mean(axis=1).sort_values(ascending=False).index
L2, Q = L2.loc[order], Q.loc[order]
rows = [name(k) for k in order]
pretty = {c: c.replace("s_", "").replace("_", " ") for c in cats}

cmap = LinearSegmentedColormap.from_list("bwr2", ["#1f4fa0", "#ffffff", "#c62828"])
lim = float(np.nanmax(np.abs(L2.values)))
fig, ax = plt.subplots(figsize=(15, 9.5))
im = ax.imshow(L2.values, cmap=cmap, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto")
for i in range(L2.shape[0]):
    for j in range(L2.shape[1]):
        if Q.values[i, j] < 0.05:
            ax.plot(j, i, "o", ms=3.2, color="black")
ax.set_xticks(range(len(cats)))
ax.set_xticklabels([pretty[c] for c in cats], rotation=45, ha="right", fontsize=10, fontweight="bold")
ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=9.5)
nw = len([c for c in cats if c in weak])
ax.axvline(nw - 0.5, color="black", lw=2.5)
ax.text((nw - 1) / 2, -1.0, "WEAKNESSES raised", ha="center", fontsize=11, fontweight="bold")
ax.text(nw + (len(cats) - nw - 1) / 2, -1.0, "STRENGTHS praised", ha="center", fontsize=11, fontweight="bold")
for s in ax.spines.values():
    s.set_linewidth(1.6)
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
cb.set_label("log2(lift): red = more often than the rest of ICLR, blue = less often", fontweight="bold")
ax.set_title(f"What reviewers criticise and praise in each of the {len(rows)} research areas (tree level {LEVEL})\n"
             "black dot = significant after FDR correction (q < 0.05); areas sorted by their top-3 weakness lift",
             fontweight="bold", pad=28)
fig.savefig(os.path.join(OUT, "fig20_critique_heatmap.png"), dpi=900, bbox_inches="tight")
fig.savefig(os.path.join(OUT, "fig20_critique_heatmap.pdf"), bbox_inches="tight")
pd.concat([L2.round(3).set_axis(rows), ], axis=1).to_csv(os.path.join(OUT, "fig20_critique_heatmap_log2lift.csv"))
print("areas:", len(rows), "categories:", len(cats), "significant cells:", int((Q.values < 0.05).sum()))
