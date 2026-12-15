"""Stage 9: all statistical analyses on the full ICLR 2027 data. Every block is independent and fault tolerant."""
import os, re, hashlib, time
import numpy as np
import pandas as pd
from scipy import stats
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, clip_words, res_update, res_get, rnd, safe, FAKE_EMB
from treelib import Hier, level_partitions

OA = O["analysis"]
DIMS = ["rating_mean", "soundness_mean", "presentation_mean", "informativeness_mean", "confidence_mean", "rating_std", "withdrawn"]
CTX = {}


def load():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    parts = level_partitions(H)
    EL = jload(os.path.join(O["tree"], "eval_levels.json"))
    FP = dict(np.load(os.path.join(O["baselines"], "flat_partitions.npz")))
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"), [])}
    CTX.update(P=P, X=X, H=H, N=H.N, parts=parts, EL=EL, FP=FP, R=R, lvK=dict(zip(EL["eval_levels"], EL["K"])),
               Kof={L: int(len(np.unique(p[0]))) for L, p in parts.items()})


def eta2(y, lab):
    y = np.asarray(y, float); m = np.isfinite(y)
    y, lab = y[m], np.asarray(lab)[m]
    _, inv = np.unique(lab, return_inverse=True)
    n = np.bincount(inv); s = np.bincount(inv, y)
    sst = ((y - y.mean()) ** 2).sum()
    return float(((s ** 2 / n).sum() - y.sum() ** 2 / len(y)) / sst) if sst > 0 else np.nan


def eta2_perm(y, lab, nperm, seed):
    y = np.asarray(y, float); m = np.isfinite(y)
    y, lab = y[m], np.asarray(lab)[m]
    _, inv = np.unique(lab, return_inverse=True)
    n = np.bincount(inv)
    sst = ((y - y.mean()) ** 2).sum()
    c = y.sum() ** 2 / len(y)
    obs = ((np.bincount(inv, y) ** 2 / n).sum() - c) / sst
    rng = np.random.default_rng(seed)
    null = np.empty(nperm)
    for i in range(nperm):
        yp = rng.permutation(y)
        null[i] = ((np.bincount(inv, yp) ** 2 / n).sum() - c) / sst
    return float(obs), float(null.mean()), float(null.std()), float((1 + (null >= obs).sum()) / (nperm + 1))


# ------------------------------------------------------------------------------------------------ review scores
@safe("review scores explained by the tree and baselines")
def review_scores():
    P, parts, FP, lvK = CTX["P"], CTX["parts"], CTX["FP"], CTX["lvK"]
    rows = []
    nperm = CFG["n_perm"]
    for L, (lab, _) in parts.items():
        K = CTX["Kof"][L]
        if K < 2:
            continue
        methods = [("tree", lab)]
        if L in lvK:
            methods += [(m, FP[f"{m}_K{lvK[L]}"]) for m in ["kmeans", "balanced_kmeans", "ward", "recursive_2means"] if f"{m}_K{lvK[L]}" in FP]
        for m, lb in methods:
            for d in DIMS:
                o, nm, ns, p = eta2_perm(P[d].values, lb, nperm if m == "tree" or d == "rating_mean" else 200, SEED + L)
                rows.append({"method": m, "level": L, "K": K, "dim": d, "eta2": o, "null_mean": nm, "excess": o - nm, "z": (o - nm) / ns if ns > 0 else np.nan, "p": p})
    o, nm, ns, p = eta2_perm(P.rating_mean.values, P.paper_primary_area.astype(str).values, nperm, SEED)
    rows.append({"method": "primary_area (21 human labels)", "level": -1, "K": int(P.paper_primary_area.nunique()), "dim": "rating_mean", "eta2": o,
                 "null_mean": nm, "excess": o - nm, "z": (o - nm) / ns, "p": p})
    E = pd.DataFrame(rows)
    E.to_csv(os.path.join(OA, "review_scores_eta2.csv"), index=False)
    # level-1 merged pairs vs random pairs
    H, N = CTX["H"], CTX["N"]
    pairs = [(int(H.left[v]), int(H.right[v])) for v in range(N, H.M) if H.level[v] == 1]
    y = P.rating_mean.values
    d_pair = np.mean([abs(y[a] - y[b]) for a, b in pairs])
    rng = np.random.default_rng(SEED)
    a = rng.integers(N, size=200000); b = rng.integers(N, size=200000)
    d_rand = np.mean(np.abs(y[a] - y[b]))
    boot = [np.mean(np.abs(y[rng.permutation(N)[:len(pairs)]] - y[rng.permutation(N)[:len(pairs)]])) for _ in range(500)]
    p_pair = float((1 + sum(x <= d_pair for x in boot)) / 501)
    tr = E[(E.method == "tree") & (E.dim == "rating_mean")].sort_values("K")
    sig_levels = int((tr.p < 0.05).sum())
    area_row = E[E.method.str.startswith("primary_area")].iloc[0]
    k_area = int(area_row.K)
    Lnear = min(tr.level, key=lambda l: abs(CTX["Kof"][l] - k_area))
    t_near = tr[tr.level == Lnear].iloc[0]
    res_update("review_scores", {
        "tree_rating_eta2_by_K": {int(r.K): {"eta2": rnd(r.eta2), "null": rnd(r.null_mean), "excess": rnd(r.excess), "p": rnd(r.p)} for _, r in tr.iterrows()},
        "levels_significant_p<0.05": sig_levels, "levels_total": int(len(tr)),
        "level1_pair_abs_rating_diff": rnd(d_pair), "random_pair_abs_rating_diff": rnd(d_rand), "level1_pair_p": rnd(p_pair),
        "primary_area_rating_eta2": rnd(area_row.eta2), "primary_area_excess": rnd(area_row.excess),
        "tree_at_similar_K": {"K": int(t_near.K), "eta2": rnd(t_near.eta2), "excess": rnd(t_near.excess)},
        "withdrawn_eta2_by_K": {int(r.K): rnd(r.eta2) for _, r in E[(E.method == "tree") & (E.dim == "withdrawn")].iterrows()}})
    log(f"rating eta2 significant at {sig_levels}/{len(tr)} tree levels; level-1 pairs differ by {d_pair:.3f} vs random {d_rand:.3f} (p={p_pair:.4f})")


