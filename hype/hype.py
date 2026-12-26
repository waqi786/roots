"""
ROOTS Hype Trend - step 3. For ICLR: place ICLR 2023-2026 papers on the ICLR 2027 ROOTS tree (level-aware, main branch)
with the ROOTS-Shift rule, then compute topic trends and the hype penalty.

Placement (same as ROOTS-Shift):
  score(paper, node) = 0.5 * cos(paper, node sentence) + 0.5 * cos(paper, mean of the node's own 2027 papers)
  all-mpnet-base-v2 on "title. abstract"; flat search over level-1 nodes; a paper inherits every ancestor;
  2027 papers are counted at their real place in the tree, so every number matches the tree view.
  (The leave-one-out placement of 2027 papers is still run, only as the placement check below.)
Population in every year: accepted + rejected papers (withdrawn and desk-rejected left out).
"""
import os, json, gzip, glob
import numpy as np, pandas as pd
from scipy.stats import spearmanr

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EMB = os.environ.get("HYPE_EMB", os.path.join(REPO, "cache", "hype", "emb"))
OUT = os.environ.get("HYPE_OUT", os.path.join(REPO, "cache", "hype", "out"))
REL = os.path.join(REPO, "results", "hype")
os.makedirs(OUT, exist_ok=True); os.makedirs(REL, exist_ok=True)
ALPHA, SEED = 0.5, 0
YEARS = [2023, 2024, 2025, 2026, 2027]
REF = 2027
TREND_LEVELS = list(range(1, 14))
PENALTY_LEVELS = [5, 6, 7, 8]
MAIN_LEVEL = 8                       # 159 sub-fields, close to the 165 sub-fields used for NeurIPS


def unit(x):
    x = np.asarray(x, dtype=np.float32)
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def load_chunks(name):
    fs = sorted(glob.glob(f"{EMB}/{name}_*.npy"))
    return np.concatenate([np.load(f) for f in fs]) if fs else None


# ---------------------------------------------------------------- tree
a = json.load(gzip.open(os.path.join(REPO, "viewer", "data", "atlas_level_aware.json.gz")))
N = a["meta"]["n_papers"]
lev = np.array(a["lev"]); par = np.array(a["par"])
ids27 = a["cmp"]["ids"]
L1 = np.load(f"{EMB}/L1_ids.npy")
col1 = {int(n): k for k, n in enumerate(L1)}
TOP = int(lev.max())


def anc_at(node, l):
    """Lowest ancestor (or the node itself) whose level is >= l."""
    while lev[node] < l and par[node] >= 0:
        node = par[node]
    return node


# ancestor node at every level for every level-1 node, and for every 2027 paper (true tree position)
UP1 = {l: np.array([anc_at(int(n), l) for n in L1]) for l in TREND_LEVELS + [TOP]}
UPP = {l: np.array([anc_at(i, l) for i in range(N)]) for l in TREND_LEVELS}
TOPICS = {l: np.unique(UPP[l]) for l in TREND_LEVELS}
TCOL = {l: {int(n): k for k, n in enumerate(TOPICS[l])} for l in TREND_LEVELS}


def sentence(n):
    return a["text"][n].split("\n\nSubtopics:")[0].strip()


def short(n):
    return a["label"][n].split(":")[0].strip()


# ---------------------------------------------------------------- data
dec = pd.read_csv(os.path.join(REPO, "results", "decisions", "iclr2027_decisions.csv"), dtype=str).set_index("forum").decision
d27 = np.array([dec.get(i, "") for i in ids27])
r27 = np.array(a["sc"]["avg_rating"][:N], dtype=float)
old = pd.read_csv(f"{EMB}/old_index.csv", dtype=str)
allold = pd.read_csv(os.path.join(REPO, "data", "raw", "iclr_2023_2026_papers.csv"), dtype=str, keep_default_na=False).set_index("id")
old["year"] = old.year.astype(int)
old["rating"] = pd.to_numeric(allold.loc[old.id, "mean_rating"].values, errors="coerce")
old["decision"] = allold.loc[old.id, "decision"].values

