"""Builds results/viewer/roots_viewer.html: the ROOTS atlas of ICLR 2027 in one self-contained file.

Inputs (all in this repository):
  viewer/data/atlas_level_aware.json.gz   tree, topic texts, colour measures and suggestions (stage s13 of the published run)
  results/results.json, results/tables/   numbers for the Conference insights dashboard
  src/atlas_template.html                 the atlas page (canvas tree, search, side panel, guide)
  viewer/dashboards.js                    the Conference insights dashboard
  results/decisions/iclr2027_decisions.csv  official ICLR 2027 decisions (OpenReview, 17 December 2026)
  results/forecast/                       the pre-registered acceptance forecast and its scores
  results/hype/hype_view.json             topic trends ICLR 2023-2027 for the Hype Trend tab (hype/hype.py)
Run from the repository root:  python viewer/make_viewer.py
"""
import base64, gzip, json, os, sys
import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.setdefault("PROJ", ROOT)
from treelib import Hier, level_partitions  # noqa: E402

PAPER = "https://waqi786.github.io/blossom-topic-compass/ROOTS_draft.pdf"   # link to the paper PDF (e.g. https://github.com/waqi786/roots/blob/main/paper/ROOT_DRAFT.pdf); empty = no paper button
DEMO = ""   # link to the demo video; empty = no demo video section
CODE = "https://github.com/waqi786/roots"   # code repository
FORM = "https://forms.gle/vZPGzwBqRpAu48iu5"   # questionnaire (Google Form); empty = no button
OUT = os.path.join(ROOT, "results", "viewer", "roots_viewer.html")
p = lambda *a: os.path.join(ROOT, *a)


def gzb64(o):
    return base64.b64encode(gzip.compress(json.dumps(o, separators=(",", ":"), allow_nan=False).encode(), 9, mtime=0)).decode()


def clean(x):
    if isinstance(x, float):
        return None if not np.isfinite(x) else x
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


# ================================================================== atlas data
A = json.loads(gzip.decompress(open(p("viewer", "data", "atlas_level_aware.json.gz"), "rb").read()))
N = A["meta"]["n_papers"]
# the viewer is about the conference and its topics: description-scoring measures are not shown
DROP = ["entail_min", "entail1", "entail2", "faithfulness", "dual_faithfulness", "desc_informativeness", "outsider_fit",
        "outsider_fit_cousin", "outsider_fit_random", "specificity_gap", "gap_random"]
for k in DROP:
    A["sc"].pop(k, None); A["meta"]["labels"].pop(k, None)
    if isinstance(A["meta"].get("reverse"), list) and k in A["meta"]["reverse"]:
        A["meta"]["reverse"].remove(k)
    if isinstance(A["meta"].get("reverse"), dict):
        A["meta"]["reverse"].pop(k, None)
A["meta"]["model"] = "ROOTS · MPNet (mean-centred)"
NKEYS = len(A["sc"])

# ================================================================== conference data
R = json.load(open(p("results", "results.json")))
T = lambda *a: pd.read_csv(p("results", "tables", *a))
NICE = {"related_work": "related work"}
nice = lambda c: ("praise: " + NICE.get(c[2:], c[2:]).replace("_", " ")) if c.startswith("s_") else NICE.get(c, c)
TA = T("taxonomy_agreement.csv")
prevalence = [{"name": nice(c) if t == "weakness" else nice("s_" + c.replace("s_", "")), "v": float(v), "type": t}
              for c, t, v in zip(TA.category, TA.type, TA.prevalence_q14_all)]
tags = set(TA.category)
CF = T("criticism_rating_model.csv")
coef = sorted([{"name": nice(t), "coef": c, "ci_lo": lo, "ci_hi": hi, "p": max(pv, 1e-300)} for t, c, lo, hi, pv in zip(CF.term, CF.coef, CF.ci_lo, CF.ci_hi, CF.p) if t in tags],
              key=lambda x: x["coef"])


def logit(f):
    d = T("insights", f); d = d[d.term.isin(tags)].sort_values("odds_ratio")
    return [{"name": nice(t), "odds_ratio": o, "ci_lo": lo, "ci_hi": hi, "p": max(pv, 1e-300)} for t, o, lo, hi, pv in zip(d.term, d.odds_ratio, d.ci_lo, d.ci_hi, d.p)]


# research areas at tree level 11 (20 areas), named with this run's own topic labels
z = np.load(p("results", "tree", "tree_main.npz")); H = Hier(int(z["N"]), z["left"], z["right"], z["level"])
assert int(z["N"]) == N and len(z["left"]) == len(A["par"])
LEVEL = 11; lab, anc = level_partitions(H)[LEVEL]; reps = np.unique(anc)
size = lambda v: int(A["np"][v]) if A["np"][v] else int((anc == v).sum())
PR = T("taxonomy", "node_critique_profiles.csv"); PR = PR[PR.level == LEVEL]
weak = ["novelty", "baselines", "generalization", "ablation", "significance", "theory", "benchmarks", "clarity", "efficiency", "reproducibility", "related_work"]
strong = ["s_novelty", "s_empirical", "s_significance", "s_theory", "s_clarity", "s_resource", "s_simplicity", "s_insight"]
cats = [c for c in weak + strong if c in set(PR.category)]
LF = np.log2(PR.pivot(index="cluster", columns="category", values="lift")[cats].clip(lower=1e-3))
Q = PR.pivot(index="cluster", columns="category", values="q")[cats]
order = LF[[c for c in weak if c in cats][:3]].mean(axis=1).sort_values(ascending=False).index
label = lambda v: A["label"][v].split(":")[0].strip()
heat = {"level": LEVEL, "cats": [nice(c) for c in cats], "n_weak": len([c for c in cats if c in weak]),
        "areas": [{"node": int(reps[k]), "label": label(int(reps[k])), "size": int((anc == reps[k]).sum())} for k in order],
        "lift": np.round(LF.loc[order].values, 3).tolist(), "q": Q.loc[order].values.tolist()}

