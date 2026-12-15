"""Stage 3: build the Blossom research tree for all papers, robustness variants, every flat and hierarchical baseline,
and all structure metrics (human labels: OpenReview primary areas and author keywords)."""
import os, time
import numpy as np
import pandas as pd
from collections import Counter
from sklearn.metrics import normalized_mutual_info_score as NMI, adjusted_rand_score as ARI, silhouette_score
from common import PROJ, CFG, SEED, D_PROC, O, log, jdump, jload, l2n, res_update, rnd, safe
from treelib import Hier, blossom_tree, level_partitions, from_linkage, random_tree, recursive_2means, size_entropy, \
    dendrogram_purity, kfree_iou, dasgupta

PROCS = int(os.environ.get("SLURM_CPUS_PER_TASK", os.cpu_count() or 4))
OT, OB = O["tree"], O["baselines"]


def load_vectors():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    ci = P.cidx.values
    S = np.load(os.path.join(D_PROC, "emb_semantic_corpus.npy")).astype(np.float32)[ci]
    K = np.load(os.path.join(D_PROC, "emb_keyword_corpus.npy")).astype(np.float32)[ci]
    alt = None
    pa = os.path.join(D_PROC, "emb_alt_corpus.npy")
    if os.path.exists(pa):
        alt = l2n(np.load(pa).astype(np.float32)[ci])
    return P, S, K, alt


def hybrid(S, K, w):
    return l2n(np.hstack([np.sqrt(w) * S, np.sqrt(1 - w) * K]))


def purity(lab, y):
    t = pd.crosstab(lab, y)
    return float(t.max(axis=1).sum() / len(lab))