T1 = unit(load_chunks("sent")); E27 = unit(load_chunks("p27")); Eold = unit(load_chunks("old"))
assert len(T1) == len(L1) and len(E27) == N and len(Eold) == len(old), (len(T1), len(E27), len(Eold))

# ---------------------------------------------------------------- placement
own = np.array([col1.get(int(par[i]), -1) for i in range(N)])          # each 2027 paper's own level-1 node
k1 = len(L1)
S = np.zeros((k1, E27.shape[1]), np.float64); np.add.at(S, own[own >= 0], E27[own >= 0])
C = np.bincount(own[own >= 0], minlength=k1).astype(np.float64)
M = unit(S / np.maximum(C, 1)[:, None])


def assign_flat(E, loo_own=None, chunk=2048):
    best = np.zeros(len(E), np.int32); bs = np.zeros(len(E), np.float32); mg = np.zeros(len(E), np.float32)
    for s in range(0, len(E), chunk):
        X = E[s:s + chunk]
        sc = ALPHA * (X @ T1.T) + (1 - ALPHA) * (X @ M.T)
        if loo_own is not None:
            o = loo_own[s:s + chunk]; ok = o >= 0; r = np.where(ok)[0]; oo = o[ok]
            sib = S[oo] - X[ok]; cnt = C[oo] - 1
            sib = unit(sib / np.maximum(cnt, 1)[:, None])
            v = ALPHA * (X[ok] * T1[oo]).sum(1) + (1 - ALPHA) * (X[ok] * sib).sum(1)
            v[cnt < 1] = ALPHA * (X[ok] * T1[oo]).sum(1)[cnt < 1]          # a node with only this paper: sentence only
            sc[r, oo] = v
        top2 = np.argpartition(-sc, 2, axis=1)[:, :2]
        v2 = np.take_along_axis(sc, top2, 1); order = np.argsort(-v2, 1)
        top2 = np.take_along_axis(top2, order, 1); v2 = np.take_along_axis(v2, order, 1)
        best[s:s + chunk] = top2[:, 0]; bs[s:s + chunk] = v2[:, 0]; mg[s:s + chunk] = v2[:, 0] - v2[:, 1]
    return best, bs, mg


cache = f"{OUT}/assign.npz"
if os.path.exists(cache):
    z = np.load(cache); P27, SC27 = z["P27"], z["SC27"]; Pold, SCold = z["Pold"], z["SCold"]
else:
    P27, SC27, _ = assign_flat(E27, loo_own=own)
    Pold, SCold, _ = assign_flat(Eold)
    np.savez(cache, P27=P27, SC27=SC27, Pold=Pold, SCold=SCold)
print("placement done")

# leave-one-out check: does a 2027 paper land back in its own branch?
san = []
for l in TREND_LEVELS:
    acc = float((UP1[l][P27] == UPP[l]).mean())
    sz = np.bincount([TCOL[l][int(x)] for x in UPP[l]]) / N
    san.append(dict(level=l, topics=len(TOPICS[l]), back_in_own_branch=round(acc, 4), chance=round(float(sz @ sz), 5)))
san = pd.DataFrame(san); san.to_csv(f"{OUT}/placement_check.csv", index=False)
print(san.to_string(index=False))

# papers per year (accepted + rejected) as level-1 columns
keep27 = np.isin(d27, ["accept", "reject"])
assert (own >= 0).all(), 'a 2027 paper has no level-1 parent'
A = {REF: own[keep27]}   # real tree position of every 2027 paper
for y in YEARS[:-1]:
    A[y] = Pold[(old.year == y).values]
score_rows = [dict(year=y, papers=len(A[y]), median_score=float(np.median(SC27[keep27] if y == REF else SCold[(old.year == y).values]))) for y in YEARS]
pd.DataFrame(score_rows).to_csv(f"{OUT}/papers_per_year.csv", index=False)
print(pd.DataFrame(score_rows).to_string(index=False))