# paper-level numbers (each paper's own values from the atlas)
PS = {k: np.array([np.nan if v is None else v for v in A["sc"][k][:N]], float) for k in A["sc"]}
wd_ = PS["withdrawn_rate"] == 1; std_ = PS["rating_std"]; rat_ = PS["avg_rating"]
assert int(wd_.sum()) == R["data"]["n_withdrawn"]


def mean_ci(x):
    x = x[np.isfinite(x)]; m = float(x.mean()); h = 1.96 * float(x.std(ddof=1)) / np.sqrt(len(x))
    return m, m - h, m + h, int(len(x))


def wilson(k, n):
    ph = k / n; zz = 1.96; c = (ph + zz * zz / (2 * n)) / (1 + zz * zz / n); h = zz * np.sqrt(ph * (1 - ph) / n + zz * zz / (4 * n * n)) / (1 + zz * zz / n)
    return float(ph), float(c - h), float(c + h)


def area_rows(fn):
    out = []
    for a in heat["areas"]:
        v = fn(anc == a["node"]); out.append(dict(a, v=v[0], lo=v[1], hi=v[2]))
    return sorted(out, key=lambda r: -r["v"])


g_all = mean_ci(std_)
SB = [(0, 0, "0 (all agree)"), (1e-9, 0.6, "up to 0.6"), (0.6 + 1e-9, 1.0, "0.6-1.0"), (1.0 + 1e-9, 1.5, "1.0-1.5"), (1.5 + 1e-9, 9, "over 1.5")]
spread_bins = [{"bin": lb, "v": float(((std_ >= a - 1e-12) & (std_ <= b + 1e-12)).mean()), "n": int(((std_ >= a - 1e-12) & (std_ <= b + 1e-12)).sum())} for a, b, lb in SB]
DM = T("insights", "disagreement_model.csv"); DM = DM[DM.term.str.startswith("split_")].copy(); DM["tag"] = DM.term.str[6:]
split = sorted([{"name": nice(t), "v": 0.25 * c, "lo": 0.25 * lo, "hi": 0.25 * hi, "p": max(pv, 1e-300)} for t, c, lo, hi, pv in zip(DM.tag, DM.coef, DM.ci_lo, DM.ci_hi, DM.p)],
               key=lambda x: -x["v"])
disagree = {"overall": {"v": g_all[0], "lo": g_all[1], "hi": g_all[2], "n": g_all[3]}, "agree_all": float((std_ == 0).mean()),
            "areas": area_rows(lambda s: mean_ci(std_[s])), "bins": spread_bins, "split": split, "r2": R.get("insights", {}).get("disagreement_r2")}

prof = []
for c in [c for c in PS if c.startswith("crit_") or c.startswith("praise_")]:
    x, y = PS[c][wd_], PS[c][~wd_]; x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    tag = c[5:] if c.startswith("crit_") else "s_" + c[7:]
    prof.append({"name": nice(tag), "type": "weakness" if c.startswith("crit_") else "strength", "w": float(x.mean()), "a": float(y.mean()),
                 "p": max(float(stats.ttest_ind(x, y, equal_var=False).pvalue), 1e-300)})
pv = np.array([r["p"] for r in prof]); o = np.argsort(pv); q = np.empty_like(pv); m_ = len(pv)
q[o] = np.minimum.accumulate((pv[o] * m_ / np.arange(1, m_ + 1))[::-1])[::-1]
for r, qq in zip(prof, q):
    r["q"] = float(min(qq, 1.0))
prof.sort(key=lambda r: -(r["w"] - r["a"]))
BINS = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.01]; BLAB = ["1-1.5", "1.5-2", "2-2.5", "2.5-3", "3-3.5", "3.5-4"]; bi = np.digitize(rat_, BINS) - 1
hist = [{"bin": lb, "w": float(((bi == k) & wd_).sum() / wd_.sum()), "a": float(((bi == k) & ~wd_).sum() / (~wd_).sum()),
         "nw": int(((bi == k) & wd_).sum()), "na": int(((bi == k) & ~wd_).sum())} for k, lb in enumerate(BLAB)]


def two(k):
    x, y = PS[k][wd_], PS[k][~wd_]; x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    return {"w": float(x.mean()), "a": float(y.mean()), "p": max(float(stats.ttest_ind(x, y, equal_var=False).pvalue), 1e-300)}


withdrawn = {"n_w": int(wd_.sum()), "n_a": int((~wd_).sum()), "share": float(wd_.mean()),
             "areas": area_rows(lambda s: (lambda k, n: (*wilson(k, n), n))(int((wd_ & s).sum()), int(s.sum()))), "profile": prof, "hist": hist,
             "cmp": {k: two(k) for k in ["avg_rating", "rating_std", "n_reviews", "avg_confidence", "review_words", "author_response", "n_comments", "crowdedness"]}}