def balanced_kmeans(X, C, seed):
    n, K = len(X), len(C)
    cap = np.full(K, n // K); cap[: n % K] += 1
    S = X @ C.T
    top = np.argsort(-S, axis=1)[:, :min(50, K)]
    best = S[np.arange(n), top[:, 0]]
    second = S[np.arange(n), top[:, 1]] if K > 1 else best
    order = np.argsort(-(best - second))
    lab = np.full(n, -1)
    for i in order:
        for c in top[i]:
            if cap[c] > 0:
                lab[i] = c; cap[c] -= 1
                break
        if lab[i] < 0:
            ok = np.where(cap > 0)[0]
            c = ok[np.argmax(S[i, ok])]
            lab[i] = c; cap[c] -= 1
    return lab


def kmeans(X, K, seed):
    import faiss
    km = faiss.Kmeans(X.shape[1], K, niter=25, nredo=1, seed=int(seed), spherical=True, verbose=False, min_points_per_centroid=1,
                      max_points_per_centroid=100000)
    km.train(X.astype(np.float32))
    _, lab = km.index.search(X.astype(np.float32), 1)
    return lab.ravel().astype(np.int64), l2n(km.centroids)


def main():
    t0 = time.time()
    P, S, Kw, alt = load_vectors()
    N = len(P)
    w = CFG["w_sem"]
    X = hybrid(S, Kw, w)
    np.save(os.path.join(D_PROC, "X_hybrid_papers.npy"), X.astype(np.float16))
    area = P.paper_primary_area.astype(str).values
    log(f"{N:,} papers, vector dim {X.shape[1]}, {PROCS} CPU processes")

    # ------------------------------------------------------------------ main tree
    if os.path.exists(os.path.join(OT, "tree_main.npz")):
        H = Hier.load(os.path.join(OT, "tree_main.npz"), "tree")
        stats = jload(os.path.join(OT, "tree_levels.json"))
        log("main tree loaded from checkpoint")
    else:
        if CFG.get("leaf_aware"):
            import leafaware
            H, stats = leafaware.build(P, X, PROCS, SEED)
        else:
            H, stats = blossom_tree(X, k=CFG["knn"], block_max=CFG["block_max"], global_max=CFG["global_max"], seed=SEED, procs=PROCS, name="tree")
        H.save(os.path.join(OT, "tree_main.npz"))
        jdump(stats, os.path.join(OT, "tree_levels.json"))
    parts = level_partitions(H)
    np.savez_compressed(os.path.join(OT, "parts_tree.npz"), **{f"L{L}": p[0] for L, p in parts.items()},
                        **{f"A{L}": p[1] for L, p in parts.items()})
    Kof = {L: int(len(np.unique(p[0]))) for L, p in parts.items()}
    pd.DataFrame(stats).assign(K=lambda d: d.level.map(Kof)).to_csv(os.path.join(OT, "tree_levels.csv"), index=False)
    res_update("tree", {"n_leaves": N, "n_internal": int(H.M - N), "n_levels": int(H.level.max()), "K_by_level": Kof,
                        "levels": stats, "build_seconds_total": float(sum(s["seconds"] for s in stats))})
    eval_levels = [L for L, k in Kof.items() if 5 <= k <= 2700]
    KS = [Kof[L] for L in eval_levels]
    jdump({"eval_levels": eval_levels, "K": KS}, os.path.join(OT, "eval_levels.json"))
    log(f"evaluation levels {eval_levels} with K = {KS}")

    # ------------------------------------------------------------------ robustness variants of the tree
    variants = {}
    vdefs = [("seed_7", X, 7, None), ("semantic_only", hybrid(S, Kw, 0.999999), SEED, None), ("keyword_heavy", hybrid(S, Kw, 0.5), SEED, None)]
    if alt is not None:
        vdefs.append(("independent_encoder", hybrid(alt, Kw, w), SEED, None))
    rng = np.random.default_rng(SEED)
    for b in range(2):
        sub = np.sort(rng.choice(N, int(0.9 * N), replace=False))
        vdefs.append((f"bootstrap90_{b + 1}", X[sub], SEED + 100 + b, sub))
    for name, Xv, sd, sub in vdefs:
        f = os.path.join(OT, f"variant_{name}.npz")
        if os.path.exists(f):
            z = np.load(f, allow_pickle=True)
            variants[name] = (Hier(int(z["N"]), z["left"], z["right"], z["level"], name), z["sub"] if "sub" in z and len(z["sub"]) else None)
            continue
        Hv, _ = blossom_tree(Xv, k=CFG["knn"], block_max=CFG["block_max"], global_max=CFG["global_max"], seed=sd, procs=PROCS, name=name, verbose=False)
        np.savez_compressed(f, N=Hv.N, left=Hv.left, right=Hv.right, level=Hv.level, sub=sub if sub is not None else np.zeros(0, dtype=int))
        variants[name] = (Hv, sub)
        log(f"variant {name} built")

    # ------------------------------------------------------------------ flat baselines at the same K
    f_parts = os.path.join(OB, "flat_partitions.npz")
    FP = dict(np.load(f_parts)) if os.path.exists(f_parts) else {}
    Xp = None
    for K in KS:
        if f"kmeans_K{K}" not in FP:
            lab, C = kmeans(X, K, SEED)
            FP[f"kmeans_K{K}"] = lab
            FP[f"kmeans_seed2_K{K}"] = kmeans(X, K, SEED + 1)[0]
            FP[f"balanced_kmeans_K{K}"] = balanced_kmeans(X, C, SEED)
            np.savez_compressed(f_parts, **FP)
            log(f"k-means / balanced k-means K={K} done")
    # Ward on a 256-d PCA of the same vectors
    f_ward = os.path.join(OB, "hier_ward.npz")
    if not os.path.exists(f_ward):
        from sklearn.decomposition import PCA
        from scipy.cluster.hierarchy import linkage
        Xp = PCA(n_components=min(256, X.shape[1]), random_state=SEED).fit_transform(X).astype(np.float64)
        t = time.time()
        Z = linkage(Xp, method="ward")
        Hw = from_linkage(Z, N, "ward")
        Hw.save(f_ward)
        log(f"Ward hierarchy built in {time.time() - t:.0f}s")
        del Z
    Hw = Hier.load(f_ward, "ward")
    f_r2 = os.path.join(OB, "hier_recursive_2means.npz")
    if not os.path.exists(f_r2):
        Hr = recursive_2means(X, SEED)
        Hr.save(f_r2)
        log("recursive 2-means hierarchy built")
    Hr = Hier.load(f_r2, "recursive_2means")
    Hrand = random_tree(N, SEED, "random")
    for L, K in zip(eval_levels, KS):
        FP[f"ward_K{K}"] = Hw.cut_k(K)
        FP[f"recursive_2means_K{K}"] = Hr.cut_k(K)
        FP[f"random_K{K}"] = np.random.default_rng(SEED + K).permutation(parts[L][0])
    np.savez_compressed(f_parts, **FP)

    # ------------------------------------------------------------------ structure metrics
    kw = P.keywords_list.tolist()
    vocab = Counter(k for ks in kw for k in ks)
    idf = {k: np.log(N / c) for k, c in vocab.items()}
    kwsets = [set(ks) for ks in kw]
    srng = np.random.default_rng(SEED)
    sil_idx = srng.choice(N, min(6000, N), replace=False)

    def flat_metrics(lab):
        lab = np.asarray(lab)
        out = {"K": int(len(np.unique(lab))), "NMI_area": NMI(area, lab), "ARI_area": ARI(area, lab), "purity_area": purity(lab, area),
               "size_balance": size_entropy(lab), "largest_share": float(np.bincount(lab).max() / len(lab))}
        # keyword overlap of random within-cluster pairs
        cnt = np.bincount(lab)
        okc = np.where(cnt >= 2)[0]
        pw = cnt[okc] * (cnt[okc] - 1.0); pw /= pw.sum()
        members = pd.Series(np.arange(N)).groupby(lab).apply(np.array).to_dict()
        cs = srng.choice(okc, 20000, p=pw)
        j1, j2 = [], []
        for c in cs:
            m = members[c]
            a, b = srng.choice(len(m), 2, replace=False)
            A, B = kwsets[m[a]], kwsets[m[b]]
            u = A | B
            if u:
                i = A & B
                j1.append(len(i) / len(u)); j2.append(sum(idf[x] for x in i) / sum(idf[x] for x in u))
        out["keyword_jaccard"] = float(np.mean(j1)) if j1 else np.nan
        out["keyword_jaccard_idf"] = float(np.mean(j2)) if j2 else np.nan
        try:
            ls = lab[sil_idx]
            out["silhouette"] = float(silhouette_score(X[sil_idx], ls, metric="cosine")) if len(np.unique(ls)) > 1 else np.nan
        except Exception:
            out["silhouette"] = np.nan
        C = np.zeros((lab.max() + 1, X.shape[1])); np.add.at(C, lab, X)
        C = l2n(C)
        out["cohesion"] = float((X * C[lab]).sum(1).mean())
        return out

    rows = []
    for L, K in zip(eval_levels, KS):
        rows.append(dict(method="tree", level=L, **flat_metrics(parts[L][0])))
        for m in ["kmeans", "balanced_kmeans", "ward", "recursive_2means", "random"]:
            rows.append(dict(method=m, level=L, **flat_metrics(FP[f"{m}_K{K}"])))
        log(f"flat metrics K={K} done")
    FM = pd.DataFrame(rows)
    FM.to_csv(os.path.join(OT, "structure_flat_metrics.csv"), index=False)

    # hierarchy metrics
    areas_u, area_inv = np.unique(area, return_inverse=True)
    AM = np.zeros((N, len(areas_u)), dtype=np.int8); AM[np.arange(N), area_inv] = 1
    topk = [k for k, c in vocab.most_common(1500) if c >= 20]
    kid = {k: i for i, k in enumerate(topk)}
    KM = np.zeros((N, len(topk)), dtype=np.int8)
    for i, ks in enumerate(kw):
        for k in ks:
            if k in kid:
                KM[i, kid[k]] = 1
    import faiss
    ix = faiss.IndexFlatIP(X.shape[1]); ix.add(X.astype(np.float32))
    Dk, Ik = ix.search(X.astype(np.float32), 16)
    np.savez_compressed(os.path.join(OT, "knn15.npz"), I=Ik[:, 1:], D=Dk[:, 1:])
    hiers = {"tree": H, "ward": Hw, "recursive_2means": Hr, "random": Hrand}
    for name in ["seed_7", "semantic_only", "keyword_heavy", "independent_encoder"]:
        if name in variants:
            hiers["tree_" + name] = variants[name][0]
    hrows = []
    for name, h in hiers.items():
        r = {"hierarchy": name, "dendrogram_purity_area": dendrogram_purity(h, area, 100000, SEED)}
        b, nl = kfree_iou(h, AM)
        r["kfree_area_macro"] = float(b.mean()); r["kfree_area_micro"] = float((b * nl).sum() / nl.sum())
        if len(topk):
            b, nl = kfree_iou(h, KM)
            r["kfree_keyword_macro"] = float(b.mean()); r["kfree_keyword_micro"] = float((b * nl).sum() / nl.sum())
        r["dasgupta"] = dasgupta(h, Ik[:, 1:], Dk[:, 1:])
        hrows.append(r)
        log(f"hierarchy metrics {name}: " + ", ".join(f"{k}={v:.4f}" for k, v in r.items() if k != "hierarchy"))
    HM = pd.DataFrame(hrows)
    rd = float(HM.loc[HM.hierarchy == "random", "dasgupta"].iloc[0])
    HM["dasgupta_vs_random"] = HM.dasgupta / rd
    HM.to_csv(os.path.join(OT, "structure_hierarchy_metrics.csv"), index=False)

    # stability: agreement of variant trees with the main tree at every evaluation level
    srows = []
    vparts = {name: level_partitions(Hv) for name, (Hv, sub) in variants.items()}
    for L, K in zip(eval_levels, KS):
        ref = parts[L][0]
        srows.append({"variant": "kmeans_seed_vs_seed (reference)", "level": L, "K": K, "NMI": NMI(FP[f"kmeans_K{K}"], FP[f"kmeans_seed2_K{K}"]),
                      "ARI": ARI(FP[f"kmeans_K{K}"], FP[f"kmeans_seed2_K{K}"])})
        for name, (Hv, sub) in variants.items():
            pv = vparts[name]
            if L not in pv:
                continue
            a = ref if sub is None else ref[sub]
            srows.append({"variant": name, "level": L, "K": K, "NMI": NMI(a, pv[L][0]), "ARI": ARI(a, pv[L][0])})
    SM = pd.DataFrame(srows)
    SM.to_csv(os.path.join(OT, "stability.csv"), index=False)

    # headline numbers
    def pick(df, m, col):
        return {int(r.K): rnd(r[col]) for _, r in df[df.method == m].iterrows()}
    res_update("structure", {
        "NMI_area": {m: pick(FM, m, "NMI_area") for m in FM.method.unique()},
        "keyword_jaccard_idf": {m: pick(FM, m, "keyword_jaccard_idf") for m in FM.method.unique()},
        "hierarchy": {r.hierarchy: {k: rnd(v) for k, v in r.items() if k != "hierarchy"} for _, r in HM.iterrows()},
        "stability_mean_NMI": SM.groupby("variant").NMI.mean().round(4).to_dict()})
    log(f"stage 3 finished in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