def cols(l, p1):
    return np.array([TCOL[l][int(x)] for x in UP1[l][p1]], np.int32) if len(p1) else np.zeros(0, np.int32)


COLS = {l: {y: cols(l, A[y]) for y in YEARS} for l in TREND_LEVELS}


def shares_from(cols_by_year, k, smooth=0.5):
    return {y: (np.bincount(c, minlength=k) + smooth) / (len(c) + smooth * k) for y, c in cols_by_year.items()}


X = np.array(YEARS, float) - np.mean(YEARS)


def slope_of(sh):
    Y = np.log2(np.stack([sh[y] for y in YEARS]))
    return (X[:, None] * (Y - Y.mean(0))).sum(0) / (X ** 2).sum()


# ---------------------------------------------------------------- ratings (z within each year)
z27 = np.full(N, np.nan)
z27[keep27] = (r27[keep27] - np.nanmean(r27[keep27])) / np.nanstd(r27[keep27])
old["z"] = old.groupby("year").rating.transform(lambda s: (s - s.mean()) / s.std())


def node_rating(l):
    """Mean z rating of the 2027 papers inside each topic (true tree position), as in ROOTS-Shift."""
    k = len(TOPICS[l]); c = np.array([TCOL[l][int(x)] for x in UPP[l]])
    ok = np.isfinite(z27)
    s = np.bincount(c[ok], weights=z27[ok], minlength=k); n = np.bincount(c[ok], minlength=k)
    return np.where(n > 0, s / np.maximum(n, 1), np.nan), np.bincount(c, minlength=k)


# ---------------------------------------------------------------- trends
rng = np.random.default_rng(SEED)
TR = {}
for l in TREND_LEVELS:
    k = len(TOPICS[l]); B = 100 if l <= 2 else 200
    sh = shares_from(COLS[l], k); s0 = slope_of(sh)
    boots = np.array([slope_of(shares_from({y: c[rng.integers(0, len(c), len(c))] for y, c in COLS[l].items()}, k)) for _ in range(B)])
    lo, hi = np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0)
    early = (sh[YEARS[0]] + sh[YEARS[1]]) / 2
    lab = np.where(lo > 0, "rising", np.where(hi < 0, "declining", "stable")).astype(object)
    n_last = np.bincount(COLS[l][REF], minlength=k)
    lab[(early < 0.25 * sh[REF]) & (n_last >= 3)] = "new"
    rz, size = node_rating(l)
    df = pd.DataFrame(dict(level=l, node_id=TOPICS[l], label=[short(n) for n in TOPICS[l]], slope=s0, lo=lo, hi=hi, trend=lab,
                           hype_pct_per_year=(2 ** s0 - 1) * 100, rating_z_2027=rz, tree_size=size))
    for y in YEARS:
        df[f"share_{y}"] = sh[y]; df[f"n_{y}"] = np.bincount(COLS[l][y], minlength=k)
    df["log2_growth_26_27"] = np.log2(sh[2027] / sh[2026])
    df["sentence"] = [sentence(n) for n in TOPICS[l]]
    TR[l] = df
    print(f"level {l}: {k} topics, labels {df.trend.value_counts().to_dict()}")
pd.concat(TR.values()).to_csv(f"{OUT}/topic_trends_all_levels.csv", index=False)


# ---------------------------------------------------------------- hype penalty
def boot_ci(x, y, B=2000, seed=SEED):
    r = np.random.default_rng(seed); n = len(x); v = []
    for _ in range(B):
        i = r.integers(0, n, n); v.append(spearmanr(x[i], y[i]).correlation)
    return np.nanpercentile(v, [2.5, 97.5])


def perm_null(x, y, B=2000, seed=SEED):
    r = np.random.default_rng(seed)
    return np.array([spearmanr(x, r.permutation(y)).correlation for _ in range(B)])


