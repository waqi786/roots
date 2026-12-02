"""Stage 6: critique and praise taxonomy for every review.

All reviews are tagged by the 14B model (11 weakness + 8 strength categories in one call). A random validation subset is
tagged independently by the 32B judge, a different model family (phi-4) and a 7B model; agreement (Cohen's kappa)
is reported per category.
"""
import os, re
import numpy as np
import pandas as pd
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, res_update, rnd
from llm import LLM, SM, msgs

WEAK = [("baselines", "missing or weak comparisons with baselines or prior methods"),
        ("ablation", "missing ablation studies or analysis of individual components"),
        ("benchmarks", "small, synthetic, few or limited datasets and benchmarks"),
        ("novelty", "limited novelty or unclear contribution over prior work"),
        ("theory", "missing, weak, incorrect or unclear theory, assumptions or proofs"),
        ("clarity", "unclear writing, notation, figures or presentation"),
        ("reproducibility", "missing implementation details, hyperparameters or code"),
        ("efficiency", "computational cost, scalability or efficiency concerns"),
        ("generalization", "doubts that results generalize beyond the tested settings"),
        ("significance", "limited practical significance, motivation or impact"),
        ("related_work", "missing or incomplete discussion of related work")]
STRONG = [("s_empirical", "strong or extensive empirical results"),
          ("s_novelty", "novel idea or original contribution"),
          ("s_theory", "solid theory or analysis"),
          ("s_clarity", "clear writing and presentation"),
          ("s_significance", "important problem or practical impact"),
          ("s_simplicity", "simple, general or efficient method"),
          ("s_resource", "useful dataset, benchmark, code or resource"),
          ("s_insight", "interesting insights or thorough analysis")]
WCATS = [c for c, _ in WEAK]
SCATS = [c for c, _ in STRONG]
ALL = WCATS + SCATS
SYS = ("You are an experienced area chair at a machine learning conference. You classify reviewer comments precisely and "
       "conservatively: mark a category only if the reviewer clearly raises it.")
MENU = ("Weakness categories:\n" + "\n".join(f"{i + 1}. {d}" for i, (_, d) in enumerate(WEAK)) +
        "\n\nStrength categories:\n" + "\n".join(f"{i + 1}. {d}" for i, (_, d) in enumerate(STRONG)))


def clipc(t, n=2000):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."


def prompt(w, s):
    return msgs(SYS, f"Reviewer's weaknesses section:\n{clipc(w) or '(empty)'}\n\nReviewer's strengths section:\n{clipc(s) or '(empty)'}\n\n{MENU}\n\n"
                     f"Answer in exactly two lines:\nW: <numbers of the weakness categories clearly raised, separated by commas, or 0>\n"
                     f"S: <numbers of the strength categories clearly praised, separated by commas, or 0>")


def parse(o):
    t = (o[0] if o else "") or ""
    wv = np.zeros(len(WEAK), dtype=np.int8); sv = np.zeros(len(STRONG), dtype=np.int8)
    mw = re.search(r"W\s*:\s*([0-9 ,;and]*)", t, re.I); ms = re.search(r"S\s*:\s*([0-9 ,;and]*)", t, re.I)
    if not mw and not ms:
        return None
    for m, v, k in [(mw, wv, len(WEAK)), (ms, sv, len(STRONG))]:
        if m:
            for x in re.findall(r"\d+", m.group(1)):
                x = int(x)
                if 1 <= x <= k:
                    v[x - 1] = 1
    return np.r_[wv, sv]


