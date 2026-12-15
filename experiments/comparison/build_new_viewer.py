"""Builds results/viewer/new_roots_viewer.html: the full ROOTS atlas for all three runs in one self-contained file.

Inputs (all in this repository):
  results/viewer/old_roots_atlas_viewer.html and experiments/<run>/viewer/old_roots_atlas_viewer_<run>.html
      (the stage-s13 atlas of each run: tree, texts, 51 measures, suggestions)
  results/tree/tree_main.npz, experiments/<run>/tree/tree_main.npz       (to match topics across runs)
  experiments/comparison/*.csv and data/                                   (comparison numbers, from make_comparison.py)
  results/results.json, results/tables/, results/stage_status_baseline.json (conference dashboard)
Template: experiments/comparison/new_viewer_template.html (made by make_new_viewer_template.py).
The paper texts are stored once and shared by the three runs; each run is decoded only when it is opened.
Run from the repository root:  python experiments/comparison/build_new_viewer.py
"""
import base64, gzip, json, os, re, sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CMP = os.path.join(ROOT, "experiments", "comparison")
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.setdefault("PROJ", ROOT)
from treelib import Hier, level_partitions  # noqa: E402

RUNS = ["baseline", "w_sem_0.5", "level_aware"]
NAME = {"baseline": "Baseline (w_sem 0.75)", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware prompt"}
COL = {"baseline": "#1f5fbf", "w_sem_0.5": "#e89a1c", "level_aware": "#0f6b38"}
ATLAS = {"baseline": "results/viewer/old_roots_atlas_viewer.html",
         "w_sem_0.5": "experiments/w_sem_0.5/viewer/old_roots_atlas_viewer_w_sem_0.5.html",
         "level_aware": "experiments/level_aware/viewer/old_roots_atlas_viewer_level_aware.html"}
TREE = {"baseline": "results/tree", "w_sem_0.5": "experiments/w_sem_0.5/tree", "level_aware": "experiments/level_aware/tree"}
WHAT = {"baseline": "Main run. Paper vector = 75% meaning (MPNet + BGE) and 25% keywords (TF-IDF + LSA); default description prompt.",
        "w_sem_0.5": "Equal weight for meaning and keywords, so the Blossom tree is built again. Everything else as the baseline.",
        "level_aware": "Same tree as the baseline. The description prompt asks for a sub-field at levels 3-5, a broad area at 6-8, a general theme at 9+."}
STATUS = {"baseline": "All 16 stages done", "w_sem_0.5": "All 16 stages done",
          "level_aware": "Stages 1-13, 15, 16 done; s14 (72B rewrite) to be re-run"}


def p(*a):
    return os.path.join(ROOT, *a)


def load_atlas(f):
    s = open(f).read()
    m = max(re.finditer(r"[A-Za-z0-9+/=]{100000,}", s), key=lambda m: m.end() - m.start())
    return json.loads(gzip.decompress(base64.b64decode(m.group(0))))


def gzb64(o):
    return base64.b64encode(gzip.compress(json.dumps(o, separators=(",", ":"), allow_nan=False).encode(), 9)).decode()


def clean(x):
    if isinstance(x, float):
        return None if not np.isfinite(x) else x
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


A = {r: load_atlas(p(ATLAS[r])) for r in RUNS}
N = A["baseline"]["meta"]["n_papers"]
for r in RUNS:
    assert A[r]["label"][:N] == A["baseline"]["label"][:N] and A[r]["text"][:N] == A["baseline"]["text"][:N] and A[r]["cmp"] == A["baseline"]["cmp"]
KEYS = list(A["baseline"]["sc"])
full_keys = [k for k in KEYS if any(A[r]["sc"][k][:N] != A["baseline"]["sc"][k][:N] for r in RUNS)]
print("measures that differ per run on papers:", full_keys)

blobs = {"shared": gzb64({"leaf_label": A["baseline"]["label"][:N], "leaf_text": A["baseline"]["text"][:N], "cmp": A["baseline"]["cmp"],
                          "leaf_sc": {k: A["baseline"]["sc"][k][:N] for k in KEYS if k not in full_keys}})}
for r in RUNS:
    a = A[r]
    meta = dict(a["meta"]); meta["model"] = f"ROOTS {NAME[r]} · MPNet (mean-centred)"
    blobs[r] = gzb64({"meta": meta, "par": a["par"], "lev": a["lev"], "np": a["np"], "label": a["label"][N:], "text": a["text"][N:],
                      "sc": {k: (a["sc"][k] if k in full_keys else a["sc"][k][N:]) for k in KEYS}, "sc_full": full_keys, "sug": a["sug"]})

# ---------------------------------------------------------------- topic matching across runs
T, md5 = {}, {}
for r in RUNS:
    z = np.load(p(TREE[r], "tree_main.npz"))
    left, right, level = z["left"], z["right"], z["level"]
    assert int(z["N"]) == N and len(left) == len(A[r]["par"])
    size = np.ones(len(left), dtype=np.int64)
    for v in np.argsort(level, kind="stable"):
        if left[v] >= 0:
            size[v] = size[left[v]] + size[right[v]]
    parent = np.full(len(left), -1, dtype=np.int64); it = np.where(left >= 0)[0]; parent[left[it]] = it; parent[right[it]] = it
    assert parent.tolist() == A[r]["par"], "atlas and tree disagree"
    anc = np.full((int(level.max()) + 1, N), -1, dtype=np.int64); cur = np.arange(N)
    for _ in range(int(level.max()) + 2):
        ok = cur >= 0
        anc[level[cur[ok]], np.where(ok)[0]] = cur[ok]
        cur = np.where(ok, parent[np.where(ok, cur, 0)], -1)
    T[r] = dict(size=size, anc=anc, M=len(left))
    md5[r] = open(os.path.join(CMP, "data", r, "tree_md5.txt")).read().strip()

maps, overlap = {}, []
for a in RUNS:
    for b in RUNS:
        if a == b or md5[a] == md5[b]:
            continue
        to = np.full(T[a]["M"] - N, -1, dtype=np.int64); jj = np.zeros(T[a]["M"] - N)
        for L in range(1, T[a]["anc"].shape[0]):
            x, y = T[a]["anc"][L], T[b]["anc"][L]; ok = (x >= 0) & (y >= 0)
            if not ok.any():
                continue
            ct = pd.DataFrame({"a": x[ok], "b": y[ok]}).value_counts().rename("inter").reset_index()
            ct["j"] = ct.inter / (T[a]["size"][ct.a.values] + T[b]["size"][ct.b.values] - ct.inter)
            top = ct.sort_values("j", ascending=False).drop_duplicates("a")
            to[top.a.values - N] = top.b.values; jj[top.a.values - N] = top.j.values
            if a == "baseline" and b == "w_sem_0.5":
                overlap.append({"level": L, "jaccard": round(float(top.j.mean()), 4), "topics": int(len(top))})
        maps[f"{a}|{b}"] = {"to": to.tolist(), "j": np.round(jj, 3).tolist()}

# ---------------------------------------------------------------- comparison tables
num = lambda x: (float(x) if re.fullmatch(r"-?[0-9.]+(e-?[0-9]+)?", str(x)) else x)
H = pd.read_csv(os.path.join(CMP, "headline_comparison.csv")).astype(object)
headline = [{k: (num(v) if k in RUNS else v) for k, v in row.items()} for row in H.where(pd.notna(H), None).to_dict(orient="records")]
PL = pd.read_csv(os.path.join(CMP, "per_level_comparison.csv"))
W = pd.read_csv(os.path.join(CMP, "description_length_by_level.csv"))
TS = pd.read_csv(os.path.join(CMP, "significance_tests.csv"))
navdepth = {}
for r in RUNS:
    d = pd.read_csv(os.path.join(CMP, "data", r, "navigation_llm_items.csv"))
    g = d.groupby("depth").llm_right.agg(["mean", "size"]); g = g[g["size"] >= 100]
    navdepth[r] = {int(k): round(float(v), 4) for k, v in g["mean"].items()}

# ---------------------------------------------------------------- conference data (baseline)
R = json.load(open(p("results", "results.json")))
NICE = {"baselines": "baselines", "ablation": "ablation", "benchmarks": "benchmarks", "novelty": "novelty", "theory": "theory",
        "clarity": "clarity", "reproducibility": "reproducibility", "efficiency": "efficiency", "generalization": "generalization",
        "significance": "significance", "related_work": "related work"}
nice = lambda c: ("praise: " + NICE.get(c[2:], c[2:]).replace("_", " ")) if c.startswith("s_") else NICE.get(c, c)
TA = pd.read_csv(p("results", "tables", "taxonomy_agreement.csv"))
prevalence = [{"name": nice(c) if t == "weakness" else nice("s_" + c.replace("s_", "")), "v": float(v), "type": t, "kappa": float(k)}
              for c, t, v, k in zip(TA.category, TA.type, TA.prevalence_q14_all, TA.kappa_q14_q32)]
tagagree = [{"name": x["name"], "type": x["type"], "kappa": x["kappa"], "kappa_maj": float(km)} for x, km in zip(prevalence, TA.kappa_q14_vs_majority_of_3)]
tags = set(TA.category)
CF = pd.read_csv(p("results", "tables", "criticism_rating_model.csv"))
coef = [{"name": nice(t), "coef": c, "ci_lo": lo, "ci_hi": hi, "p": max(pv, 1e-300)} for t, c, lo, hi, pv in zip(CF.term, CF.coef, CF.ci_lo, CF.ci_hi, CF.p) if t in tags]
coef.sort(key=lambda x: x["coef"])
def logit(f):
    d = pd.read_csv(p("results", "tables", "insights", f)); d = d[d.term.isin(tags)].sort_values("odds_ratio")
    return [{"name": nice(t), "odds_ratio": o, "ci_lo": lo, "ci_hi": hi, "p": max(pv, 1e-300)} for t, o, lo, hi, pv in zip(d.term, d.odds_ratio, d.ci_lo, d.ci_hi, d.p)]
ETA = pd.read_csv(p("results", "tables", "analysis", "review_scores_eta2.csv"))
ETA = ETA[(ETA.dim == "rating_mean") & ETA.method.isin(["tree", "kmeans", "balanced_kmeans", "ward", "recursive_2means"])]
JA = pd.read_csv(p("results", "tables", "evaluation", "judge_ladder_agreement.csv"))
SS = json.load(open(p("results", "stage_status_baseline.json")))
EP = pd.read_csv(p("results", "tables", "eval_per_level.csv"))
# critique heatmap at level 11 (same rule as stage s09 and extra_visuals/make_critique_heatmap.py)
z = np.load(p("results", "tree", "tree_main.npz")); Hh = Hier(int(z["N"]), z["left"], z["right"], z["level"])
LEVEL = 11; lab, anc = level_partitions(Hh)[LEVEL]; reps = np.unique(anc)
desc = pd.read_csv(p("results", "tree", "topic_descriptions.csv"), usecols=["id", "label", "size"]).set_index("id")
PR = pd.read_csv(p("results", "tables", "taxonomy", "node_critique_profiles.csv")); PR = PR[PR.level == LEVEL]
weak = ["novelty", "baselines", "generalization", "ablation", "significance", "theory", "benchmarks", "clarity", "efficiency", "reproducibility", "related_work"]
strong = ["s_novelty", "s_empirical", "s_significance", "s_theory", "s_clarity", "s_resource", "s_simplicity", "s_insight"]
cats = [c for c in weak + strong if c in set(PR.category)]
LF = np.log2(PR.pivot(index="cluster", columns="category", values="lift")[cats].clip(lower=1e-3))
Q = PR.pivot(index="cluster", columns="category", values="q")[cats]
order = LF[[c for c in weak if c in cats][:3]].mean(axis=1).sort_values(ascending=False).index
heat = {"level": LEVEL, "cats": [nice(c) for c in cats], "n_weak": len([c for c in cats if c in weak]),
        "areas": [{"node": int(reps[k]), "label": str(desc.loc[int(reps[k]), "label"]), "size": int(desc.loc[int(reps[k]), "size"])} for k in order],
        "lift": np.round(LF.loc[order].values, 3).tolist(), "q": Q.loc[order].values.tolist()}

# ---------------------------------------------------------------- disagreement and withdrawn vs active (paper level, baseline)
# every paper's own numbers from the stage-s13 atlas: rating_std = spread of its reviewers' ratings,
# withdrawn_rate = 1 if withdrawn, crit_*/praise_* = share of its reviews that raise the point.
from scipy import stats  # noqa: E402
PS = {k: np.array([np.nan if v is None else v for v in A["baseline"]["sc"][k][:N]], float) for k in KEYS}
assert len(anc) == N and len(reps) == len(heat["areas"])
wd_ = PS["withdrawn_rate"] == 1; std_ = PS["rating_std"]; rat_ = PS["avg_rating"]
assert int(wd_.sum()) == R["data"]["n_withdrawn"], "withdrawn count does not match results.json"


def mean_ci(x):
    x = x[np.isfinite(x)]; m = float(x.mean()); h = 1.96 * float(x.std(ddof=1)) / np.sqrt(len(x))
    return m, m - h, m + h, int(len(x))


def wilson(k, n):
    ph = k / n; z = 1.96; c = (ph + z * z / (2 * n)) / (1 + z * z / n); h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return float(ph), float(c - h), float(c + h)


def area_rows(fn):
    out = []
    for a in heat["areas"]:
        v = fn(anc == a["node"]); out.append(dict(a, v=v[0], lo=v[1], hi=v[2]))
    return sorted(out, key=lambda r: -r["v"])


BINS = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.01]
BLAB = ["1-1.5", "1.5-2", "2-2.5", "2.5-3", "3-3.5", "3.5-4"]
bi = np.digitize(rat_, BINS) - 1
g_all = mean_ci(std_)
# how much the reviewers of one paper disagree: share of papers in bands of rating spread (std is discrete, e.g. 0.577 = one of three reviewers one step off)
SB = [(0, 0, "0 (all agree)"), (1e-9, 0.6, "up to 0.6"), (0.6 + 1e-9, 1.0, "0.6-1.0"), (1.0 + 1e-9, 1.5, "1.0-1.5"), (1.5 + 1e-9, 9, "over 1.5")]
spread_bins = [{"bin": lb, "v": float(((std_ >= a - 1e-12) & (std_ <= b + 1e-12)).mean()), "n": int(((std_ >= a - 1e-12) & (std_ <= b + 1e-12)).sum())} for a, b, lb in SB]
assert sum(b["n"] for b in spread_bins) == int(np.isfinite(std_).sum())
DM = pd.read_csv(p("results", "tables", "insights", "disagreement_model.csv"))
DM = DM[DM.term.str.startswith("split_")].copy(); DM["tag"] = DM.term.str[6:]
# the split feature is p(1-p) of the share of reviews that raise the point; 0.25 = exactly half of the reviewers raise it
split = [{"name": nice(t), "v": 0.25 * c, "lo": 0.25 * lo, "hi": 0.25 * hi, "p": max(pv, 1e-300)} for t, c, lo, hi, pv in zip(DM.tag, DM.coef, DM.ci_lo, DM.ci_hi, DM.p)]
split.sort(key=lambda x: -x["v"])
disagree = {"overall": {"v": g_all[0], "lo": g_all[1], "hi": g_all[2], "n": g_all[3]},
            "agree_all": float((std_ == 0).mean()), "areas": area_rows(lambda s: mean_ci(std_[s])),
            "bins": spread_bins, "split": split, "r2": R.get("insights", {}).get("disagreement_r2")}