# ================================================================== acceptance decisions (OpenReview, 17 December 2026)
DEC = pd.read_csv(p("results", "decisions", "iclr2027_decisions.csv"))
ids = A["cmp"]["ids"]; assert len(ids) == N
dmap = dict(zip(DEC.forum, DEC.decision)); dec_ = np.array([dmap.get(f, "missing") for f in ids])
acc_ = dec_ == "accept"; rej_ = dec_ == "reject"; dd_ = acc_ | rej_
yv = np.where(acc_, 1.0, np.where(rej_, 0.0, np.nan))
# colour measure: share of decided papers (accept or reject) that were accepted, for every topic
par = np.array(A["par"]); sm = np.zeros(len(par)); ct = np.zeros(len(par))
for i in np.where(dd_)[0]:
    v = int(i)
    while v != -1:
        sm[v] += yv[i]; ct[v] += 1; v = int(par[v])
acc_node = [None if ct[v] == 0 else round(float(sm[v] / ct[v]), 4) for v in range(len(par))]
new_sc = {}
for k, v in A["sc"].items():
    new_sc[k] = v
    if k == "avg_rating":
        new_sc["accepted"] = acc_node
A["sc"] = new_sc; A["meta"]["labels"]["accepted"] = "Accepted share"; NKEYS = len(A["sc"])

def prof_two(ga, gb):
    out = []
    for c in [c for c in PS if c.startswith("crit_") or c.startswith("praise_")]:
        x, y = PS[c][ga], PS[c][gb]; x, y = x[np.isfinite(x)], y[np.isfinite(y)]
        tag = c[5:] if c.startswith("crit_") else "s_" + c[7:]
        out.append({"name": nice(tag), "type": "weakness" if c.startswith("crit_") else "strength", "w": float(x.mean()), "a": float(y.mean()),
                    "p": max(float(stats.ttest_ind(x, y, equal_var=False).pvalue), 1e-300)})
    pv = np.array([r["p"] for r in out]); o = np.argsort(pv); q = np.empty_like(pv); m_ = len(pv)
    q[o] = np.minimum.accumulate((pv[o] * m_ / np.arange(1, m_ + 1))[::-1])[::-1]
    for r, qq in zip(out, q):
        r["q"] = float(min(qq, 1.0))
    return sorted(out, key=lambda r: -(r["w"] - r["a"]))


arate = float(acc_.sum() / dd_.sum())
rbins = [{"bin": lb, **dict(zip(["v", "lo", "hi"], wilson(int(((bi == k) & acc_).sum()), max(int(((bi == k) & dd_).sum()), 1)))), "n": int(((bi == k) & dd_).sum())}
         for k, lb in enumerate(BLAB)]
ACC_BINS = [(1.0, 2.0), (2.0, 2.5), (2.5, 2.75), (2.75, 3.0), (3.0, 3.25), (3.25, 3.5), (3.5, 4.01)]
fine = []
for a, b in ACC_BINS:
    s_ = dd_ & (rat_ >= a) & (rat_ < b); k_ = int((s_ & acc_).sum()); n_ = int(s_.sum())
    if n_:
        v, lo, hi = wilson(k_, n_); fine.append({"bin": f"{a:g}-{min(b, 4):g}", "v": v, "lo": lo, "hi": hi, "n": n_})
def grp(mask, name):
    k_, n_ = int((mask & acc_).sum()), int((mask & dd_).sum()); v, lo, hi = wilson(k_, n_)
    return {"name": name, "v": v, "lo": lo, "hi": hi, "n": n_}
rebut = [grp(PS["author_response"] == 0, "No author response"), grp(PS["author_response"] == 1, "Authors responded"),
         grp((PS["author_response"] == 1) & (PS["raise_signal"] == 0), "Responded, no reviewer raised"), grp(PS["raise_signal"] == 1, "A reviewer said they raise the score")]
FC = pd.read_csv(p("results", "forecast", "iclr2027_acceptance_forecast.csv"))
FS = json.load(open(p("results", "forecast", "forecast_summary.json")))
m3 = [r for r in FS["scores"] if r["model"] == "M3_tree_calibrated"][0]
J = FC.merge(DEC[["forum", "decision"]], on="forum"); J = J[J.decision.isin(["accept", "reject"])]
yy = (J.decision == "accept").values.astype(int); ss = J["M3_tree_calibrated"].values
o = np.argsort(-ss, kind="stable"); tp = np.cumsum(yy[o]) / yy.sum(); fp = np.cumsum(1 - yy[o]) / (1 - yy).sum()
pick = np.unique(np.linspace(0, len(o) - 1, 120).astype(int))
pk = J["M3_tree_calibrated_predict_accept"].values
cm = {"tp": int(((pk == 1) & (yy == 1)).sum()), "fp": int(((pk == 1) & (yy == 0)).sum()), "fn": int(((pk == 0) & (yy == 1)).sum()), "tn": int(((pk == 0) & (yy == 0)).sum())}
accept = {"n_acc": int(acc_.sum()), "n_rej": int(rej_.sum()), "n_wd": int((dec_ == "withdrawn").sum()), "n_desk": int((dec_ == "desk_reject").sum()),
          "rate": arate, "date": "17 December 2026",
          "areas": area_rows(lambda s: (lambda k, n: (*wilson(k, n), n))(int((acc_ & s).sum()), max(int((dd_ & s).sum()), 1))),
          "bins": fine, "profile": prof_two(acc_, rej_), "rebut": rebut,
          "rating": {"a": float(np.nanmean(rat_[acc_])), "r": float(np.nanmean(rat_[rej_]))},
          "forecast": {"auc": m3["auc"], "lo": m3["auc_ci_lo"], "hi": m3["auc_ci_hi"], "acc": m3["accuracy"], "prec": m3["precision"], "rec": m3["recall"], "f1": m3["f1"],
                       "n": int(len(J)), "sha": FS["sha256"], "match": bool(FS["matches_published"]), "cm": cm,
                       "roc": [[round(float(fp[i]), 4), round(float(tp[i]), 4)] for i in pick]}}
