"""Stage 12: HTML report with every headline number and figure, README for the folder, output manifest,
human-evaluation pack and a compact results archive."""
import os, io, json, base64, time, zipfile, html as H_
import numpy as np
import pandas as pd
from common import PROJ, CFG, SEED, D_PROC, O, log, jload, jdump, res_get, rnd, safe, clip_words

R = {}


def esc(x):
    return H_.escape(str(x))


def fmt(x, k=3):
    if x is None:
        return "-"
    if isinstance(x, (int, np.integer)):
        return f"{x:,}"
    try:
        return f"{float(x):.{k}f}"
    except Exception:
        return esc(x)


def img(name, width=1500):
    p = os.path.join(O["figures"], name + ".png")
    if not os.path.exists(p):
        return ""
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(p).convert("RGB")
        if im.width > width:
            im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "JPEG", quality=88)
        return f'<figure><img src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}"><figcaption>{name} (900 dpi PNG and PDF in outputs/figures)</figcaption></figure>'
    except Exception as e:
        return f"<p>figure {name}: {esc(e)}</p>"


def table(path, cols=None, n=40, k=3):
    if not os.path.exists(path):
        return ""
    d = pd.read_csv(path)
    if cols:
        d = d[[c for c in cols if c in d]]
    d = d.head(n)
    for c in d.columns:
        if d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda x: "" if pd.isna(x) else f"{x:.{k}f}")
    return d.to_html(index=False, border=0, classes="t", escape=True)


def kv(d, keys=None):
    if not d:
        return ""
    keys = keys or [k for k, v in d.items() if not isinstance(v, (dict, list))]
    return "<table class='t'>" + "".join(f"<tr><td>{esc(k.replace('_', ' '))}</td><td>{fmt(d.get(k))}</td></tr>" for k in keys if k in d) + "</table>"