def year_shuffle_null(l, rz, ok, B=200, seed=SEED):
    """Noise baseline: shuffle the year labels of all placed papers, recompute slopes and last-year growth, correlate with rating."""
    r = np.random.default_rng(seed); k = len(TOPICS[l])
    allc = np.concatenate([COLS[l][y] for y in YEARS]); sizes = [len(COLS[l][y]) for y in YEARS]
    out, outg = [], []
    for _ in range(B):
        p = r.permutation(allc); parts = np.split(p, np.cumsum(sizes)[:-1])
        sh = shares_from(dict(zip(YEARS, parts)), k)
        out.append(spearmanr(slope_of(sh)[ok], rz[ok]).correlation)
        outg.append(spearmanr(np.log2(sh[2027] / sh[2026])[ok], rz[ok]).correlation)
    return np.array(out), np.array(outg)


pen = []
for l in PENALTY_LEVELS:
    t = TR[l]; ok = (t.tree_size >= 4).values & np.isfinite(t.rating_z_2027.values)
    x, y = t.slope.values[ok], t.rating_z_2027.values[ok]
    rho = spearmanr(x, y).correlation; ci = boot_ci(x, y)
    pn = perm_null(x, y); ysn, ysg = year_shuffle_null(l, t.rating_z_2027.values, ok)
    g = t.log2_growth_26_27.values[ok]; rho_g = spearmanr(g, y).correlation; ci_g = boot_ci(g, y)
    pen.append(dict(level=l, topics=int(ok.sum()), rho_slope_vs_rating=rho, ci_lo=ci[0], ci_hi=ci[1],
                    p_perm=float((np.abs(pn) >= abs(rho)).mean()),
                    noise_perm_mean=float(pn.mean()), noise_perm_lo=float(np.percentile(pn, 2.5)), noise_perm_hi=float(np.percentile(pn, 97.5)),
                    noise_yearshuffle_mean=float(ysn.mean()), noise_yearshuffle_lo=float(np.percentile(ysn, 2.5)), noise_yearshuffle_hi=float(np.percentile(ysn, 97.5)),
                    rho_growth26_27_vs_rating=rho_g, ci_g_lo=ci_g[0], ci_g_hi=ci_g[1],
                    p_g_perm=float((np.abs(perm_null(g, y)) >= abs(rho_g)).mean()),
                    noise_g_yearshuffle_lo=float(np.percentile(ysg, 2.5)), noise_g_yearshuffle_hi=float(np.percentile(ysg, 97.5))))
    print(pen[-1])
pen = pd.DataFrame(pen); pen.to_csv(f"{OUT}/hype_penalty_subfield.csv", index=False)

# within each topic over time: does a topic's yearly share move with its yearly mean rating?
pz = {REF: z27[keep27]}
for y in YEARS[:-1]:
    pz[y] = old.z.values[(old.year == y).values]
within = []
for l in (7, 8):
    k = len(TOPICS[l]); sh = shares_from(COLS[l], k)
    zs = {}
    for y in YEARS:
        c = COLS[l][y]; w = pz[y]; ok = np.isfinite(w)
        s = np.bincount(c[ok], weights=w[ok], minlength=k); n = np.bincount(c[ok], minlength=k)
        zs[y] = (np.where(n >= 5, s / np.maximum(n, 1), np.nan), n)
    good = np.all([zs[y][1] >= 5 for y in YEARS], axis=0)
    SH = np.stack([sh[y] for y in YEARS])[:, good]; ZZ = np.stack([zs[y][0] for y in YEARS])[:, good]
    rhos = np.array([spearmanr(SH[:, j], ZZ[:, j]).correlation for j in range(good.sum())])
    rhos = rhos[np.isfinite(rhos)]
    r = np.random.default_rng(SEED)
    bmed = [np.median(rhos[r.integers(0, len(rhos), len(rhos))]) for _ in range(2000)]
    null = []
    for _ in range(1000):
        v = [spearmanr(SH[:, j], r.permutation(ZZ[:, j])).correlation for j in range(SH.shape[1])]
        null.append(np.nanmedian(v))
    within.append(dict(level=l, topics=len(rhos), median_rho=float(np.median(rhos)), mean_rho=float(np.mean(rhos)),
                       ci_lo=float(np.percentile(bmed, 2.5)), ci_hi=float(np.percentile(bmed, 97.5)),
                       share_negative=float((rhos < 0).mean()),
                       noise_median_mean=float(np.mean(null)), noise_lo=float(np.percentile(null, 2.5)), noise_hi=float(np.percentile(null, 97.5)),
                       p_perm=float((np.abs(np.array(null)) >= abs(np.median(rhos))).mean())))
    print(within[-1])
