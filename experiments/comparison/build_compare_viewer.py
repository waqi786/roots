"""Builds results/viewer/new_roots_compare_viewer.html: one self-contained page that puts two ROOTS runs side by side.

- a drop-down above each panel picks the run (baseline w_sem 0.75, w_sem 0.5, level-aware prompt)
- each panel is a tree explorer that opens from the root; clicking a topic shows its description and scores
- the two panels are synced: clicking a topic on one side opens the matching topic on the other side
  (same node id when both runs share a tree; otherwise the node at the same level with the largest paper overlap,
  measured by Jaccard over the papers under each node)
- a Metrics tab shows every headline number from headline_comparison.csv with the best value marked, and
  per-level charts drawn from per_level_comparison.csv

Run from the repository root after make_comparison.py:  python experiments/comparison/build_compare_viewer.py
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CMP = os.path.join(ROOT, "experiments", "comparison")
OUT = os.path.join(ROOT, "results", "viewer", "new_roots_compare_viewer.html")
RUNS = {
    "baseline": ("Baseline (w_sem 0.75)", "results/tree"),
    "w_sem_0.5": ("w_sem 0.5", "experiments/w_sem_0.5/tree"),
    "level_aware": ("Level-aware prompt", "experiments/level_aware/tree"),
}


def ancestors_by_level(left, right, level, N):
    M = len(left)
    parent = np.full(M, -1, dtype=np.int64)
    internal = np.where(left >= 0)[0]
    parent[left[internal]] = internal
    parent[right[internal]] = internal
    maxL = int(level.max())
    anc = np.full((maxL + 1, N), -1, dtype=np.int64)
    cur = np.arange(N)
    for _ in range(maxL + 2):
        ok = cur >= 0
        anc[level[cur[ok]], np.where(ok)[0]] = cur[ok]
        nxt = np.where(ok, parent[np.where(ok, cur, 0)], -1)
        cur = nxt
    return anc


def best_match(ancA, ancB, size_a, size_b):
    """For every node of tree A: the node of tree B at the same level with the largest Jaccard overlap."""
    match, jac = {}, {}
    for L in range(1, ancA.shape[0]):
        a, b = ancA[L], ancB[L]
        ok = (a >= 0) & (b >= 0)
        if not ok.any():
            continue
        ct = pd.DataFrame({"a": a[ok], "b": b[ok]}).value_counts().rename("inter").reset_index()
        ct["j"] = ct.inter / (size_a[ct.a.values] + size_b[ct.b.values] - ct.inter)
        top = ct.sort_values("j", ascending=False).drop_duplicates("a")
        for r in top.itertuples():
            match[int(r.a)] = int(r.b)
            jac[int(r.a)] = round(float(r.j), 3)
    return match, jac


trees, nodes, md5 = {}, {}, {}
for run, (_, folder) in RUNS.items():
    z = np.load(os.path.join(ROOT, folder, "tree_main.npz"))
    N = int(z["N"]); left, right, level = z["left"], z["right"], z["level"]
    size = np.ones(len(left), dtype=np.int64)
    for v in np.argsort(level, kind="stable"):
        if left[v] >= 0:
            size[v] = size[left[v]] + size[right[v]]
    trees[run] = dict(N=N, left=left, right=right, level=level, size=size, anc=ancestors_by_level(left, right, level, N))
    md5[run] = open(os.path.join(CMP, "data", run, "tree_md5.txt")).read().strip()
    d = pd.read_csv(os.path.join(ROOT, folder, "topic_descriptions.csv"), usecols=["id", "level", "size", "core", "label", "entail_min", "words"])
    nodes[run] = d

# matches between every ordered pair of runs
pairs = {}
for a in RUNS:
    for b in RUNS:
        if a == b or md5[a] == md5[b]:
            continue
        TA, TB = trees[a], trees[b]
        m, j = best_match(TA["anc"], TB["anc"], TA["size"], TB["size"])
        pairs[f"{a}|{b}"] = {"m": m, "j": j}

data = {"runs": {}, "same": {}, "pairs": {}}
for run, (name, _) in RUNS.items():
    T, d = trees[run], nodes[run]
    N = T["N"]
    ids = np.arange(N, len(T["left"]))
    d = d.set_index("id").reindex(ids)
    data["runs"][run] = {
        "name": name, "N": N, "md5": md5[run], "root": int(len(T["left"]) - 1),
        "L": T["left"][N:].tolist(), "R": T["right"][N:].tolist(),
        "lv": T["level"][N:].tolist(), "sz": T["size"][N:].tolist(),
        "lab": d.label.fillna("").tolist(), "core": d.core.fillna("").tolist(),
        "ent": [None if pd.isna(x) else round(float(x), 3) for x in d.entail_min],
    }
for a in RUNS:
    for b in RUNS:
        if a != b and md5[a] == md5[b]:
            data["same"][f"{a}|{b}"] = 1
for k, v in pairs.items():
    keys = sorted(v["m"])
    data["pairs"][k] = {"from": keys, "to": [v["m"][x] for x in keys], "j": [v["j"][x] for x in keys]}

H = pd.read_csv(os.path.join(CMP, "headline_comparison.csv"))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return x


for r in RUNS:
    H[r] = H[r].map(num).astype(object)
PL = pd.read_csv(os.path.join(CMP, "per_level_comparison.csv"))
W = pd.read_csv(os.path.join(CMP, "description_length_by_level.csv"))
data["headline"] = json.loads(H.to_json(orient="records"))
data["perlevel"] = json.loads(PL.to_json(orient="records"))
data["words"] = json.loads(W.to_json(orient="records"))

TEMPLATE = open(os.path.join(CMP, "compare_viewer_template.html")).read()
html = TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":"), ensure_ascii=False))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(html)
print("wrote", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB", "pairs:", list(pairs), "same:", list(data["same"]))