for r in accept["areas"]:
    r["size"] = int((dd_ & (anc == r["node"])).sum())
print(f"accept {accept['n_acc']} reject {accept['n_rej']} rate {arate:.3f}; areas {accept['areas'][-1]['v']:.3f}-{accept['areas'][0]['v']:.3f}; forecast AUC {m3['auc']:.4f}")

conf = {"data": dict(R["data"], snapshot="19 November 2026, 22:31 UTC"),
        "key": {"r2": R["critique"]["rating_model_r2"], "n_reviews": R["critique"]["rating_model_n"], "icc": R["mixed_model"]["ICC"], "icc_p": R["mixed_model"]["p"]},
        "prevalence": sorted(prevalence, key=lambda x: (x["type"] != "weakness", -x["v"])), "coef": coef,
        "discussion": {k: R["discussion"][k] for k in ["share_with_author_response", "share_with_reviewer_reply", "share_with_raise_signal", "share_with_keep_signal", "edited_reviews_share"]},
        "raise": logit("raise_signal_logit.csv"), "withdraw": logit("withdrawal_logit.csv"), "heatmap": heat, "disagree": disagree, "withdrawn": withdrawn, "accept": accept}
extra = clean({"conf": conf})
HYPE = p("results", "hype", "hype_view.json")
if os.path.exists(HYPE):
    extra["hype"] = clean(json.load(open(HYPE)))
print(f"measures {NKEYS}; disagreement areas {disagree['areas'][-1]['v']:.3f}-{disagree['areas'][0]['v']:.3f}; withdrawn {100 * withdrawn['share']:.1f}%")

# ================================================================== page
t = open(p("src", "atlas_template.html")).read()
t = t.replace("__NNODES__", "81,535").replace("__NPAPERS__", "40,768")


def rep(old, new, count=1):
    global t
    n = t.count(old)
    assert n == count, (n, old[:90])
    t = t.replace(old, new)


rep("<title>ROOTS - ICLR 2027 Research Atlas</title>", "<title>ROOTS - ICLR 2027</title>")
rep('<small id="sub">ICLR 2027 Research Atlas</small>', '<small id="sub">ICLR 2027</small>')
rep("How to use ROOTS, the ICLR 2027 Research Atlas</h2>", "How to use ROOTS for ICLR 2027</h2>")
rep("Could not load the atlas (", "Could not load ROOTS (")
DOC_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/></svg>'
PLAY_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l6-3.5z" fill="currentColor"/></svg>'
PAPER_A = lambda cls: (f'<a class="{cls}" href="{PAPER}" target="_blank" rel="noopener noreferrer" title="The ROOTS paper (draft): how the method works">{DOC_ICON}Read the ROOTS Paper</a>' if PAPER else "")
CODE_ICON = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.02a9.6 9.6 0 0 1 5 0c1.91-1.29 2.75-1.02 2.75-1.02.55 1.38.2 2.4.1 2.65.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.69-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2z"/></svg>'
FORM_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/></svg>'
CODE_A = lambda cls: (f'<a class="{cls}" href="{CODE}" target="_blank" rel="noopener noreferrer" title="The ROOTS code on GitHub">{CODE_ICON}Code</a>' if CODE else "")
FORM_A = lambda cls: (f'<a class="{cls}" href="{FORM}" target="_blank" rel="noopener noreferrer" title="Help us improve ROOTS: a short questionnaire, 2-3 minutes">{FORM_ICON}Share feedback (2 min)</a>' if FORM else "")
DEMO_SEC = (f'<h3>Demo video</h3><p>A short video that walks through ROOTS.</p><div class="glinks"><a class="rb primary" href="{DEMO}" target="_blank" rel="noopener noreferrer">{PLAY_ICON}Watch the demo video</a></div>' if DEMO else "")
old_bar = t[t.index('<nav id="resbar"'):t.index("</nav>") + 6]
t = t.replace(old_bar, f'''<nav id="resbar" aria-label="Guide, paper and dashboard">
  <button type="button" class="rb primary" id="guideBtn" data-guide title="How to use this tool"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h.01"/></svg>How to use</button>
  {PAPER_A("rb hot paper")}
  {CODE_A("rb hot")}
  {FORM_A("rb primary")}
  <button type="button" class="rb hot" data-dash="conf" title="What the whole conference looks like: criticism, ratings, rebuttal, disagreement, acceptance decisions, withdrawals"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>Conference insights</button>
  <button type="button" class="rb hot" data-dash="conf" data-dtab="hype" title="Which ICLR topics are growing or fading, 2023 to 2027, and how that relates to review scores"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 17 9 11 13 15 21 7"/><polyline points="15 7 21 7 21 13"/></svg>Hype Trend</button>
  </nav>''')