@safe("mixed model with controls")
def mixed_model():
    import statsmodels.formula.api as smf
    P, parts = CTX["P"].copy(), CTX["parts"]
    L = min(parts, key=lambda l: abs(np.log(max(CTX["Kof"][l], 1) / (CTX["N"] / 128))))
    P["node"] = parts[L][0]
    P["log_nrev"] = np.log(P.n_reviews)
    zz = lambda s: (s - s.mean()) / s.std() if s.std() > 0 else s * 0.0
    P["abs_words_z"] = zz(P.paper_abstract_words.astype(float))
    P["rev_words_z"] = zz(P.review_words_mean.astype(float))
    D = P.dropna(subset=["rating_mean", "confidence_mean", "rev_words_z"])
    preds = [c for c in ["log_nrev", "confidence_mean", "abs_words_z", "rev_words_z"] if D[c].std() > 0]
    f = "rating_mean ~ " + " + ".join(preds)
    def fit_mixed(formula):
        last = None
        for meth in ["lbfgs", "powell", "nm", "bfgs"]:
            try:
                return smf.mixedlm(formula, D, groups=D["node"]).fit(reml=False, method=meth, maxiter=2000)
            except Exception as e:
                last = e
        raise last
    m0 = smf.ols(f, D).fit()
    try:
        m1 = fit_mixed(f)
        gv = float(m1.cov_re.iloc[0, 0]); rv = float(m1.scale); lr = 2 * (m1.llf - m0.llf)
        if not (np.isfinite(lr) and np.isfinite(gv) and gv > 1e-8):
            raise ValueError("boundary or singular MixedLM fit")
        m2 = fit_mixed(f + " + C(paper_primary_area)")
        gv2 = float(m2.cov_re.iloc[0, 0]); rv2 = float(m2.scale)
        how = "maximum likelihood (MixedLM)"
    except Exception:
        # method-of-moments variance components on the residuals of the fixed-effect model (one-way random-effects ANOVA)
        def mom(resid):
            g = pd.DataFrame({"r": resid, "g": D["node"].values}).groupby("g").r
            n_i = g.size().values; k = len(n_i); n = n_i.sum()
            msb = (n_i * (g.mean().values - resid.mean()) ** 2).sum() / (k - 1)
            msw = ((resid - g.transform("mean").values) ** 2).sum() / (n - k)
            n0 = (n - (n_i ** 2).sum() / n) / (k - 1)
            return max((msb - msw) / n0, 0.0), msw, msb / msw, k, n
        gv, rv, F, k, n = mom(m0.resid.values)
        lr = float(F)
        m0a = smf.ols(f + " + C(paper_primary_area)", D).fit()
        gv2, rv2, F2, _, _ = mom(m0a.resid.values)
        how = "method of moments (one-way random effects); LR_stat holds the F statistic"
    p = 0.5 * stats.chi2.sf(lr, 1) if how.startswith("maximum") else float(stats.f.sf(lr, D["node"].nunique() - 1, len(D) - D["node"].nunique()))
    out = {"level": int(L), "K": CTX["Kof"][L], "node_variance": rnd(gv, 5), "residual_variance": rnd(rv, 5), "ICC": rnd(gv / (gv + rv)),
           "LR_stat": rnd(lr, 2), "p": float(p), "node_variance_with_area_fixed_effects": rnd(gv2, 5),
           "ICC_with_area_fixed_effects": rnd(gv2 / (gv2 + rv2)), "n": int(len(D)), "estimator": how}
    pd.DataFrame([out]).to_csv(os.path.join(OA, "mixed_model.csv"), index=False)
    res_update("mixed_model", out)
    log(f"mixed model: ICC {out['ICC']} (p={p:.2e}); after area fixed effects ICC {out['ICC_with_area_fixed_effects']}")


# ------------------------------------------------------------------------------------------------ description embeddings
def embed(texts):
    if FAKE_EMB:
        from sklearn.feature_extraction.text import HashingVectorizer
        rng = np.random.default_rng(3)
        Xh = HashingVectorizer(n_features=2**14, alternate_sign=False, norm="l2").transform(texts)
        return l2n(np.asarray(Xh @ rng.normal(size=(2**14, 128)).astype(np.float32)))
    import torch
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(CFG["encoders"][0], device="cuda" if torch.cuda.is_available() else "cpu")
    E = m.encode(texts, batch_size=128, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)
    del m
    if torch.cuda.is_available():
        torch.cuda.empty_cache()   # give the GPU memory back, or the 32B judge in s14 cannot start on GPU 0 (CUDA out of memory)
    return E.astype(np.float32)