def kappa(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float((po - pe) / (1 - pe)) if pe < 1 else np.nan


def main():
    R = pd.read_parquet(os.path.join(D_PROC, "reviews.parquet"))
    items = [(prompt(w, s), {"max_tokens": 40, "temperature": 0.0}) for w, s in zip(R.critical_weaknesses, R.critical_strengths)]
    log(f"tagging {len(items):,} reviews")
    SM.ensure(["writer_0", "writer_1", "writer_2", "writer_3"])
    llm = LLM("taxonomy", {"tag": ["writer_0", "writer_1", "writer_2", "writer_3"]})
    outs = llm.map("tag", "gen", items, "taxonomy (all reviews)")
    llm.close()
    T = np.full((len(R), len(ALL)), -1, dtype=np.int8)
    ok = np.zeros(len(R), dtype=bool)
    for i, o in enumerate(outs):
        p = parse(o)
        if p is not None:
            T[i] = p; ok[i] = True
    log(f"parsed {ok.mean():.4f} of all reviews")
    TD = pd.DataFrame(T, columns=ALL)
    TD.insert(0, "ridx", R.ridx.values); TD.insert(1, "idx", R.idx.values); TD["parsed"] = ok.astype(int)
    TD.to_parquet(os.path.join(O["taxonomy"], "review_tags.parquet"), index=False)

    # ---------------- validation subset with three independent taggers ----------------
    rng = np.random.default_rng(SEED)
    vi = np.sort(rng.choice(len(R), min(CFG["tax_validation_n"], len(R)), replace=False))
    SM.ensure(["judge_a", "cross_2", "small_3"])
    llm = LLM("taxonomy_validation", {"q32": ["judge_a"], "phi4": ["cross_2"], "q7": ["small_3"]})
    V = {}
    res = {}
    for role in ["q32", "phi4", "q7"]:
        res[role] = [None] * len(vi)

        def mk(role, j):
            def cb(o):
                res[role][j] = o
            return cb
        for j, i in enumerate(vi):
            llm.submit(role, "gen", items[i][0], items[i][1], mk(role, j))
    llm.wait("taxonomy validation")
    llm.close()
    V["q14"] = T[vi]
    for role in res:
        V[role] = np.array([parse(o) if parse(o) is not None else np.full(len(ALL), -1) for o in res[role]], dtype=np.int8)
    good = np.all(np.stack([(V[k] >= 0).all(1) for k in V]), axis=0)
    log(f"validation: {good.sum():,} of {len(vi):,} reviews parsed by all four taggers")
    pairs = [("q14", "q32"), ("q14", "phi4"), ("q32", "phi4"), ("q14", "q7"), ("q32", "q7")]
    rows = []
    for ci, c in enumerate(ALL):
        r = {"category": c, "type": "weakness" if c in WCATS else "strength", "prevalence_q14_all": float(T[ok, ci].mean())}
        for a, b in pairs:
            r[f"kappa_{a}_{b}"] = kappa(V[a][good, ci], V[b][good, ci])
        maj = ((V["q32"][good, ci] + V["phi4"][good, ci] + V["q7"][good, ci]) >= 2).astype(int)
        r["kappa_q14_vs_majority_of_3"] = kappa(V["q14"][good, ci], maj)
        r["agreement_q14_vs_majority"] = float((V["q14"][good, ci] == maj).mean())
        rows.append(r)
    K = pd.DataFrame(rows)
    K.to_csv(os.path.join(O["taxonomy"], "taxonomy_agreement.csv"), index=False)
    np.savez_compressed(os.path.join(O["taxonomy"], "validation_tags.npz"), idx=vi, good=good, **V)
    summ = {"reviews_tagged": int(ok.sum()), "parse_rate": rnd(ok.mean()), "validation_n": int(good.sum()),
            "mean_kappa_q14_q32": rnd(K.kappa_q14_q32.mean()), "mean_kappa_q14_phi4": rnd(K.kappa_q14_phi4.mean()),
            "mean_kappa_q32_phi4": rnd(K.kappa_q32_phi4.mean()), "mean_kappa_q14_vs_majority": rnd(K.kappa_q14_vs_majority_of_3.mean()),
            "kappa_range_q14_q32": [rnd(K.kappa_q14_q32.min()), rnd(K.kappa_q14_q32.max())],
            "prevalence": {r.category: rnd(r.prevalence_q14_all) for _, r in K.iterrows()}}
    res_update("taxonomy", summ)
    log("taxonomy: " + ", ".join(f"{k}={v}" for k, v in summ.items() if k != "prevalence"))


if __name__ == "__main__":
    main()