rep('<div class="glinks"><a class="rb primary paper" href="__PAPER_URL__" target="_blank" rel="noopener noreferrer">Read the ROOTS paper (draft)</a></div>',
    f'<div class="glinks">{PAPER_A("rb primary paper")}{CODE_A("rb primary")}{FORM_A("rb primary")}<button type="button" class="rb primary" data-dash="conf">Open Conference insights</button></div>'
    f'{DEMO_SEC}')
rep('+ `<a class="rb paper" href="__PAPER_URL__" target="_blank" rel="noopener noreferrer">Read the ROOTS paper</a></div></div>`;',
    f'+ `{PAPER_A("rb paper")}{CODE_A("rb")}{FORM_A("rb")}<button type="button" class="rb" data-dash="conf">Conference insights</button></div></div>`;')
rep("review scores, withdrawals, rebuttal activity, description quality, or how often reviewers raise each kind of criticism or praise.",
    "review scores, acceptance decisions, withdrawals, rebuttal activity, reviewer disagreement, or how often reviewers raise each kind of criticism or praise.")
rep("review scores, withdrawals, rebuttal activity, description quality or any criticism and praise category.",
    "review scores, acceptance decisions, withdrawals, rebuttal activity, reviewer disagreement or any criticism and praise category.")
rep("<h3>Suggestions</h3>", """<h3>Conference insights</h3>
      <ul>
        <li>Press <b>Conference insights</b> for the whole conference at once: what reviewers criticise and praise, which criticism costs rating points, which criticism the rebuttal can fix, where reviewers disagree, which areas and papers were accepted (and how well the pre-registered forecast did), how withdrawn papers differ, and a critique heatmap of the research areas. Click an area name there to open it on the tree.</li>
        <li>Press <b>Hype Trend</b> to see which topics grew or shrank from ICLR 2023 to ICLR 2027, each topic's growth score, and whether fast-growing topics get lower review scores. Type a topic or a paper title to see its trend. A link ending in <b>?paper=</b> plus an OpenReview id opens the trend of that paper's topic.</li>
      </ul>
      <h3>Suggestions</h3>""")
assert "__PAPER_URL__" not in t
# suggestion cards: show the match without the low-match label
rep('${weak ? \'<span class="tag w">weak match</span>\' : ""}', "")
rep('${best[5] ? " The text match is weak, so treat it as a loose suggestion." : ""}', "")
# Insights tab: no description-scoring section; keep the numbering continuous
a = t.index('  const dq = [["entail_min", "Entailed by both children"]'); b = t.index('  if (!p) h += insSec(7, "Sub-topics: rating against size")')
t = t[:a] + t[b:]
rep('if (!p) h += insSec(7, "Sub-topics: rating against size")', 'if (!p) h += insSec(6, "Sub-topics: rating against size")')
rep('h += insSec(p ? 7 : 8, "Tree context")', 'h += insSec(p ? 6 : 7, "Tree context")')
rep('rangeStrip("calibrated_rating", "Calibrated rating", i)', 'rangeStrip("calibrated_rating", "Calibrated rating", i) + rangeStrip("accepted", "Accepted share", i)')
rep('$("sub").textContent = `${M.n_papers.toLocaleString()} papers · 51 metrics`;', '$("sub").textContent = `${M.n_papers.toLocaleString()} papers · ${KEYS.length} measures`;')


# search: the result list was clipped by the header (overflow hidden); show it as a floating list under the box, papers first, with match counts
a = t.index("function runSearch() {"); b = t.index("function chooseHit(k)")
t = t[:a] + r"""function runSearch() {
  const v = q.value.trim().toLowerCase();
  if (!v) { hits.style.display = "none"; return; }
  const idm = v.match(/^#?(\d+)$/); const res = [];
  if (idm && idIndex.has(idm[1])) res.push(idIndex.get(idm[1]));
  const pL = [], pT = [], tL = [], tT = []; let nP = 0, nT = 0;
  for (let i = 0; i < N; i++) {
    if (res.includes(i)) continue;
    const inL = D.label[i].toLowerCase().includes(v), inT = !inL && lowerTxt[i].includes(v);
    if (!inL && !inT) continue;
    if (isPaper(i)) { nP++; (inL ? pL : pT).length < 60 && (inL ? pL : pT).push(i); } else { nT++; (inL ? tL : tT).length < 30 && (inL ? tL : tT).push(i); }
  }
  hitList = res.concat(pL, pT).slice(0, 60).concat(tL, tT).slice(0, 80); hitOn = 0;
  const re = new RegExp(v.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "ig");
  const head = `<div class="hits-head">${nP.toLocaleString()} paper${nP === 1 ? "" : "s"} &middot; ${nT.toLocaleString()} topic${nT === 1 ? "" : "s"} match${nP > 60 ? " &middot; first 60 papers shown" : ""}</div>`;
  hits.innerHTML = hitList.length ? head + hitList.map((i, k) => `<div class="hit ${k === 0 ? "on" : ""}" data-k="${k}"><span class="kind ${isPaper(i) ? "paper" : "topic"}">${isPaper(i) ? "Paper" : "Topic"}</span>`
    + `<span class="t">${esc(D.label[i]).replace(re, m => `<mark>${m}</mark>`)}${paperUrl(i) ? ` <a class="plink2" href="${esc(paperUrl(i))}" target="_blank" rel="noopener noreferrer" title="Open the original paper (OpenReview)">&#8599;</a>` : ""}</span><span class="sc">${f3(valOf(i, M.score_field))}</span></div>`).join("")
    : `<div class="hits-empty">No paper or topic matches “${esc(q.value)}”</div>`;
  const r = q.getBoundingClientRect(), w = Math.min(Math.max(r.width, 440), innerWidth - 16);
  hits.style.top = (r.bottom + 6) + "px"; hits.style.left = Math.max(8, Math.min(r.left, innerWidth - w - 8)) + "px"; hits.style.width = w + "px";
  hits.style.display = "block";
}
addEventListener("resize", () => { if (hits.style.display === "block") runSearch(); });
""" + t[b:]
rep("<h3>Suggestions</h3>", "<h3>Suggestions</h3>")