@safe("description embeddings")
def desc_embeddings():
    R, N = CTX["R"], CTX["N"]
    ids = np.array(sorted(R))
    E = embed([R[i]["core"] for i in ids])
    np.savez_compressed(os.path.join(OA, "desc_emb.npz"), ids=ids, E=E.astype(np.float16))
    CTX["DE"] = dict(zip(ids.tolist(), E))
    CTX["PE"] = np.load(os.path.join(D_PROC, "emb_mpnet_corpus.npy")).astype(np.float32)[CTX["P"].cidx.values]
    areas = sorted(CTX["P"].paper_primary_area.astype(str).unique())
    CTX["areas"] = areas
    CTX["AE"] = embed(areas)


def ctfidf_labels(lab, topn=8):
    import scipy.sparse as sp
    Xk = sp.load_npz(os.path.join(D_PROC, "tfidf_corpus.npz"))[CTX["P"].cidx.values]
    voc = np.load(os.path.join(D_PROC, "tfidf_vocab.npy"), allow_pickle=True)
    _, inv = np.unique(lab, return_inverse=True)
    G = sp.csr_matrix((np.ones(len(inv)), (inv, np.arange(len(inv)))))
    T = (G @ Xk).toarray()
    T = T / np.clip(T.sum(1, keepdims=True), 1e-9, None)
    idf = np.log(1 + T.shape[0] / np.clip((T > 0).sum(0), 1, None))
    S = T * idf
    out = {}
    for c in range(S.shape[0]):
        top = np.argsort(-S[c])[:topn]
        out[c] = ", ".join(voc[top])
    return inv, out


@safe("description quality: area-name metric, retrieval, navigation")
def description_metrics():
    if "DE" not in CTX:
        return
    P, parts, R, N, DE, AE, PE = CTX["P"], CTX["parts"], CTX["R"], CTX["N"], CTX["DE"], CTX["AE"], CTX["PE"]
    areas = CTX["areas"]
    y = pd.Categorical(P.paper_primary_area.astype(str), categories=areas).codes
    bd = jload(os.path.join(O["baselines"], "baseline_descriptions.json"), {})
    rng = np.random.default_rng(SEED)

    def area_metric(lab, dvec):
        """lab: cluster ids; dvec: dict cluster -> description embedding."""
        cl = [c for c in np.unique(lab) if c in dvec]
        if len(cl) < 3:
            return None
        Pm = np.zeros((len(cl), len(areas)))
        for i, c in enumerate(cl):
            Pm[i] = np.bincount(y[lab == c], minlength=len(areas))
        Pm /= Pm.sum(1, keepdims=True)
        D = np.stack([dvec[c] for c in cl])
        S = D @ AE.T
        val = float((Pm * S).sum(1).mean())
        sh = [float((Pm * S[rng.permutation(len(cl))]).sum(1).mean()) for _ in range(300)]
        top1 = float((S.argmax(1) == Pm.argmax(1)).mean())
        contrast = float(((Pm * S).sum(1) - S.mean(1)).mean())
        # retrieval: does a paper's own cluster description rank first among all cluster descriptions?
        idx = rng.choice(len(lab), min(3000, len(lab)), replace=False)
        idx = idx[np.isin(lab[idx], cl)]
        cpos = {c: i for i, c in enumerate(cl)}
        sims = PE[idx] @ D.T
        own = np.array([cpos[c] for c in lab[idx]])
        rank = (sims > sims[np.arange(len(idx)), own][:, None]).sum(1) + 1
        return {"clusters": len(cl), "area_metric": val, "shuffled": float(np.mean(sh)), "gain_over_shuffled": val - float(np.mean(sh)),
                "contrastive": contrast, "top1_area": top1, "retrieval_mrr": float((1 / rank).mean()), "retrieval_recall@1": float((rank == 1).mean()),
                "retrieval_recall@10": float((rank <= 10).mean())}

    rows = []
    for L, K in CTX["lvK"].items():
        lab, anc = parts[L]
        rep = {int(c): int(anc[lab == c][0]) for c in np.unique(lab)}
        dv = {c: DE[a] for c, a in rep.items() if a in DE}
        r = area_metric(lab, dv)
        if r:
            rows.append({"method": "tree", "description": "llm", "level": L, "K": K, **r})
        inv, kwl = ctfidf_labels(lab)
        CTX.setdefault("kw_tree", {})[L] = {"lab": inv, "txt": kwl}
    # baselines with LLM descriptions and keyword descriptions at the described granularities
    Ks = sorted({int(k.split("|")[1]) for k in bd})
    for K in Ks:
        L = [l for l, k in CTX["lvK"].items() if k == K][0]
        for m in ["kmeans", "balanced_kmeans", "ward", "recursive_2means"]:
            lab = CTX["FP"][f"{m}_K{K}"]
            keys = {int(k.split("|")[2]): v for k, v in bd.items() if k.startswith(m + "|" + str(K) + "|")}
            if keys:
                cl = sorted(keys)
                E = embed([keys[c] for c in cl])
                r = area_metric(lab, dict(zip(cl, E)))
                if r:
                    rows.append({"method": m, "description": "llm", "level": L, "K": K, **r})
            inv, kwl = ctfidf_labels(lab)
            cl = sorted(kwl)
            E = embed([kwl[c] for c in cl])
            r = area_metric(inv, dict(zip(cl, E)))
            if r:
                rows.append({"method": m, "description": "keywords", "level": L, "K": K, **r})
        kt = CTX["kw_tree"][L]
        cl = sorted(kt["txt"])
        E = embed([kt["txt"][c] for c in cl])
        r = area_metric(kt["lab"], dict(zip(cl, E)))
        if r:
            rows.append({"method": "tree", "description": "keywords", "level": L, "K": K, **r})
    DM = pd.DataFrame(rows)
    DM.to_csv(os.path.join(OA, "description_metrics.csv"), index=False)

    # embedding navigation of held-out papers: choose the child whose description is closer, from the root down
    H = CTX["H"]
    test = np.where(P.split.values == "test")[0]
    steps, full = [], []
    for p in test:
        path = []
        u = int(p)
        while H.parent[u] >= 0:
            path.append(int(H.parent[u])); u = int(H.parent[u])
        path = path[::-1]
        ok_all = True
        for d, v in enumerate(path):
            l, r_ = int(H.left[v]), int(H.right[v])
            nxt = path[d + 1] if d + 1 < len(path) else int(p)
            if l < N or r_ < N or H.size[nxt] < 16 or l not in DE or r_ not in DE:
                break
            choice = l if PE[p] @ DE[l] >= PE[p] @ DE[r_] else r_
            steps.append((d, int(choice == nxt)))
            ok_all = ok_all and choice == nxt
        full.append(ok_all)
    S = pd.DataFrame(steps, columns=["depth", "right"])
    S.groupby("depth").right.mean().to_csv(os.path.join(OA, "navigation_embedding_by_depth.csv"))
    res_update("description_metrics", {"by_method": DM.round(4).to_dict(orient="records"), "navigation_embedding_step_accuracy": rnd(S.right.mean()),
                                       "navigation_embedding_full_path": rnd(np.mean(full))})
    log(f"description metrics: {len(DM)} rows; embedding navigation step accuracy {S.right.mean():.3f}")