@safe("report html")
def report():
    r = res_get()
    data, tree, ev, ds = r.get("data", {}), r.get("tree", {}), r.get("evaluation", {}), r.get("describe", {})
    S = []
    S.append(f"""<h1>ROOTS: Structuring Peer-Review Critique into an Entailment-Checked Research Taxonomy - {fmt(data.get('n_papers'))} reviewed submissions</h1>
<p class="sub">Generated {time.strftime('%Y-%m-%d %H:%M')} from the complete public OpenReview record of ICLR 2027 ({fmt(data.get('n_submissions_all'))} submissions,
{fmt(data.get('n_reviews'))} reviews, {fmt(data.get('n_comments'))} discussion comments). Every number below is computed on all eligible papers; no sampling.</p>""")
    S.append("<h2>1. Data</h2>" + kv(data))
    lv = tree.get("levels", [])
    S.append(f"""<h2>2. The Blossom research tree</h2><p>{fmt(tree.get('n_leaves'))} papers, {fmt(tree.get('n_internal'))} internal topics, {fmt(tree.get('n_levels'))} levels.
At every level nodes are paired by exact maximum-weight (Edmonds Blossom) matching on a 30-nearest-neighbour graph of hybrid semantic + keyword
centroids; levels with more than {CFG['global_max']:,} nodes are matched exactly inside balanced blocks of at most {CFG['block_max']:,} nodes (run in parallel).</p>""")
    if lv:
        S.append(pd.DataFrame(lv).to_html(index=False, border=0, classes="t"))
    S.append(img("fig01_tree_levels"))
    S.append(f"""<h2>3. Entailment-checked topic descriptions</h2><p>Root topic: <b>{esc(ds.get('root_label', ''))}</b>: {esc(ds.get('root_description', ''))}</p>""")
    S.append(kv(ds) + kv(ev))
    S.append(table(os.path.join(O["eval"], "eval_per_level.csv"), ["level", "nodes_evaluated", "mean_size", "entail_min", "faithfulness", "informativeness",
                                                                    "outsider_fit", "outsider_fit_cousin", "outsider_fit_random", "specificity_gap", "gap_random", "membership_auc",
                                                                    "membership_auc_cousin", "membership_auc_random", "dual_faithfulness", "dual_outsider_fit"]))
    S.append(img("fig02_description_quality"))
    S.append("<h2>4. Structure against human labels (primary areas, author keywords)</h2>")
    S.append(table(os.path.join(O["tree"], "structure_hierarchy_metrics.csv")))
    S.append(table(os.path.join(O["tree"], "structure_flat_metrics.csv"), ["method", "K", "NMI_area", "ARI_area", "purity_area", "keyword_jaccard_idf",
                                                                           "silhouette", "cohesion", "size_balance", "largest_share"], n=80))
    S.append(img("fig03_structure_vs_labels") + img("fig04_hierarchy_metrics"))
    S.append("<h2>5. Review scores across research areas</h2>" + kv(r.get("review_scores", {})) + kv(r.get("mixed_model", {})))
    S.append(table(os.path.join(O["analysis"], "review_scores_eta2.csv"), n=60))
    S.append(img("fig05_review_scores"))
    S.append("<h2>6. What reviewers criticise and praise</h2>" + kv(r.get("taxonomy", {})))
    S.append(table(os.path.join(O["taxonomy"], "taxonomy_agreement.csv")))
    S.append(table(os.path.join(O["taxonomy"], "criticism_rating_model.csv")))
    c = r.get("critique", {})
    S.append(f"<p>{fmt(c.get('significant_node_category_pairs'))} of {fmt(c.get('tested_pairs'))} area x category pairs are significant after Benjamini-Hochberg FDR (q < 0.05).</p>")
    if c.get("top_over_represented"):
        S.append(pd.DataFrame(c["top_over_represented"]).to_html(index=False, border=0, classes="t"))
    S.append(img("fig06_taxonomy") + img("fig07_criticism_rating") + img("fig08_area_critique_profiles"))
    S.append("<h2>7. Tree vs baselines under identical LLM protocols</h2>")
    S.append("<h3>Odd-one-out (intrusion) test, chance 0.20</h3>" + table(os.path.join(O["eval"], "intrusion_summary.csv"), n=120))
    S.append("<h3>Membership test of cluster descriptions</h3>" + table(os.path.join(O["eval"], "membership_tree_vs_baselines.csv")))
    S.append("<h3>Description metrics (area names, retrieval)</h3>" + table(os.path.join(O["analysis"], "description_metrics.csv"), n=60))
    S.append(img("fig09_intrusion") + img("fig15_critic_membership"))
    S.append("<h2>8. Judge validation ladder</h2>" + table(os.path.join(O["eval"], "judge_ladder_summary.csv")) + img("fig10_judge_ladder"))
    S.append("<h2>9. Usefulness on held-out papers</h2>" + table(os.path.join(O["analysis"], "utility_heldout.csv"), n=60))
    ex = r.get("extras", {})
    S.append(kv({k: v for k, v in ex.items() if not isinstance(v, (dict, list))}))
    S.append(table(os.path.join(O["eval"], "critic_summary.csv")))
    S.append(img("fig11_heldout_utility") + img("fig12_navigation"))
    S.append("<h2>10. Calibration, rebuttal signals, radar and robustness</h2>" + kv(r.get("calibration", {})) + kv(r.get("discussion", {})) +
             kv(r.get("radar", {})) + kv(r.get("compass", {})))
    S.append(table(os.path.join(O["tree"], "stability.csv"), n=80))
    S.append(img("fig13_stability") + img("fig14_crowdedness") + img("fig16_calibration_discussion"))
    ins = r.get("insights", {})
    if ins:
        OI = os.path.join(O["analysis"], "insights")
        S.append("<h2>11. New findings about peer review</h2>")
        S.append("<h3>Fixable vs fatal criticism</h3><p>Odds that a reviewer signals a raised score after the rebuttal, and odds of withdrawal, "
                 "given the share of reviews raising each criticism (logistic models with area fixed effects and the initial rating).</p>")
        S.append(table(os.path.join(OI, "raise_signal_logit.csv")) + table(os.path.join(OI, "withdrawal_logit.csv")) + img("fig17_fixable_vs_fatal"))
        S.append("<h3>Why research areas score differently</h3>" + table(os.path.join(OI, "area_rating_gap_decomposition.csv"),
                 ["label", "reviews", "rating_gap", "explained_by_critiques"]) + img("fig18_area_gap_decomposition"))
        S.append("<h3>Most divisive criticism (reviewer disagreement)</h3>" + table(os.path.join(OI, "disagreement_model.csv")))
        S.append("<h3>Review content follows research areas, and replicates</h3>" + table(os.path.join(OI, "critique_profile_split_half.csv")) +
                 img("fig19_critique_homogeneity_replication"))
        S.append(kv({k: v for k, v in ins.items() if not isinstance(v, (dict, list))}))
    f = r.get("forecast", {})
    if f:
        S.append(f"""<h2>12. Pre-registered acceptance forecast</h2><p>Forecast for {fmt(f.get('rows'))} active submissions, created {esc(f.get('created_utc'))} UTC
from reviews snapshotted at {esc(f.get('review_snapshot_utc'))}. The file stays private; publish only its SHA-256 before decisions are released:</p>
<pre>{esc(f.get('sha256'))}  {esc(f.get('file'))}</pre>""")
    errs = jload(os.path.join(O["analysis"], "errors.json"), {})
    st = jload(os.path.join(PROJ, "state", "stage_status.json"), {})
    S.append("<h2>13. Run status</h2>" + "<table class='t'>" + "".join(f"<tr><td>{esc(k)}</td><td>{esc(v.get('state'))}</td><td>{fmt(v.get('minutes'), 1)} min</td></tr>" for k, v in st.items()) + "</table>")
    if errs:
        S.append("<p>Sub-analyses with errors: " + ", ".join(esc(k) for k in errs) + " (details in outputs/analysis/errors.json)</p>")
    css = """body{font-family:Segoe UI,Helvetica,Arial,sans-serif;max-width:1500px;margin:20px auto;padding:0 20px;color:#111;line-height:1.45}
h1{font-size:25px}h2{border-bottom:2px solid #000;padding-bottom:3px;margin-top:34px}.sub{color:#333}
table.t{border-collapse:collapse;margin:8px 0;font-size:12.5px}table.t td,table.t th{border:1px solid #000;padding:3px 7px}table.t th{background:#eef3fb}
figure{margin:14px 0}figure img{max-width:100%;border:1px solid #000}figcaption{font-size:11.5px;color:#333}pre{background:#f4f4f4;padding:8px;border:1px solid #000}"""
    out = os.path.join(O["report"], "report.html")
    open(out, "w").write(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>ROOTS report</title><style>{css}</style></head><body>{''.join(S)}</body></html>")
    log(f"report written: {out}")


@safe("human evaluation pack")
def human_pack():
    E = pd.read_csv(os.path.join(O["eval"], "eval_nodes.csv"))
    Rd = {r["id"]: r for r in jload(os.path.join(O["llm"], "descriptions.json"))}
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    from treelib import Hier
    Ht = Hier.load(os.path.join(O["tree"], "tree_main.npz"))
    rng = np.random.default_rng(SEED + 12)
    E = E.dropna(subset=["outsider"])
    E["band"] = pd.cut(E.level, [0, 2, 5, 8, 100], labels=False)
    pick = E.groupby("band", group_keys=False).apply(lambda g: g.sample(min(15, len(g)), random_state=SEED), include_groups=False)
    items, key = [], []
    for k, r in enumerate(pick.itertuples()):
        v = int(r.id)
        mem = Ht.leaves_of(v)
        ms = list(rng.choice(mem, min(2, len(mem)), replace=False))
        papers = [(int(m), "member") for m in ms] + [(int(r.outsider), "outsider")]
        rng.shuffle(papers)
        items.append({"item": k + 1, "description": Rd[v]["core"], "papers": [{"title": P.paper_title.iloc[i], "abstract": clip_words(P.paper_abstract.iloc[i], 120)} for i, _ in papers]})
        key.append({"item": k + 1, "node": v, "level": int(r.level), **{f"paper{j + 1}_role": t for j, (_, t) in enumerate(papers)}})
    pd.DataFrame(key).to_csv(os.path.join(O["human_eval"], "description_eval_answer_key.csv"), index=False)
    rows = "".join(f"""<div class="it"><h3>Item {it['item']}</h3><p class="d"><b>Topic statement:</b> {esc(it['description'])}</p>
<p><b>Specificity of the statement</b> (1 = vague field, 5 = precise topic): {''.join(f'<label><input type="radio" name="s{it["item"]}" value="{x}">{x}</label> ' for x in range(1, 6))}</p>""" +
                   "".join(f"""<div class="p"><b>Paper {j + 1}:</b> {esc(p['title'])}<br><span>{esc(p['abstract'])}</span><br>Does the statement describe this paper?
<label><input type="radio" name="f{it['item']}_{j + 1}" value="1">yes</label> <label><input type="radio" name="f{it['item']}_{j + 1}" value="0">no</label></div>"""
                           for j, p in enumerate(it["papers"])) + "</div>" for it in items)
    js = """function dl(){const r=[["field","value"]];document.querySelectorAll('input:checked').forEach(e=>r.push([e.name,e.value]));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([r.map(x=>x.join(',')).join('\\n')],{type:'text/csv'}));a.download='answers.csv';a.click();}"""
    open(os.path.join(O["human_eval"], "description_eval.html"), "w").write(
        f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Description evaluation</title><style>body{{font-family:Arial;max-width:950px;margin:auto;padding:16px}}
.it{{border:2px solid #000;padding:10px;margin:14px 0}}.p{{border-top:1px solid #999;padding:6px 0}}.p span{{font-size:12.5px;color:#222}}.d{{background:#eef3fb;padding:6px}}</style>
<script>{js}</script></head><body><h1>ICLR 2027 atlas: human check of topic statements</h1>
<p>For each item, judge whether the topic statement correctly describes each paper, and how specific it is. Answer independently; one paper per item may not belong.
Press the button at the end to download your answers.</p>{rows}<button onclick="dl()" style="font-size:16px;padding:8px 16px">Download answers</button></body></html>""")
    RV = pd.read_parquet(os.path.join(D_PROC, "reviews.parquet"), columns=["ridx", "critical_weaknesses"])
    TG = pd.read_parquet(os.path.join(O["taxonomy"], "review_tags.parquet"))
    from s06_taxonomy import WCATS
    smp = RV.sample(min(200, len(RV)), random_state=SEED)
    sheet = smp.assign(critical_weaknesses=smp.critical_weaknesses.map(lambda t: clip_words(t, 250)))
    for c in WCATS:
        sheet[c] = ""
    sheet.to_csv(os.path.join(O["human_eval"], "taxonomy_check_sheet.csv"), index=False)
    TG[TG.ridx.isin(smp.ridx)][["ridx"] + WCATS].to_csv(os.path.join(O["human_eval"], "taxonomy_check_model_tags.csv"), index=False)
    open(os.path.join(O["human_eval"], "INSTRUCTIONS.md"), "w").write(
        "# Human evaluation pack\n\n1. `description_eval.html`: open in a browser, answer every item, download answers.csv. "
        "Compare with `description_eval_answer_key.csv` (member vs outsider papers) to get human faithfulness, outsider fit and specificity.\n"
        "2. `taxonomy_check_sheet.csv`: mark 1/0 for each weakness category per review, then compute Cohen's kappa against `taxonomy_check_model_tags.csv`.\n"
        "Two annotators per file give human-human agreement as an upper bound.\n")
    log(f"human evaluation pack: {len(items)} description items, 200 taxonomy reviews")


@safe("readme, manifest and results archive")
def readme_manifest():
    r = res_get()
    d, t, e, tx = r.get("data", {}), r.get("tree", {}), r.get("evaluation", {}), r.get("taxonomy", {})
    f = r.get("forecast", {})
    man = []
    for root, _, files in os.walk(os.path.join(PROJ, "outputs")):
        for fn in files:
            p = os.path.join(root, fn)
            man.append({"path": os.path.relpath(p, PROJ), "mb": round(os.path.getsize(p) / 1e6, 3)})
    import shutil
    for src_, dst in [(O["tree"], "structure_flat_metrics.csv"), (O["tree"], "structure_hierarchy_metrics.csv"), (O["tree"], "stability.csv"),
                      (O["tree"], "tree_levels.csv"), (O["eval"], "eval_per_level.csv"), (O["eval"], "intrusion_summary.csv"),
                      (O["eval"], "membership_tree_vs_baselines.csv"), (O["eval"], "judge_ladder_summary.csv"), (O["eval"], "critic_summary.csv"),
                      (O["analysis"], "review_scores_eta2.csv"), (O["analysis"], "description_metrics.csv"), (O["analysis"], "utility_heldout.csv"),
                      (O["analysis"], "mixed_model.csv"), (O["taxonomy"], "taxonomy_agreement.csv"), (O["taxonomy"], "criticism_rating_model.csv"),
                      (O["llm"], "describe_per_level.csv")]:
        if os.path.exists(os.path.join(src_, dst)):
            shutil.copy(os.path.join(src_, dst), os.path.join(O["tables"], dst))
    jdump(sorted(man, key=lambda x: x["path"]), os.path.join(PROJ, "outputs", "MANIFEST.json"))
    txt = f"""# ROOTS: Structuring Peer-Review Critique into an Entailment-Checked Research Taxonomy

Hierarchical, entailment-checked map of **all {fmt(d.get('n_papers'))} reviewed ICLR 2027 submissions**
({fmt(d.get('n_active'))} active, {fmt(d.get('n_withdrawn'))} withdrawn; {fmt(d.get('n_reviews'))} reviews, {fmt(d.get('n_comments'))} discussion comments,
{fmt(d.get('n_areas'))} primary areas), built from the complete public OpenReview record.

Everything lives in this folder: data, code, environment, model cache, logs, checkpoints and outputs.

| Item | Value |
|---|---|
| Submissions in the record | {fmt(d.get('n_submissions_all'))} |
| Papers in the tree | {fmt(t.get('n_leaves'))} |
| Internal topics | {fmt(t.get('n_internal'))} |
| Tree levels | {fmt(t.get('n_levels'))} |
| Nodes evaluated by the judge | {fmt(e.get('nodes_evaluated'))} |
| Membership AUC (member vs nearest outsider) | {fmt(e.get('membership_auc_all'))} |
| Reviews tagged with the critique taxonomy | {fmt(tx.get('reviews_tagged'))} |
| Forecast SHA-256 | `{f.get('sha256', '-')}` |

## Folder structure

```
iclr_all_papers/
  env.sh                 environment (all caches point inside this folder)
  configs/config.json    every setting of the run
  data/raw/              ICLR2027_ALL_DATA.csv (complete OpenReview export)
  data/processed/        papers, reviews, discussion features, embeddings
  src/                   pipeline code (s01 ... s12, pipeline.py)
  scripts/               Slurm scripts (run_all.sbatch: one job, 15-minute checkpoints, auto-resubmission)
  state/                 stage status, LLM call cache (every call saved immediately), resubmission chain
  logs/                  job logs and vLLM server logs
  outputs/
    tree/                tree, level partitions, structure metrics, stability
    baselines/           k-means, balanced k-means, Ward, recursive 2-means, random
    llm/                 node descriptions (core, label, subtopic index)
    eval/                judge evaluation, judge ladder, intrusion, membership, navigation, critic
    taxonomy/            review tags, agreement, critique profiles, criticism-rating model, area critique summaries
    analysis/            results.json (all headline numbers), review-score analyses, utility, compass
    calibration/ forecast/ radar/
    figures/             900 dpi PNG + PDF
    viewer/index.html    interactive atlas (open in Chrome or Edge)
    report/report.html   full report with every number and figure
    human_eval/          human evaluation pack
```

## Run

```
cd <project root> && sbatch scripts/run_all.sbatch
```
The job resumes automatically after interruption; finished stages and LLM calls are never repeated.
"""
    open(os.path.join(PROJ, "README.md"), "w").write(txt)
    z = os.path.join(PROJ, "outputs", "iclr_all_papers_results.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for sub in ["report", "viewer", "figures", "tables", "analysis", "eval", "human_eval"]:  # analysis includes analysis/insights
            for root, _, files in os.walk(O[sub]):
                for fn in files:
                    if fn.endswith((".html", ".png", ".pdf", ".csv", ".json", ".md")) and "errors" not in fn:
                        p = os.path.join(root, fn)
                        zf.write(p, os.path.relpath(p, os.path.join(PROJ, "outputs")))
        for sub in ["tree", "taxonomy", "llm"]:
            for root, _, files in os.walk(O[sub]):
                for fn in files:
                    if fn.endswith((".csv",)) or fn in ("descriptions.json", "node_critique_summaries.json"):
                        p = os.path.join(root, fn)
                        zf.write(p, os.path.relpath(p, os.path.join(PROJ, "outputs")))
        zf.write(os.path.join(PROJ, "README.md"), "README.md")
    log(f"README, manifest ({len(man)} files) and {z} ({os.path.getsize(z) / 1e6:.1f} MB)")


def main():
    report()
    human_pack()
    readme_manifest()


if __name__ == "__main__":
    main()