# dashboard dialog, extra data and the hook the dashboard uses to open a topic
DASH = '''<div id="dash" role="dialog" aria-modal="true" aria-labelledby="dtitle" aria-hidden="true">
  <div class="dbox">
    <div class="dhead"><div class="dlogo"></div><h2 id="dtitle">Conference insights</h2>
      <button type="button" class="iconbtn" data-dclose title="Close (Esc)" aria-label="Close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
    <div class="dtabs" id="dtabs"></div>
    <div class="dbody" id="dbody"></div>
  </div>
</div>
<div id="dtip"></div>
'''
rep('<script id="atlas-data" type="application/octet-stream">__DATA__</script>',
    DASH + '<script id="atlas-data" type="application/octet-stream">__DATA__</script>\n<script id="extra-data" type="application/octet-stream">__EXTRA__</script>')
rep("    DATA = JSON.parse(txt); window.CMP = DATA.cmp || {}; delete DATA.cmp;",
    """    DATA = JSON.parse(txt); window.CMP = DATA.cmp || {}; delete DATA.cmp;
    try {
      const eb = document.getElementById("extra-data").textContent.trim();
      const er = await (await fetch("data:application/octet-stream;base64," + eb)).blob();
      window.EXTRA = JSON.parse(await new Response(er.stream().pipeThrough(new DecompressionStream("gzip"))).text());
      document.getElementById("extra-data").textContent = "";
    } catch (e) { window.EXTRA = null; }""")
rep("""function renderDetails(i) {
  const path = []; for (let v = par[i]; v >= 0; v = par[v]) path.unshift(v);
  let h = "";""", """function renderDetails(i) {
  const path = []; for (let v = par[i]; v >= 0; v = par[v]) path.unshift(v);
  let h = window.ROOTS_TREND ? window.ROOTS_TREND(i, isPaper(i) ? par[i] : i) : "";\n  if (!isPaper(i) && window.ROOTS_SUBFLOW) h += window.ROOTS_SUBFLOW(i);""")
rep("""    + (!p ? `<div class="plinks"><button type="button" class="pbtn" data-t="det" data-scroll="papers">Papers in this topic (${D.np[i]}) &#8595;</button></div>` : "")""",
    """    + `<div class="plinks">${!p ? `<button type="button" class="pbtn" data-t="det" data-scroll="papers">Papers in this topic (${D.np[i]}) &#8595;</button>` : ""}${window.ROOTS_TREND ? `<button type="button" class="pbtn" data-t="det" data-scroll="trend">${p ? "Topic trend 2023-2027" : "Five-year trend"} &#8595;</button>` : ""}</div>`""")
rep("""if (b.dataset.scroll) { const el = $("papersList"),""", """if (b.dataset.scroll) { const el = $(b.dataset.scroll === "trend" ? "trendSec" : "papersList"),""")
rep("/* ======================= search ======================= */", "window.ROOTS_SELECT = id => { select(+id, {frame: true}); };\n/* ======================= search ======================= */")