# ------------------------------------------------------------------------------------------------ critique taxonomy
@safe("critique profiles of research areas and criticism-rating model")
def critique_analysis():
    from s06_taxonomy import WCATS, SCATS, WEAK, STRONG
    import statsmodels.api as sm
    from statsmodels.stats.multitest import multipletests
    P, parts, N = CTX["P"], CTX["parts"], CTX["N"]
    TG = pd.read_parquet(os.path.join(O["taxonomy"], "review_tags.parquet"))
    TG = TG[TG.parsed == 1]
    RV = pd.read_parquet(os.path.join(D_PROC, "reviews.parquet"), columns=["ridx", "idx", "rating", "confidence", "review_words"])
    D = TG.merge(RV, on=["ridx", "idx"])
    cats = WCATS + SCATS
    prev = D[cats].mean()
    rows = []
    for L, K in CTX["lvK"].items():
        if not (10 <= K <= 400):
            continue
        lab = parts[L][0][D.idx.values]
        tot = len(D)
        for c in cats:
            x = D[c].values
            cnt_all = x.sum()
            g = pd.DataFrame({"lab": lab, "x": x}).groupby("lab").x.agg(["sum", "count"])
            for node_lab, r in g.iterrows():
                n1, k1 = r["count"], r["sum"]
                n2, k2 = tot - n1, cnt_all - k1
                if n1 < 30 or n2 < 30:
                    continue
                p1, p2 = k1 / n1, k2 / n2
                pp = (k1 + k2) / (n1 + n2)
                se = np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
                z = (p1 - p2) / se if se > 0 else 0
                rows.append({"level": L, "K": K, "cluster": int(node_lab), "category": c, "reviews": int(n1), "rate": p1, "rate_rest": p2,
                             "lift": p1 / max(prev[c], 1e-9), "z": z, "p": 2 * stats.norm.sf(abs(z))})
    Pr = pd.DataFrame(rows)
    if len(Pr):
        Pr["q"] = np.nan
        for L, g in Pr.groupby("level"):
            Pr.loc[g.index, "q"] = multipletests(g.p.values, method="fdr_bh")[1]
        Pr["significant"] = (Pr.q < 0.05).astype(int)
    Pr.to_csv(os.path.join(O["taxonomy"], "node_critique_profiles.csv"), index=False)
    # criticism / praise -> rating (review level), area fixed effects, standard errors clustered by paper
    D = D.merge(P[["idx", "paper_primary_area"]], on="idx")
    Xd = pd.get_dummies(D[cats + ["confidence"]].astype(float).assign(log_words=np.log1p(D.review_words)).join(
        pd.get_dummies(D.paper_primary_area.astype(str), prefix="area", drop_first=True).astype(float)), dtype=float)
    Xd = sm.add_constant(Xd)
    fit = sm.OLS(D.rating.astype(float).values, Xd.values).fit(cov_type="cluster", cov_kwds={"groups": D.idx.values})
    names = list(Xd.columns)
    co = pd.DataFrame({"term": names, "coef": fit.params, "se": fit.bse, "ci_lo": fit.conf_int()[:, 0], "ci_hi": fit.conf_int()[:, 1], "p": fit.pvalues})
    co = co[co.term.isin(cats + ["confidence", "log_words"])]
    co.to_csv(os.path.join(O["taxonomy"], "criticism_rating_model.csv"), index=False)
    sig = Pr[Pr.significant == 1] if len(Pr) else Pr
    top = sig.sort_values("lift", ascending=False).head(15) if len(sig) else sig
    res_update("critique", {"review_level_prevalence": {c: rnd(v) for c, v in prev.items()},
                            "rating_model_r2": rnd(fit.rsquared), "rating_model_n": int(fit.nobs),
                            "coefficients": {r.term: {"coef": rnd(r.coef), "ci": [rnd(r.ci_lo), rnd(r.ci_hi)], "p": float(r.p)} for _, r in co.iterrows()},
                            "significant_node_category_pairs": int(len(sig)), "tested_pairs": int(len(Pr)),
                            "top_over_represented": top[["K", "cluster", "category", "rate", "rate_rest", "lift", "q"]].round(4).to_dict(orient="records") if len(top) else []})
    log(f"critique: {len(sig):,} of {len(Pr):,} area x category pairs significant after FDR; rating model R2={fit.rsquared:.3f}")