prof = []
for c in [c for c in KEYS if c.startswith("crit_") or c.startswith("praise_")]:
    x, y = PS[c][wd_], PS[c][~wd_]; x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    t = stats.ttest_ind(x, y, equal_var=False)
    tag = c[5:] if c.startswith("crit_") else "s_" + c[7:]
    prof.append({"name": nice(tag), "type": "weakness" if c.startswith("crit_") else "strength", "w": float(x.mean()), "a": float(y.mean()), "p": max(float(t.pvalue), 1e-300)})
pv = np.array([r["p"] for r in prof]); o = np.argsort(pv); q = np.empty_like(pv); m_ = len(pv)
q[o] = np.minimum.accumulate((pv[o] * m_ / np.arange(1, m_ + 1))[::-1])[::-1]
for r, qq in zip(prof, q):
    r["q"] = float(min(qq, 1.0))
prof.sort(key=lambda r: -(r["w"] - r["a"]))
hist = []
for k, lb in enumerate(BLAB):
    hist.append({"bin": lb, "w": float(((bi == k) & wd_).sum() / wd_.sum()), "a": float(((bi == k) & ~wd_).sum() / (~wd_).sum()),
                 "nw": int(((bi == k) & wd_).sum()), "na": int(((bi == k) & ~wd_).sum())})
