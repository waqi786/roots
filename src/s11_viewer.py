"""Stage 11: self-contained interactive atlas viewer (one HTML file, data embedded and compressed)."""
import os, json, gzip, base64
import numpy as np
import pandas as pd
from common import PROJ, CFG, D_PROC, O, log, jload, l2n, res_update, rnd
from treelib import Hier


def r2(x, k=3):
    try:
        x = float(x)
        return None if not np.isfinite(x) else round(x, k)
    except Exception:
        return None


def get_d3():
    p = os.path.join(PROJ, "cache", "d3.v7.min.js")
    if not os.path.exists(p):
        try:
            import requests
            t = requests.get("https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js", timeout=60).text
            if len(t) > 100000:
                open(p, "w").write(t)
        except Exception as e:
            log(f"d3 download failed ({e}); the viewer will load d3 from the CDN")
    if os.path.exists(p):
        return "<script>" + open(p).read() + "</script>"
    return '<script src="https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js"></script>'


def main():
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    H = Hier.load(os.path.join(O["tree"], "tree_main.npz"), "tree")
    N, M = H.N, H.M
    X = np.load(os.path.join(D_PROC, "X_hybrid_papers.npy")).astype(np.float32)
    C = l2n(H.aggregate(X).astype(np.float32))
    R = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"), [])}
    E = pd.read_csv(os.path.join(O["eval"], "eval_nodes.csv")) if os.path.exists(os.path.join(O["eval"], "eval_nodes.csv")) else None
    crit = jload(os.path.join(O["taxonomy"], "node_critique_summaries.json"), {})
    nbs = jload(os.path.join(O["radar"], "neighbors.json"), {})
    sug = jload(os.path.join(O["analysis"], "compass_suggestions.json"), {})
    agg = H.aggregate(np.c_[P.rating_mean.values, P.withdrawn.values, P.rating_std.fillna(0).values, np.ones(N)])
    rating = agg[:, 0] / agg[:, 3]; wd = agg[:, 1] / agg[:, 3]; dis = agg[:, 2] / agg[:, 3]
    ent = np.full(M, np.nan); fa = np.full(M, np.nan); ou = np.full(M, np.nan)
    for v, r in R.items():
        e = [x for x in [r.get("e1"), r.get("e2")] if x is not None and x >= 0]
        ent[v] = min(e) if e else np.nan
    if E is not None:
        fa[E.id.values] = E.faithfulness.values; ou[E.id.values] = E.outsider_fit.values
    rep = {}
    for v in range(N, M):
        if H.size[v] >= 4:
            mem = np.array(H.leaves_of(v)) if H.size[v] <= 5000 else None
            if mem is None:
                # large nodes: representative papers of the two children's representatives
                mem = np.array(rep.get(int(H.left[v]), []) + rep.get(int(H.right[v]), []))
            rep[v] = [int(i) for i in mem[np.argsort(-(X[mem] @ C[v]))[:8]]] if len(mem) else []
    areas = sorted(P.paper_primary_area.astype(str).unique()); statuses = sorted(P.paper_status.astype(str).unique())
    num2idx = dict(zip(P.paper_number.astype(int), P.idx.astype(int)))
    extra, extra_id = [], {}
    nb_out = []
    for i in range(N):
        lst = []
        for num, title, st, s in nbs.get(str(i), []):
            j = num2idx.get(int(num))
            if j is None:
                if num not in extra_id:
                    extra_id[num] = len(extra); extra.append([int(num), title, st])
                j = -extra_id[num] - 1
            lst.append([int(j), r2(s)])
        nb_out.append(lst)
    nodes = {"parent": H.parent.tolist(), "left": H.left.tolist(), "right": H.right.tolist(),
             "level": [int(x) for x in (H.level if H.level is not None else np.zeros(M))], "size": H.size.tolist(),
             "label": ["" if v < N else R.get(v, {}).get("label", "") for v in range(M)],
             "core": ["" if v < N else R.get(v, {}).get("core", "") for v in range(M)],
             "index": ["" if v < N else R.get(v, {}).get("index", "") for v in range(M)],
             "rating": [r2(x) for x in rating], "withdrawn": [r2(x) for x in wd], "disagreement": [r2(x) for x in dis],
             "entail": [r2(x) for x in ent], "faith": [r2(x) for x in fa], "outsider": [r2(x) for x in ou],
             "rep": [rep.get(v, []) for v in range(M)]}
    leaves = {"title": P.paper_title.fillna("").astype(str).str.slice(0, 220).tolist(), "forum": P.forum.astype(str).tolist(),
              "num": P.paper_number.astype(int).tolist(), "area": [areas.index(a) for a in P.paper_primary_area.astype(str)],
              "status": [statuses.index(s) for s in P.paper_status.astype(str)], "nrev": P.n_reviews.astype(int).tolist(), "nb": nb_out}
    cats = []
    if crit:
        first = next(iter(crit.values()))
        cats = list(first["lift"].keys())
    data = {"meta": {"n_papers": N, "n_nodes": M, "root": int(H.root), "areas": areas, "statuses": statuses, "categories": cats},
            "nodes": nodes, "leaves": leaves, "crit": {k: {"text": v["text"], "lift": v["lift"]} for k, v in crit.items()},
            "sug": sug, "extra": extra}
    raw = json.dumps(data, separators=(",", ":")).encode()
    b64 = base64.b64encode(gzip.compress(raw, 9)).decode()
    tpl = open(os.path.join(PROJ, "src", "viewer_template.html")).read()
    html = tpl.replace("<!--D3-->", get_d3()).replace("__DATA__", b64)
    out = os.path.join(O["viewer"], "index.html")
    open(out, "w").write(html)
    res_update("viewer", {"file": "outputs/viewer/index.html", "nodes": M, "size_mb": rnd(len(html) / 1e6, 1)})
    log(f"viewer written: {out} ({len(html) / 1e6:.1f} MB, raw data {len(raw) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