# ------------------------------------------------------------------------------------------------ calibration + forecast
def eb_calibrate(m, n, groups, sigma2):
    df = pd.DataFrame({"m": m, "n": n, "g": groups})
    mu = df.groupby("g").apply(lambda d: np.average(d.m, weights=d.n), include_groups=False)
    df["mu"] = df.g.map(mu)
    dev = (df.m - df.mu) ** 2 - sigma2 / df.n
    tau2 = max(float(dev.mean()), 1e-3)
    shrink = (sigma2 / df.n) / (sigma2 / df.n + tau2)
    return (shrink * df.mu + (1 - shrink) * df.m).values, tau2, shrink.values


@safe("tree-pooled empirical-Bayes calibration")
def calibration():
    P, parts = CTX["P"], CTX["parts"]
    RV = pd.read_parquet(os.path.join(D_PROC, "reviews.parquet"), columns=["idx", "rating"])
    wv = RV.groupby("idx").rating.var(ddof=1).dropna()
    sigma2 = float(wv.mean())
    L = min(parts, key=lambda l: abs(np.log(max(CTX["Kof"][l], 1) / (CTX["N"] / 128))))
    m, n = P.rating_mean.values, P.n_reviews.values
    cal_tree, tau_tree, sh_tree = eb_calibrate(m, n, parts[L][0], sigma2)
    cal_glob, tau_glob, _ = eb_calibrate(m, n, np.zeros(len(m)), sigma2)
    cal_area, tau_area, _ = eb_calibrate(m, n, P.paper_primary_area.astype(str).values, sigma2)
    r_raw = pd.Series(m).rank(method="average", pct=True).values
    r_tree = pd.Series(cal_tree).rank(method="average", pct=True).values
    dec_raw = np.minimum((r_raw * 10).astype(int), 9); dec_tree = np.minimum((r_tree * 10).astype(int), 9)
    C = P[["idx", "forum", "paper_number", "rating_mean", "n_reviews"]].copy()
    C["calibrated_tree"] = cal_tree; C["calibrated_global"] = cal_glob; C["calibrated_area"] = cal_area; C["shrinkage"] = sh_tree
    C["pct_raw"] = r_raw; C["pct_tree"] = r_tree
    C.to_csv(os.path.join(O["calibration"], "calibrated_scores.csv"), index=False)
    out = {"level": int(L), "K": CTX["Kof"][L], "within_paper_variance": rnd(sigma2), "tau2_tree": rnd(tau_tree), "tau2_global": rnd(tau_glob),
           "tau2_area": rnd(tau_area), "mean_shrinkage": rnd(sh_tree.mean()), "spearman_raw_vs_tree": rnd(stats.spearmanr(m, cal_tree)[0]),
           "decile_changed_share": rnd((dec_raw != dec_tree).mean()), "mean_abs_percentile_change": rnd(np.abs(r_raw - r_tree).mean()),
           "papers_with_equal_raw_mean_separated": int(pd.Series(m).duplicated(keep=False).sum())}
    res_update("calibration", out)
    CTX["cal"] = C
    log(f"calibration: tau2 tree {tau_tree:.4f} vs global {tau_glob:.4f}; {100 * out['decile_changed_share']:.1f}% of papers change decile")