def two(k):
    x, y = PS[k][wd_], PS[k][~wd_]; x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    return {"w": float(x.mean()), "a": float(y.mean()), "p": max(float(stats.ttest_ind(x, y, equal_var=False).pvalue), 1e-300)}


withdrawn = {"n_w": int(wd_.sum()), "n_a": int((~wd_).sum()), "share": float(wd_.mean()),
             "areas": area_rows(lambda s: (lambda k, n: (*wilson(k, n), n))(int((wd_ & s).sum()), int(s.sum()))),
             "profile": prof, "hist": hist,
             "cmp": {k: two(k) for k in ["avg_rating", "rating_std", "n_reviews", "avg_confidence", "review_words", "author_response", "n_comments", "crowdedness"]}}
print("disagreement: overall spread %.3f, areas %.3f-%.3f; withdrawn %d (%.1f%%), areas %.1f%%-%.1f%%" % (
    g_all[0], disagree["areas"][-1]["v"], disagree["areas"][0]["v"], withdrawn["n_w"], 100 * withdrawn["share"],
    100 * withdrawn["areas"][-1]["v"], 100 * withdrawn["areas"][0]["v"]))

conf = {"data": dict(R["data"], snapshot="19 November 2026, 22:31 UTC"),
        "key": {"kappa": R["taxonomy"]["mean_kappa_q14_q32"], "r2": R["critique"]["rating_model_r2"], "n_reviews": R["critique"]["rating_model_n"],
                "faith1": float(EP.loc[EP.level == 1, "faithfulness"].iloc[0]), "nav": R["extras"]["navigation_llm_accuracy"],
                "icc": R["mixed_model"]["ICC"], "icc_p": R["mixed_model"]["p"]},
        "prevalence": sorted(prevalence, key=lambda x: (x["type"] != "weakness", -x["v"])), "tagagree": tagagree, "coef": coef,
        "raise": logit("raise_signal_logit.csv"), "withdraw": logit("withdrawal_logit.csv"),
        "eta2": [{"method": m, "K": int(k), "excess": float(e)} for m, k, e in zip(ETA.method, ETA.K, ETA.excess)],
        "judges": JA[["judge_a", "judge_b", "spearman"]].to_dict(orient="records"),
        "stages": [{"stage": k, "minutes": v["minutes"]} for k, v in SS.items()], "heatmap": heat,
        "disagree": disagree, "withdrawn": withdrawn}

extra = clean({"runs": [{"id": r, "name": NAME[r], "color": COL[r], "what": WHAT[r], "status": STATUS[r], "md5": md5[r]} for r in RUNS],
               "md5": md5, "status": STATUS, "maps": maps, "overlap": overlap, "headline": headline,
               "perlevel": PL.to_dict(orient="records"), "words": W.to_dict(orient="records"), "tests": TS.to_dict(orient="records"),
               "navdepth": navdepth, "conf": conf})
blobs["extra"] = gzb64(extra)

tpl = open(os.path.join(CMP, "new_viewer_template.html")).read()
tags_html = "\n".join(f'<script id="blob-{k}" type="application/octet-stream">{v}</script>' for k, v in blobs.items())
html = tpl.replace("__BLOBS__", tags_html)
out = p("results", "viewer", "new_roots_viewer.html")
open(out, "w").write(html)
print("wrote", out, f"{os.path.getsize(out) / 1e6:.1f} MB;", {k: f"{len(v) / 1e6:.1f} MB" for k, v in blobs.items()})