pd.DataFrame(within).to_csv(f"{OUT}/hype_penalty_within_topic.csv", index=False)

# early signal (as in ROOTS-Shift): rating of a topic's 2023-24 papers vs its later growth
early = []
for l in (6, 7, 8):
    k = len(TOPICS[l]); sh = shares_from(COLS[l], k)
    c = np.concatenate([COLS[l][2023], COLS[l][2024]]); w = np.concatenate([pz[2023], pz[2024]]); ok = np.isfinite(w)
    s = np.bincount(c[ok], weights=w[ok], minlength=k); n = np.bincount(c[ok], minlength=k)
    ez = np.where(n >= 5, s / np.maximum(n, 1), np.nan)
    later = np.log2((sh[2026] + sh[2027]) / (sh[2023] + sh[2024]))
    m = np.isfinite(ez)
    rr = spearmanr(ez[m], later[m]).correlation; ci = boot_ci(ez[m], later[m])
    early.append(dict(level=l, topics=int(m.sum()), rho_early_rating_vs_later_growth=rr, ci_lo=ci[0], ci_hi=ci[1]))
pd.DataFrame(early).to_csv(f"{OUT}/early_rating_vs_later_growth.csv", index=False)
print(pd.DataFrame(early).to_string(index=False))

# ---------------------------------------------------------------- data for the viewer tab
VIEW_LEVELS = [10, 8, 6]
view = dict(years=YEARS, main_level=MAIN_LEVEL, levels={}, penalty={}, within=within, placement=san.to_dict("records"),
            papers_per_year=score_rows)
for l in VIEW_LEVELS:
    t = TR[l]
    view["levels"][str(l)] = dict(
        node=t.node_id.astype(int).tolist(), label=t.label.tolist(),
        sh=np.round(np.stack([t[f"share_{y}"] for y in YEARS], 1) * 100, 3).tolist(),
        n=np.stack([t[f"n_{y}"] for y in YEARS], 1).astype(int).tolist(),
        slope=np.round(t.slope, 4).tolist(), g=np.round(t.log2_growth_26_27, 4).tolist(), lo=np.round(t.lo, 4).tolist(), hi=np.round(t.hi, 4).tolist(),
        trend=t.trend.tolist(), rz=[None if not np.isfinite(v) else round(float(v), 3) for v in t.rating_z_2027],
        size=t.tree_size.astype(int).tolist())
for l in PENALTY_LEVELS:
    view["penalty"][str(l)] = {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else int(v)) for k, v in pen[pen.level == l].iloc[0].items()}