@safe("pre-registered acceptance forecast with SHA-256 commitment")
def forecast():
    if os.path.exists(os.path.join(O["forecast"], "forecast_commitment.json")):
        man = jload(os.path.join(O["forecast"], "forecast_commitment.json"))
        res_update("forecast", man)
        log(f"forecast already committed (sha256 {man.get('sha256')}); kept unchanged so the published hash stays valid")
        return
    if "cal" not in CTX:
        return
    P, C = CTX["P"], CTX["cal"]
    D = P.merge(C[["idx", "calibrated_tree"]], on="idx")
    D = D[D.paper_status == CFG["statuses"][0]].copy()
    z = lambda s: (s - s.mean()) / s.std()
    D["M1_raw_mean"] = D.rating_mean
    D["M2_confidence_weighted"] = D.rating_conf_weighted
    D["M3_tree_calibrated"] = D.calibrated_tree
    D["M4_multi_dimension"] = (z(D.rating_mean) + 0.5 * z(D.soundness_mean.fillna(D.soundness_mean.mean())) + 0.25 * z(D.presentation_mean.fillna(D.presentation_mean.mean()))
                               + 0.25 * z(D.informativeness_mean.fillna(D.informativeness_mean.mean())) - 0.25 * z(D.rating_std))
    parts = CTX["parts"]
    L = min(parts, key=lambda l: abs(np.log(max(CTX["Kof"][l], 1) / (CTX["N"] / 128))))
    g = parts[L][0][D.idx.values]
    m4 = D.M4_multi_dimension.values
    D["M5_multi_dimension_tree_calibrated"], _, _ = eb_calibrate(m4, D.n_reviews.values, g, float(np.var(m4) * 0.3))
    acc = CFG["assumed_accept_rate"]
    cols = ["M1_raw_mean", "M2_confidence_weighted", "M3_tree_calibrated", "M4_multi_dimension", "M5_multi_dimension_tree_calibrated"]
    for c in cols:
        thr = D[c].quantile(1 - acc)
        sc = D[c].std() / 3 if D[c].std() > 0 else 1
        D[c + "_p_accept"] = (1 / (1 + np.exp(-(D[c] - thr) / sc))).round(5)
        D[c + "_predict_accept"] = (D[c] >= thr).astype(int)
    keep = ["forum", "paper_number"] + [x for c in cols for x in (c, c + "_p_accept", c + "_predict_accept")]
    F = D[keep].sort_values("paper_number").round(6)
    path = os.path.join(O["forecast"], "iclr2027_acceptance_forecast.csv")
    F.to_csv(path, index=False)
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    snap = None
    try:
        snap = pd.read_csv(os.path.join(PROJ, CFG["raw_csv"]), usecols=["snapshot_utc"], nrows=5).snapshot_utc.iloc[0]
    except Exception:
        pass
    man = {"file": os.path.basename(path), "sha256": h, "rows": int(len(F)), "created_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
           "review_snapshot_utc": str(snap), "assumed_accept_rate": acc, "models": cols,
           "how_to_verify": "sha256sum iclr2027_acceptance_forecast.csv must print the hash above; publish the hash before decisions are released"}
    jdump(man, os.path.join(O["forecast"], "forecast_commitment.json"))
    open(os.path.join(O["forecast"], "SHA256.txt"), "w").write(f"{h}  {os.path.basename(path)}\n")
    res_update("forecast", man)
    log(f"FORECAST COMMITMENT sha256 = {h} ({len(F):,} active papers)")


# ------------------------------------------------------------------------------------------------ discussion
@safe("discussion and rebuttal signals")
def discussion():
    P, parts = CTX["P"], CTX["parts"]
    P = P.copy()
    P["raise_any"] = (P.sig_raise > 0).astype(int)
    P["reviewer_engaged"] = (P.n_reviewer_comments > 0).astype(int)
    out = {"share_with_author_response": rnd(P.has_author_response.mean()), "share_with_reviewer_reply": rnd(P.reviewer_engaged.mean()),
           "share_with_raise_signal": rnd(P.raise_any.mean()), "share_with_keep_signal": rnd((P.sig_keep > 0).mean()),
           "median_author_latency_h": rnd(P.author_latency_h_median.median()), "edited_reviews_share": rnd(P.n_edited_reviews.sum() / P.n_reviews.sum()),
           "rating_with_raise_signal": rnd(P.loc[P.raise_any == 1, "rating_mean"].mean()), "rating_without_raise_signal": rnd(P.loc[P.raise_any == 0, "rating_mean"].mean())}
    rows = []
    for L, K in CTX["lvK"].items():
        for d in ["has_author_response", "reviewer_engaged", "raise_any"]:
            o, nm, ns, p = eta2_perm(P[d].values, parts[L][0], 200, SEED)
            rows.append({"level": L, "K": K, "signal": d, "eta2": o, "null": nm, "excess": o - nm, "p": p})
    pd.DataFrame(rows).to_csv(os.path.join(OA, "discussion_eta2.csv"), index=False)
    out["eta2_raise_signal_by_K"] = {r["K"]: rnd(r["eta2"]) for r in rows if r["signal"] == "raise_any"}
    res_update("discussion", out)
    log("discussion: " + ", ".join(f"{k}={v}" for k, v in out.items() if not isinstance(v, dict)))