HYCSS = r'''
/* ================= Hype Trend tab ================= */
.hybar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:14px;position:relative;z-index:30}
.hyseg{display:flex;border:1px solid var(--line2);border-radius:10px;overflow:hidden;flex:none}
.hyseg button{border:0;border-right:1px solid var(--line2);background:var(--panel);color:var(--muted);padding:7px 11px;font-weight:650;cursor:pointer;font-size:12.5px;font-family:inherit}
.hyseg button:last-child{border-right:0}
.hyseg button.on{background:var(--accent);color:#fff}
.hyseg button span{opacity:.8;font-weight:500;margin-left:2px}
.hysearch{position:relative;z-index:30;flex:1 1 260px;min-width:0}
#hyq{width:100%;box-sizing:border-box;border:1px solid var(--line2);background:var(--soft);color:var(--text);border-radius:10px;padding:8px 12px;font:inherit;font-size:13.5px;outline:none}
#hyq:focus{border-color:var(--accent)}
#hyhits{display:none;position:absolute;left:0;right:0;top:calc(100% + 4px);z-index:40;background:var(--panel);border:1px solid var(--line2);border-radius:10px;box-shadow:var(--shadow);max-height:320px;overflow:auto}
.hyhit{padding:8px 12px;cursor:pointer;font-size:13px;border-bottom:1px solid var(--line);display:flex;gap:8px;align-items:baseline;line-height:1.35}
.hyhit:last-child{border-bottom:0}
.hyhit:hover{background:var(--soft2)} .hyhit.none{cursor:default;color:var(--muted)}
.hyhit .kind{font-size:10px;font-weight:800;text-transform:uppercase;padding:1px 6px;border-radius:6px;flex:none;letter-spacing:.3px}
.hyhit .kind.topic{background:var(--accent-soft);color:var(--accent)} .hyhit .kind.paper{background:var(--rel-soft);color:var(--rel)}
.tpill{display:inline-block;font-size:10.5px;font-weight:800;padding:1px 8px;border-radius:99px;color:#fff;background:var(--tc);vertical-align:middle;border:1px solid #000;letter-spacing:.2px}
table.dt.hyt{min-width:0;width:100%}
.hyt td{vertical-align:middle} .hyt tr[data-hyk]{cursor:pointer} .hyt tr[data-hyk]:hover td{background:var(--soft2)} .hyt tr.on td{background:var(--accent-soft)}
.hyt td.l{font-weight:600;line-height:1.35}
.hysub{margin-top:4px;font-size:11.5px;color:var(--muted);font-weight:500}
.spk{display:block}
.dcard.hyfocus{border:2px solid var(--tc);margin-bottom:16px}
.hyfocus h4{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.hypaper{font-size:12.5px;color:var(--muted);margin-bottom:8px;line-height:1.4}
.hyrow{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:8px 0 6px}
.hystat{background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:9px 12px}
.hystat .k{font-size:10.5px;text-transform:uppercase;letter-spacing:.4px;color:var(--muted);font-weight:700}
.hystat .v{font-size:20px;font-weight:800;margin:2px 0} .hystat .v small{font-size:12px;font-weight:600;color:var(--muted)}
.hystat .s{font-size:11.5px;color:var(--muted)}
.hyact{margin-top:8px}
.hychart{max-width:640px}
.hyseg.hysx{display:flex;width:fit-content;margin:8px 0 2px}
.trendbox{margin:4px 0 6px}
.tchips{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:2px 0 6px}
.tchip{font-size:12px;color:var(--muted);border:1px solid var(--line2);border-radius:99px;padding:2px 10px}
.frail{display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin:0 0 10px}.fstop{border:1.5px solid #000;border-radius:999px;padding:3px 10px;font:600 12px inherit;background:var(--panel,#fff);color:inherit;cursor:pointer}.fstop.on{background:#2f6fdf;color:#fff}.fsep{opacity:.6}.fctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}.flab{font-size:12px;opacity:.75}.fctl .hyseg{margin:0}.tflow{float:right;font-size:12px;font-weight:700;color:#2f6fdf;text-decoration:underline;margin:0 0 4px 8px}.slegs{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:10px;font-size:12.5px}
.sleg{display:inline-flex;align-items:center;gap:6px;cursor:pointer;line-height:1.3}
.sleg:hover{text-decoration:underline}
.sleg svg{flex:none;width:14px!important;height:14px!important;display:inline-block}
table.dt.hyt th{position:static}
.hykpis{margin-top:2px}
@media (max-width:640px){ .hykpis{grid-template-columns:1fr 1fr} .hykpis .kpi{padding:9px 10px} .hykpis .kpi .v{font-size:17px} .hyseg{width:100%} .hyseg button{flex:1;padding:7px 4px;font-size:12px} .spk{width:66px} .hyt th,.hyt td{padding:6px 5px} .hystat .v{font-size:17px} }
'''
CSS = r'''
/* ================= Conference insights dashboard and header fit ================= */
.rb.hot{border-color:var(--accent);color:var(--accent)}
.rb.soon{opacity:.75;cursor:default;border-style:dashed}
#dash{position:fixed;inset:0;z-index:210;display:none;align-items:center;justify-content:center;background:rgba(15,23,42,.58);padding:14px;backdrop-filter:blur(3px)}
#dash.on{display:flex}
.dbox{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);width:100%;max-width:1180px;height:min(900px,calc(100dvh - 28px));display:flex;flex-direction:column;overflow:hidden}
.dhead{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid var(--line);background:linear-gradient(90deg,var(--accent-soft),transparent)}
.dlogo{width:26px;height:26px;border-radius:8px;background:conic-gradient(from 200deg,#1f5fbf,#e89a1c,#0f6b38,#1f5fbf)}
.dhead h2{margin:0;font-size:17px;font-weight:800;letter-spacing:-.2px;flex:1}
.dtabs{display:flex;gap:4px;padding:6px 14px 0;border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none;flex:none}
.dtabs::-webkit-scrollbar{display:none}
.dtabs button{border:0;background:none;padding:9px 13px 10px;font-weight:650;font-size:13px;color:var(--muted);cursor:pointer;border-bottom:2.5px solid transparent;white-space:nowrap}
.dtabs button.on{color:var(--accent);border-bottom-color:var(--accent)}
.dbody{overflow:auto;padding:16px 18px 26px;min-height:0;flex:1}
.dbody>*{animation:fadeUp .3s ease both}
.dlead{font-size:13.5px;color:var(--muted);margin:0 0 14px;line-height:1.55;max-width:900px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:16px}
.kpi{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:var(--soft);position:relative;overflow:hidden}
.kpi::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--kc,var(--accent))}
.kpi .k{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.6px;color:var(--muted)}
.kpi .v{font:800 24px var(--mono);letter-spacing:-.5px;margin:4px 0 2px}
.kpi .s{font-size:12px;color:var(--muted);line-height:1.4}
.dgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,470px),1fr));gap:14px}
.dcard{border:1px solid var(--line);border-radius:14px;padding:12px 14px 10px;background:var(--panel);min-width:0}
.dcard.wide{grid-column:1/-1}
.dgrid.one{grid-template-columns:minmax(0,780px)}
.dcard h4{margin:0 0 2px;font-size:13.5px;font-weight:750}
.dcard .sub{font-size:12px;color:var(--muted);margin-bottom:6px;line-height:1.45}
.dcard svg{width:100%;height:auto;display:block}
.dleg{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;margin:4px 0 0}
.dleg span{display:flex;align-items:center;gap:6px}
.dleg i{width:12px;height:12px;border-radius:3px;border:1.5px solid #000}
.tblwrap{overflow:auto;border:1px solid var(--line);border-radius:12px;max-height:62vh}
table.dt{border-collapse:collapse;width:100%;font-size:12.8px;min-width:720px}
table.dt th{position:sticky;top:0;background:var(--soft2);text-align:left;padding:8px 10px;font-size:11.5px;text-transform:uppercase;letter-spacing:.4px;color:var(--muted);z-index:1;border-bottom:1px solid var(--line2)}
table.dt td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}
table.dt td.n{text-align:right;font-family:var(--mono);white-space:nowrap}
.tsrc{font-size:11px;color:var(--dim);font-family:var(--mono)}
.note{border-left:4px solid var(--base);background:var(--base-soft);border-radius:0 12px 12px 0;padding:10px 14px;margin:10px 0;font-size:13px;line-height:1.55}
.note.bad{border-left-color:var(--down);background:var(--down-soft)}
.note b{font-variant-numeric:tabular-nums}
.hm{overflow:auto}
.hm table{border-collapse:separate;border-spacing:2px;font-size:11.5px}
.hm td.c{width:30px;height:24px;border-radius:4px;text-align:center;font-weight:800;cursor:default;font-size:10px}
.hm td.l{white-space:nowrap;padding-right:8px;font-weight:600;cursor:pointer;color:var(--text)}
.hm td.l:hover{color:var(--accent);text-decoration:underline}
.hm th{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:650;font-size:11px;padding:4px 0;color:var(--muted);height:110px;text-align:left}
.hm td.sep{border-left:3px solid var(--text)}
.hm th.sep{border-right:3px solid var(--text)}
#dtip{position:fixed;z-index:400;pointer-events:none;background:#0f172a;color:#fff;font-size:12px;line-height:1.5;padding:8px 10px;border-radius:9px;opacity:0;transition:opacity .12s;max-width:340px;box-shadow:var(--shadow)}
.pill2{display:inline-block;font-size:11px;font-weight:700;border-radius:99px;padding:1px 8px;background:var(--soft2);color:var(--muted)}
table.atab{min-width:560px}
table.atab td{vertical-align:middle}
table.atab td.l{font-weight:600;cursor:pointer;line-height:1.35}
table.atab td.l:hover{color:var(--accent);text-decoration:underline}
table.atab td.bc{width:34%;min-width:170px}
.ab{position:relative;height:20px;border-radius:6px;background:var(--soft)}
.ab .ci{position:absolute;top:9px;height:2.5px;background:var(--text);border-radius:2px}
.ab .pt{position:absolute;top:3px;width:14px;height:14px;margin-left:-7px;border-radius:50%;border:1.5px solid #000}
.ab .ref{position:absolute;top:-2px;bottom:-2px;border-left:2px dashed var(--text)}
.dif.up{color:var(--down);font-weight:800} .dif.dn{color:var(--up);font-weight:800}
@media (max-width:640px){table.atab{min-width:0;font-size:12px} table.atab th:nth-child(2),table.atab td:nth-child(2){display:none} table.atab th,table.atab td{padding:6px 5px} table.atab td.bc{min-width:84px;width:30%} table.atab th{font-size:10px;letter-spacing:.2px}}
@media (max-width:760px){ .dbox{height:calc(100dvh - 10px);border-radius:14px} #dash{padding:5px} .dbody{padding:12px 12px 22px} .kpi .v{font-size:20px} }
@media (orientation:portrait) and (max-width:1024px){ header{grid-template-columns:auto minmax(0,1fr)} .search{grid-column:1/-1;order:0} }
@media (max-width:760px) and (orientation:landscape){ #app{grid-template-rows:auto auto minmax(0,1fr)} }
header{min-width:0;overflow:hidden}
#hits{position:fixed!important;top:60px;left:0;z-index:320;max-height:min(70vh,600px);overflow:auto}
.hits-head{position:sticky;top:0;z-index:1;background:var(--soft2);padding:8px 12px;font-size:12px;font-weight:700;color:var(--muted);border-bottom:1px solid var(--line)}
.tools{flex:0 1 auto;min-width:0;overflow-x:auto;overflow-y:hidden;scrollbar-width:none}
.tools::-webkit-scrollbar{display:none}
.tools>*{flex:none}
.search{min-width:150px}
@media (min-width:861px){ .search{flex:1 1 clamp(170px,18vw,300px);max-width:300px;min-width:150px} #metric{width:clamp(150px,15vw,280px);max-width:280px} }
@media (max-width:1350px){ .field span{display:none} .resetbtn{padding:0 10px} .seg button{padding:5px 8px} }
@media (max-width:1180px){ #metric{width:clamp(130px,14vw,200px)} }
@media (max-width:760px){ #resbar{flex-wrap:wrap!important;overflow-x:visible;row-gap:6px} #resbar .rb{font-size:12.5px} }
'''
rep("</style>\n</head>", CSS + HYCSS + "</style>\n</head>")
rep("</body>\n</html>", "<script>\n" + open(p("viewer", "dashboards.js")).read() + "\n</script>\n</body>\n</html>")

html = t.replace("__DATA__", gzb64(A)).replace("__EXTRA__", gzb64(extra))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(html)
print("wrote", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