# 2027 paper -> topic column at each view level (aligned with the viewer's paper order)
L6 = min(VIEW_LEVELS)
view["paper_topic"] = [TCOL[L6][int(x)] for x in UPP[L6]]          # 2027 paper -> level-6 topic column
view["up"] = {str(l): [TCOL[l][int(anc_at(int(n), l))] for n in TOPICS[L6]] for l in VIEW_LEVELS if l != L6}
json.dump(view, open(f"{OUT}/hype_view.json", "w"), separators=(",", ":"))
print("saved", f"{OUT}/hype_view.json", os.path.getsize(f"{OUT}/hype_view.json") // 1024, "KB")

# ---------------------------------------------------------------- every topic node: papers per year, label, forecast
# (for the trend curve in the topic panel of the tree)
NN = len(lev); cnt = np.zeros((NN, len(YEARS)), np.int64)
for j, y in enumerate(YEARS):
    np.add.at(cnt[:, j], L1[A[y]], 1)
order = np.argsort(lev[N:], kind="stable") + N                     # children before parents
for v in order:
    if par[v] >= 0 and lev[v] < lev[par[v]]:
        cnt[par[v]] += cnt[v]
tot = np.array([len(A[y]) for y in YEARS], float)
shr = (cnt + 0.5) / (tot + 0.5)                                    # smoothed share, only used for the log trend
lab_of, slope_of_node = {}, {}
for l, t in TR.items():
    for nid, lb, sl in zip(t.node_id, t.trend, t.slope):
        lab_of[int(nid)] = lb; slope_of_node[int(nid)] = sl


def damped(sh3):
    """ROOTS-Shift damped trend: last log share plus half of the 3-year log slope."""
    yy = np.log(sh3); b = np.polyfit(np.arange(3), yy, 1)[0]
    return float(np.exp(yy[-1] + 0.5 * b))


fc = np.array([damped(shr[v, -3:]) if cnt[v, -1] > 0 else np.nan for v in range(N, NN)])
# backtest on the sub-fields: forecast 2027 from 2023-2026 and compare with the real 2027 share
sub = [int(v) for v in TOPICS[MAIN_LEVEL]]
true27 = cnt[sub, -1] / tot[-1]
bt = dict(damped=float(np.mean(np.abs(np.array([damped(shr[v, -4:-1]) for v in sub]) - true27)) * 100),
          naive=float(np.mean(np.abs(cnt[sub, -2] / tot[-2] - true27)) * 100))
print("forecast backtest on 2027, mean abs error in % points:", bt)
CODE = {"rising": 1, "new": 2, "stable": 3, "declining": 4}
view["nodes"] = dict(offset=int(N), totals=tot.astype(int).tolist(),
                     n=[cnt[N:, j].astype(int).tolist() for j in range(len(YEARS))],
                     tr=[CODE.get(lab_of.get(v, ""), 0) for v in range(N, NN)],
                     sl=[None if v not in slope_of_node else round(float(slope_of_node[v]), 3) for v in range(N, NN)],
                     fc=[None if not np.isfinite(x) else round(float(x) * 100, 3) for x in fc], backtest=bt)
# stacked area: the 5, 10 and 20 top groups
view["stack"] = {}
for l in (13, 12, 11):
    t = TR[l]
    view["stack"][str(l)] = dict(node=t.node_id.astype(int).tolist(), label=t.label.tolist(), trend=t.trend.tolist(),
                                 sh=np.round(np.stack([t[f"n_{y}"] / len(A[y]) for y in YEARS], 1) * 100, 3).tolist())
json.dump(view, open(f"{OUT}/hype_view.json", "w"), separators=(",", ":"))
print("saved", f"{OUT}/hype_view.json", os.path.getsize(f"{OUT}/hype_view.json") // 1024, "KB")

# ---------------------------------------------------------------- release files (results/hype/)
import shutil
for f in ("hype_view.json", "hype_penalty_subfield.csv", "hype_penalty_within_topic.csv", "early_rating_vs_later_growth.csv",
          "placement_check.csv", "papers_per_year.csv"):
    shutil.copy(f"{OUT}/{f}", f"{REL}/{f}")
tr = pd.concat(TR.values()); tr[tr.level >= 5].to_csv(f"{REL}/topic_trends_levels5to13.csv.gz", index=False)
pl = old[["year", "id", "decision", "rating"]].copy(); pl["level1_node"] = L1[Pold]; pl["score"] = np.round(SCold, 4)
p27 = pd.DataFrame(dict(year=REF, id=ids27, decision=d27, rating=r27, level1_node=L1[own], loo_level1_node=L1[P27], loo_score=np.round(SC27, 4)))
pd.concat([pl, p27]).to_csv(f"{REL}/placements_2023_2027.csv.gz", index=False)
print("release files in", REL)