# ------------------------------------------------------------------------------------------------ radar
@safe("near-paper radar, near-duplicate flags and crowdedness")
def radar():
    import faiss
    import statsmodels.formula.api as smf
    P, X = CTX["P"], CTX["X"]
    corpus = pd.read_parquet(os.path.join(D_PROC, "corpus_all.parquet"))
    S = np.load(os.path.join(D_PROC, "emb_semantic_corpus.npy")).astype(np.float32)
    ix = faiss.IndexFlatIP(S.shape[1]); ix.add(S)
    D, I = ix.search(S[P.cidx.values], 11)
    nb = {}
    for r, ci in enumerate(P.cidx.values):
        lst = [(int(j), float(d)) for j, d in zip(I[r], D[r]) if j != ci][:5]
        nb[int(P.idx.values[r])] = [[int(corpus.paper_number.values[j]), str(corpus.paper_title.values[j])[:140], str(corpus.paper_status.values[j]),
                                     round(d, 3)] for j, d in lst]
    jdump(nb, os.path.join(O["radar"], "neighbors.json"), indent=None)
    # near-duplicate abstracts (MinHash LSH on word 5-shingles), every submission including desk-rejected ones
    from datasketch import MinHash, MinHashLSH
    texts = corpus.paper_abstract.fillna("").astype(str).str.lower().tolist()
    lsh = MinHashLSH(threshold=0.8, num_perm=128)
    shs, mhs = [], []
    for i, t in enumerate(texts):
        w = re.findall(r"[a-z0-9]+", t)
        sh = {" ".join(w[k:k + 5]) for k in range(max(1, len(w) - 4))}
        m = MinHash(num_perm=128)
        m.update_batch([s.encode() for s in sh])
        shs.append(sh); mhs.append(m)
        if len(w) >= 30:
            lsh.insert(str(i), m)
    pairs = set()
    for i, m in enumerate(mhs):
        if len(shs[i]) < 26:
            continue
        for j in lsh.query(m):
            j = int(j)
            if j > i:
                jac = len(shs[i] & shs[j]) / max(1, len(shs[i] | shs[j]))
                if jac >= 0.8:
                    pairs.add((i, j, round(jac, 3)))
    DP = pd.DataFrame(sorted(pairs, key=lambda x: -x[2]), columns=["i", "j", "jaccard"])
    for s in ["i", "j"]:
        DP[f"paper_number_{s}"] = corpus.paper_number.values[DP[s].values] if len(DP) else []
        DP[f"status_{s}"] = corpus.paper_status.values[DP[s].values] if len(DP) else []
    DP.drop(columns=["i", "j"]).to_csv(os.path.join(O["radar"], "near_duplicate_abstract_pairs.csv"), index=False)
    # crowdedness: mean similarity to the 20 nearest reviewed papers
    ix2 = faiss.IndexFlatIP(X.shape[1]); ix2.add(X)
    D2, _ = ix2.search(X, 21)
    dens = D2[:, 1:].mean(1)
    TG = pd.read_parquet(os.path.join(O["taxonomy"], "review_tags.parquet")) if os.path.exists(os.path.join(O["taxonomy"], "review_tags.parquet")) else None
    Q = P[["idx", "rating_mean", "paper_primary_area"]].copy()
    Q["density_z"] = (dens - dens.mean()) / dens.std()
    out = {"near_duplicate_pairs": int(len(DP)), "near_duplicate_pairs_jaccard_ge_0.95": int((DP.jaccard >= 0.95).sum()) if len(DP) else 0}
    if TG is not None:
        nv = TG[TG.parsed == 1].groupby("idx").novelty.mean()
        Q["novelty_rate"] = Q.idx.map(nv)
        f1 = smf.ols("novelty_rate ~ density_z + C(paper_primary_area)", Q.dropna()).fit(cov_type="HC1")
        out.update({"density_on_novelty_critique_coef": rnd(f1.params["density_z"]), "density_on_novelty_p": float(f1.pvalues["density_z"]),
                    "novelty_rate_top_decile_density": rnd(Q[Q.density_z >= Q.density_z.quantile(0.9)].novelty_rate.mean()),
                    "novelty_rate_bottom_decile_density": rnd(Q[Q.density_z <= Q.density_z.quantile(0.1)].novelty_rate.mean())})
    f2 = smf.ols("rating_mean ~ density_z + C(paper_primary_area)", Q).fit(cov_type="HC1")
    out.update({"density_on_rating_coef": rnd(f2.params["density_z"]), "density_on_rating_p": float(f2.pvalues["density_z"])})
    Q.to_csv(os.path.join(O["radar"], "crowdedness.csv"), index=False)
    res_update("radar", out)
    log("radar: " + ", ".join(f"{k}={v}" for k, v in out.items()))


