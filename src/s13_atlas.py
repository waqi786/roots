"""Stage 13: the full interactive ICLR 2027 Research Atlas (canvas viewer with suggestions, colour by any measure).

Builds outputs/viewer/index.html from src/atlas_template.html. Data: tree, descriptions, evaluation, critique tags,
review scores, discussion signals and tree-local suggestions for every node (3-9 hops, top-10% similarity gate).
"""
import os, json, gzip, base64, bisect, time, shutil
import numpy as np
import pandas as pd
from common import PROJ, CFG, D_PROC, O, log, jload, l2n, res_update, rnd
from treelib import Hier


def r(x, k=4):
    try:
        x = float(x)
        return None if not np.isfinite(x) else round(x, k)
    except Exception:
        return None


def main():
    t0 = time.time()
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N, M = H.N, H.M
    R = {x["id"]: x for x in jload(os.path.join(O["llm"], "descriptions.json"), [])}
    E = pd.read_csv(os.path.join(O["eval"], "eval_nodes.csv")) if os.path.exists(os.path.join(O["eval"], "eval_nodes.csv")) else None
    crit = jload(os.path.join(O["taxonomy"], "node_critique_summaries.json"), {})
    from s06_taxonomy import WEAK, STRONG, WCATS, SCATS

    # ---------------- measures for every node (papers: own value, topics: mean over their papers) ----------------
    leaf = {
        "avg_rating": P.rating_mean.values, "var_rating": (P.rating_std.fillna(0).values ** 2), "avg_soundness": P.soundness_mean.values,
        "avg_presentation": P.presentation_mean.values, "avg_informativeness": P.informativeness_mean.values, "avg_confidence": P.confidence_mean.values,
        "withdrawn_rate": P.withdrawn.values.astype(float), "author_response": P.has_author_response.values.astype(float),
        "raise_signal": (P.sig_raise.values > 0).astype(float)}
    tp = os.path.join(O["taxonomy"], "review_tags.parquet")
    if os.path.exists(tp):
        TG = pd.read_parquet(tp)
        TG = TG[TG.parsed == 1].groupby("idx")[WCATS + SCATS].mean().reindex(range(N))
        for c in WCATS:
            leaf["crit_" + c] = TG[c].values
        for c in SCATS:
            leaf["praise_" + c[2:]] = TG[c].values
    sc = {}
    for k, v in leaf.items():
        v = np.asarray(v, dtype=float)
        ok = np.isfinite(v)
        agg = H.aggregate(np.c_[np.where(ok, v, 0.0), ok.astype(float)])
        full = np.where(agg[:, 1] > 0, agg[:, 0] / np.maximum(agg[:, 1], 1), np.nan)
        full[:N] = np.where(ok, v, np.nan)
        sc[k] = full
    e1 = np.full(M, np.nan); e2 = np.full(M, np.nan)
    for v, x in R.items():
        e1[v] = x["e1"] if x.get("e1") is not None and x["e1"] >= 0 else np.nan
        e2[v] = x["e2"] if x.get("e2") is not None and x["e2"] >= 0 else np.nan
    sc["entail1"], sc["entail2"] = e1, e2
    sc["entail_min"] = np.fmin(e1, e2)
    # extra paper-level measures (topics: mean over their papers)
    extra = {"rating_std": P.rating_std.fillna(0).values, "n_reviews": P.n_reviews.values.astype(float), "review_words": P.review_words_mean.values,
             "n_comments": P.n_comments.values.astype(float), "author_latency_h": P.author_latency_h_median.values,
             "keep_signal": (P.sig_keep.values > 0).astype(float), "reviewer_engaged": (P.n_reviewer_comments.values > 0).astype(float),
             "abstract_words": P.paper_abstract_words.values.astype(float),
             "edited_reviews": (P.n_edited_reviews.values / np.maximum(P.n_reviews.values, 1)).astype(float)}
    cal = os.path.join(O["calibration"], "calibrated_scores.csv")
    if os.path.exists(cal):
        cs = pd.read_csv(cal).set_index("idx").reindex(range(N))
        extra["calibrated_rating"] = cs.calibrated_tree.values
    crowd = os.path.join(O["radar"], "crowdedness.csv")
    if os.path.exists(crowd):
        cw = pd.read_csv(crowd).set_index("idx").reindex(range(N))
        extra["crowdedness"] = cw.density_z.values
    for k, v in extra.items():
        v = np.asarray(v, dtype=float); ok = np.isfinite(v)
        agg = H.aggregate(np.c_[np.where(ok, v, 0.0), ok.astype(float)])
        full = np.where(agg[:, 1] > 0, agg[:, 0] / np.maximum(agg[:, 1], 1), np.nan); full[:N] = np.where(ok, v, np.nan)
        sc[k] = full
    sc["log2_papers"] = np.log2(np.maximum(H.size, 1)).astype(float)
    for k, col in [("faithfulness", "faithfulness"), ("desc_informativeness", "informativeness"), ("outsider_fit", "outsider_fit"),
                   ("specificity_gap", "specificity_gap"), ("outsider_fit_cousin", "outsider_fit_cousin"), ("outsider_fit_random", "outsider_fit_random"),
                   ("gap_random", "gap_random"), ("dual_faithfulness", "dual_faithfulness")]:
        a = np.full(M, np.nan)
        if E is not None and col in E:
            a[E.id.values] = E[col].values
        sc[k] = a
    labels = {"avg_rating": "Mean rating", "var_rating": "Rating disagreement (variance)", "avg_soundness": "Soundness",
              "avg_presentation": "Presentation", "avg_informativeness": "Informativeness (review score)", "avg_confidence": "Reviewer confidence",
              "withdrawn_rate": "Withdrawn share", "author_response": "Authors responded", "raise_signal": "Reviewer signals a raised score",
              "entail1": "Description entailed by child A", "entail2": "Description entailed by child B", "faithfulness": "Description fits member papers",
              "desc_informativeness": "Description captures specific problem", "outsider_fit": "Outside paper fits description (lower is better)",
              "specificity_gap": "Specificity gap (members - nearest outsider)", "entail_min": "Description entailed by both children (min)",
              "outsider_fit_cousin": "Neighbouring-branch paper fits description (lower is better)",
              "outsider_fit_random": "Random outside paper fits description (lower is better)", "gap_random": "Specificity gap (members - random outsider)",
              "dual_faithfulness": "Description + subtopic index fits member papers", "rating_std": "Rating spread within a paper (std)",
              "n_reviews": "Number of reviews", "review_words": "Review length (words)", "n_comments": "Discussion comments",
              "author_latency_h": "Author response time (hours, median)", "keep_signal": "Reviewer says they keep their score",
              "reviewer_engaged": "Reviewer replied in the discussion", "abstract_words": "Abstract length (words)",
              "edited_reviews": "Share of reviews edited after posting", "calibrated_rating": "Tree-calibrated rating (empirical Bayes)",
              "crowdedness": "Crowdedness (similarity to the 20 nearest papers, z)", "log2_papers": "Topic size (log2 papers)"}
    for c, d in WEAK:
        labels["crit_" + c] = "Criticism: " + d
    for c, d in STRONG:
        labels["praise_" + c[2:]] = "Praise: " + d
    order_keys = ["avg_rating", "calibrated_rating", "var_rating", "rating_std", "avg_soundness", "avg_presentation", "avg_informativeness",
                  "avg_confidence", "n_reviews", "review_words", "withdrawn_rate", "author_response", "author_latency_h", "n_comments",
                  "reviewer_engaged", "raise_signal", "keep_signal", "edited_reviews", "crowdedness", "abstract_words", "log2_papers"] + ["crit_" + c for c in WCATS] + ["praise_" + c[2:] for c in SCATS] + \
                 ["entail_min", "entail1", "entail2", "faithfulness", "dual_faithfulness", "desc_informativeness", "outsider_fit", "outsider_fit_cousin",
                  "outsider_fit_random", "specificity_gap", "gap_random"]
    order_keys = [k for k in order_keys if k in sc]
    reverse = [k for k in order_keys if k.startswith("crit_")] + ["withdrawn_rate", "outsider_fit", "outsider_fit_cousin", "outsider_fit_random",
                                                                  "rating_std", "author_latency_h", "crowdedness"]

    # ---------------- embeddings: papers and topic descriptions (MPNet, mean-centred) ----------------
    PE = np.load(os.path.join(D_PROC, "emb_mpnet_corpus.npy")).astype(np.float32)[P.cidx.values]
    z = np.load(os.path.join(O["analysis"], "desc_emb.npz"))
    EMB = np.zeros((M, PE.shape[1]), dtype=np.float32)
    EMB[:N] = PE
    EMB[z["ids"]] = z["E"].astype(np.float32)
    has = np.zeros(M, dtype=bool); has[:N] = True; has[z["ids"]] = True
    EMB[has] = l2n(EMB[has] - EMB[has].mean(0))
    topics = np.array([v for v in range(N, M) if has[v]])
    rng = np.random.default_rng(0)
    a_ = rng.integers(0, N, 400000); b_ = rng.choice(topics, 400000)
    samp = np.sort((EMB[a_] * EMB[b_]).sum(1))
    gate = float(np.quantile(samp, 0.90)); gate95 = float(np.quantile(samp, 0.95))
    pct = lambda s: np.searchsorted(samp, s) / len(samp)
    log(f"similarity gate (top 10% of paper-topic pairs) = {gate:.4f}")

    # ---------------- tree helpers: depth, pre-order intervals, nodes bucketed by depth ----------------
    depth = H.depth()
    pre = []
    st = [H.root]
    while st:
        v = st.pop(); pre.append(v)
        if H.left[v] >= 0:
            st.append(H.right[v]); st.append(H.left[v])
    pre = np.array(pre)
    tin = np.empty(M, dtype=np.int64); tin[pre] = np.arange(M)
    tout = tin + (2 * H.size - 1) - 1                       # binary tree: subtree of v has 2*leaves-1 nodes
    maxd = int(depth.max())
    bucket = {d: [] for d in range(maxd + 1)}               # internal nodes with embeddings, by depth, sorted by tin
    for v in pre:
        if v >= N and has[v]:
            bucket[int(depth[v])].append(int(tin[v]))
    leaf_tins = sorted(int(tin[v]) for v in range(N))
    node_at = pre                                           # position -> node
    score = sc["avg_rating"]

    def anc_list(u, k):
        out = []
        while len(out) < k and H.parent[u] >= 0:
            out.append(int(H.parent[u])); u = int(H.parent[u])
        return out

    sug = [None] * M
    t1 = time.time()
    for u in range(M):
        if not has[u]:
            sug[u] = [int(H.parent[u]) if u < N else u, r(score[H.parent[u]] if u < N else score[u]), [], [], []]
            continue
        ancs = anc_list(u, 9)
        path = [u] + ancs
        cand, dist = [], []
        for k, a in enumerate(ancs, start=1):
            prev = path[k - 1]
            s = int(H.right[a]) if int(H.left[a]) == prev else int(H.left[a])
            ds = int(depth[s])
            for d in range(max(0, 2 - k), 8 - k + 1):
                D = ds + d
                if D > maxd:
                    break
                bk = bucket[D]
                lo = bisect.bisect_left(bk, int(tin[s])); hi = bisect.bisect_right(bk, int(tout[s]))
                if hi > lo:
                    nodes = node_at[bk[lo:hi]]
                    cand.append(nodes); dist.append(np.full(len(nodes), k + 1 + d))
        base = int(H.parent[u]) if u < N else u
        bscore = score[base]
        hi_l, lo_l = [], []
        if cand:
            C = np.concatenate(cand); Dd = np.concatenate(dist)
            sims = EMB[C] @ EMB[u]
            ok = sims >= gate
            if ok.any():
                C, Dd, sims = C[ok], Dd[ok], sims[ok]
                scs = score[C]
                fin = np.isfinite(scs)
                C, Dd, sims, scs = C[fin], Dd[fin], sims[fin], scs[fin]
                o = np.argsort(-scs)
                top = list(o[:3]); bot = [j for j in np.argsort(scs)[:3] if j not in top]
                mk = lambda j: [int(C[j]), r(scs[j] - bscore), r(sims[j]), r(pct(sims[j])), int(Dd[j]), int(sims[j] < gate95)]
                hi_l = [mk(j) for j in top]; lo_l = [mk(j) for j in bot]
        # most similar papers in the surrounding branch (an ancestor with at least 64 papers)
        a = u
        while H.parent[a] >= 0 and H.size[a] < 64:
            a = int(H.parent[a])
        lo = bisect.bisect_left(leaf_tins, int(tin[a])); hi = bisect.bisect_right(leaf_tins, int(tout[a]))
        Ls = node_at[leaf_tins[lo:hi]]
        Ls = Ls[Ls != u]
        rel = []
        if len(Ls):
            s2 = EMB[Ls] @ EMB[u]
            o = np.argsort(-s2)[:5]
            sel = Ls[o]
            l = H.lca(np.full(len(sel), u), sel)
            hops = depth[u] + depth[sel] - 2 * depth[l]
            rel = [[int(sel[j]), r(s2[o[j]]), r(pct(s2[o[j]])), int(hops[j])] for j in range(len(sel))]
        sug[u] = [base, r(bscore), hi_l, lo_l, rel]
        if u % 20000 == 0 and u:
            log(f"  suggestions {u:,}/{M:,} ({time.time() - t1:.0f}s)")
    log(f"suggestions for {M:,} nodes in {time.time() - t1:.0f}s")

    # ---------------- labels and texts ----------------
    titles = P.paper_title.fillna("").astype(str).tolist()
    abstr = P.paper_abstract.fillna("").astype(str).tolist()
    label, text = [], []
    for v in range(M):
        if v < N:
            label.append(titles[v])
            t = abstr[v]
            text.append(t if len(t) <= 650 else t[:650].rsplit(" ", 1)[0] + " ... (full abstract on OpenReview)")
        else:
            x = R.get(v, {})
            core = x.get("core", ""); lab = x.get("label", "")
            label.append(f"{lab}: {core}" if lab else core)
            parts = [core]
            if x.get("index"):
                parts.append("Subtopics: " + x["index"])
            c = crit.get(str(v))
            if c and c.get("text"):
                parts.append("What reviewers say here: " + c["text"])
            text.append("\n\n".join(parts))
    smin, smax = np.nanquantile(score[N:], [0.05, 0.95])
    data = {"meta": {"model": "CANOPY · MPNet (mean-centred)", "mode": "Tree search, 3-9 hops, top 10% similarity, topic descriptions",
                     "score_field": "avg_rating", "gate": round(gate, 4), "min_score": round(float(smin), 3), "max_score": round(float(smax), 3),
                     "n_papers": int(N), "n_topics": int(M - N), "labels": {k: labels[k] for k in order_keys}, "reverse": reverse},
            "id": list(range(M)), "par": [int(x) for x in H.parent], "lev": [int(x) for x in H.level], "label": label, "text": text,
            "np": [0 if v < N else int(H.size[v]) for v in range(M)],
            "sc": {k: [r(x, 3) for x in sc[k]] for k in order_keys}, "sug": sug,
            "cmp": {"links": {"report": "../report/report.html"}, "openreview": "https://openreview.net/forum?id=",
                    "openreviewPdf": "https://openreview.net/pdf?id=", "ids": P.forum.astype(str).tolist()}}
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    b64 = base64.b64encode(gzip.compress(raw, 9)).decode()
    tpl = open(os.path.join(PROJ, "src", "atlas_template.html")).read()
    html = (tpl.replace("__NNODES__", f"{M:,}").replace("__NPAPERS__", f"{N:,}")
            .replace("__RNOTE__", f"{N:,} papers · {M - N:,} topics · colour by {len(order_keys)} measures")
            .replace("__PAPER_URL__", CFG.get("paper_url", "https://github.com/waqi786/canopy/tree/main/paper")).replace("__DATA__", b64))
    vdir = O["viewer"]
    old = os.path.join(vdir, "index.html")
    if os.path.exists(old) and not os.path.exists(os.path.join(vdir, "index_basic.html")):
        shutil.copy(old, os.path.join(vdir, "index_basic.html"))
    open(old, "w").write(html)
    n_hi = sum(1 for s in sug if s and s[2])
    res_update("viewer", {"file": "outputs/viewer/index.html", "nodes": M, "size_mb": rnd(len(html) / 1e6, 1), "measures": len(order_keys),
                          "nodes_with_suggestions": n_hi, "similarity_gate": rnd(gate)})
    log(f"atlas viewer written: {old} ({len(html) / 1e6:.1f} MB; raw data {len(raw) / 1e6:.1f} MB; {n_hi:,} nodes with topic suggestions) "
        f"in {(time.time() - t0) / 60:.1f} min")
    try:
        import s12_report
        s12_report.readme_manifest()
    except Exception as e:
        log(f"zip refresh skipped: {e}")


if __name__ == "__main__":
    main()