# ------------------------------------------------------------------------------------------------ held-out utility
@safe("held-out prediction of review outcomes from research-area context")
def utility():
    from sklearn.metrics import roc_auc_score
    import faiss
    from s06_taxonomy import WCATS
    P, X, parts, FP = CTX["P"], CTX["X"], CTX["parts"], CTX["FP"]
    tr = P.split.values == "train"; te = ~tr
    y = P.rating_mean.values
    TGp = os.path.join(O["taxonomy"], "review_tags.parquet")
    W = None
    if os.path.exists(TGp):
        TG = pd.read_parquet(TGp)
        W = TG[TG.parsed == 1].groupby("idx")[WCATS].max().reindex(range(len(P)))
    rows = []

    def evaluate(name, K, pred_y, pred_w):
        r = {"method": name, "K": K, "rating_MAE": float(np.mean(np.abs(pred_y[te] - y[te]))),
             "rating_spearman": float(stats.spearmanr(pred_y[te], y[te])[0]) if np.std(pred_y[te]) > 0 else np.nan}
        if W is not None and pred_w is not None:
            m = te & W.notna().all(1).values
            aucs = []
            for j, c in enumerate(WCATS):
                t = W[c].values[m]
                if 0 < t.mean() < 1 and np.std(pred_w[m, j]) > 0:
                    aucs.append(roc_auc_score(t, pred_w[m, j]))
            r["weakness_mean_auc"] = float(np.mean(aucs)) if aucs else np.nan
        rows.append(r)

    def group_pred(lab):
        lab = np.asarray(lab)
        df = pd.DataFrame({"g": lab[tr], "y": y[tr]})
        mu = df.groupby("g").y.mean()
        gm = y[tr].mean()
        py = pd.Series(lab).map(mu).fillna(gm).values
        pw = None
        if W is not None:
            Wt = W[tr].copy(); Wt["g"] = lab[tr]
            mw = Wt.groupby("g")[WCATS].mean()
            pw = pd.DataFrame({"g": lab}).join(mw, on="g")[WCATS].fillna(W[tr].mean()).values
        return py, pw
    evaluate("conference_mean", 1, np.full(len(P), y[tr].mean()), np.tile(W[tr].mean().values, (len(P), 1)) if W is not None else None)
    py, pw = group_pred(P.paper_primary_area.astype(str).values)
    evaluate("primary_area", int(P.paper_primary_area.nunique()), py, pw)
    for L, K in CTX["lvK"].items():
        py, pw = group_pred(parts[L][0]); evaluate("tree", K, py, pw)
        if f"kmeans_K{K}" in FP:
            py, pw = group_pred(FP[f"kmeans_K{K}"]); evaluate("kmeans", K, py, pw)
    ix = faiss.IndexFlatIP(X.shape[1]); ix.add(X[tr])
    _, I = ix.search(X, 21)
    tri = np.where(tr)[0]
    nbr = tri[I[:, 1:]]
    nbr[tr] = tri[I[tr][:, 1:]]
    nbr[te] = tri[I[te][:, :20]]
    py = y[nbr].mean(1)
    pw = np.nanmean(W.values[nbr], axis=1) if W is not None else None
    evaluate("nearest_20_papers", 20, py, pw)
    U = pd.DataFrame(rows)
    U.to_csv(os.path.join(OA, "utility_heldout.csv"), index=False)
    res_update("utility", {"rows": U.round(4).to_dict(orient="records")})
    log("held-out utility:\n" + U.round(4).to_string(index=False))


# ------------------------------------------------------------------------------------------------ topic compass
@safe("topic compass suggestions")
def compass():
    if "DE" not in CTX:
        return
    P, H, parts, DE, PE, N = CTX["P"], CTX["H"], CTX["parts"], CTX["DE"], CTX["PE"], CTX["N"]
    L = min(parts, key=lambda l: abs(np.log(max(CTX["Kof"][l], 1) / (N / 64))))
    lab, anc = parts[L]
    tr = P.split.values == "train"
    y = P.rating_mean.values
    reps = np.unique(anc)
    mean_r = {int(a): float(np.mean(y[(anc == a) & tr])) if ((anc == a) & tr).any() else np.nan for a in reps}
    own_sim = np.array([PE[p] @ DE[int(anc[p])] if int(anc[p]) in DE else np.nan for p in range(N)])
    gate = float(np.nanmedian(own_sim))
    sug = {}
    stats_rel = []
    # restrict candidates to nodes under the same broader ancestor
    pos_anc = {}
    for a in reps:
        a = int(a)
        t = a
        for _ in range(4):
            if H.parent[t] >= 0:
                t = int(H.parent[t])
        pos_anc[a] = t
    groups = {}
    for a, t in pos_anc.items():
        groups.setdefault(t, []).append(a)
    for p in range(N):
        a = int(anc[p])
        cands = [c for c in groups[pos_anc[a]] if c != a and c in DE and np.isfinite(mean_r.get(c, np.nan))]
        if not cands or a not in DE:
            continue
        sims = np.array([PE[p] @ DE[c] for c in cands])
        ok = sims >= gate
        if not ok.any():
            continue
        cs = [c for c, o in zip(cands, ok) if o]
        best = max(cs, key=lambda c: mean_r[c])
        if mean_r[best] > mean_r.get(a, np.nan) + 0.05:
            sug[int(P.idx.values[p])] = {"node": best, "label": CTX["R"][best].get("label", ""), "mean_rating": round(mean_r[best], 3),
                                         "own_mean_rating": round(mean_r.get(a, np.nan), 3), "relevance": round(float(sims[cands.index(best)]), 3)}
            stats_rel.append(float(sims[cands.index(best)]))
    jdump(sug, os.path.join(OA, "compass_suggestions.json"), indent=None)
    res_update("compass", {"level": int(L), "relevance_gate": rnd(gate), "papers_with_suggestion": len(sug), "share": rnd(len(sug) / N),
                           "mean_relevance": rnd(np.mean(stats_rel)) if stats_rel else None})
    log(f"compass: suggestions for {len(sug):,} papers")


def main():
    load()
    review_scores()
    mixed_model()
    desc_embeddings()
    description_metrics()
    critique_analysis()
    calibration()
    forecast()
    discussion()
    radar()
    utility()
    compass()
    errs = jload(os.path.join(OA, "errors.json"), {})
    log(f"analysis finished; {len(errs)} sub-analyses reported errors" + (f": {list(errs)}" if errs else ""))


if __name__ == "__main__":
    main()
