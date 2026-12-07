"""Stage 16: package the results for the ROOTS GitHub repository.

Creates outputs/release/results/ (git-friendly: tables, figures at ~300 dpi + vector PDF, report, viewer, node
descriptions, critique summaries, human-evaluation pack, headline numbers, forecast hash) and a zip of it.
The forecast CSV itself is NOT included: only its SHA-256 commitment is public until decisions are out.
"""
import os, shutil, zipfile, json, time
import numpy as np
from common import PROJ, O, log, jload, jdump, res_get

REL = os.path.join(PROJ, "outputs", "release", "results")


def cp(src, dst_dir, name=None):
    if os.path.exists(src):
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy(src, os.path.join(dst_dir, name or os.path.basename(src)))
        return 1
    return 0


def main():
    if os.path.exists(REL):
        shutil.rmtree(REL)
    os.makedirs(REL)
    n = 0
    # tables
    for d, sub in [(O["tables"], "tables"), (os.path.join(O["analysis"], "insights"), "tables/insights")]:
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.endswith(".csv"):
                    n += cp(os.path.join(d, f), os.path.join(REL, sub))
    for f in ["eval_nodes.csv", "intrusion_summary.csv", "membership_tree_vs_baselines.csv", "judge_ladder_summary.csv", "judge_ladder_agreement.csv",
              "critic_summary.csv", "navigation_llm_items.csv"]:
        n += cp(os.path.join(O["eval"], f), os.path.join(REL, "tables", "evaluation"))
    for f in ["taxonomy_agreement.csv", "criticism_rating_model.csv", "node_critique_profiles.csv"]:
        n += cp(os.path.join(O["taxonomy"], f), os.path.join(REL, "tables", "taxonomy"))
    for f in ["review_scores_eta2.csv", "description_metrics.csv", "utility_heldout.csv", "mixed_model.csv", "discussion_eta2.csv",
              "navigation_embedding_by_depth.csv"]:
        n += cp(os.path.join(O["analysis"], f), os.path.join(REL, "tables", "analysis"))
    for f in ["tree_levels.csv", "structure_flat_metrics.csv", "structure_hierarchy_metrics.csv", "stability.csv", "eval_levels.json"]:
        n += cp(os.path.join(O["tree"], f), os.path.join(REL, "tables", "tree"))
    # figures: PDF as is, PNG downscaled to ~3000 px wide (about 300 dpi) to keep the repository light
    fd = os.path.join(REL, "figures")
    os.makedirs(fd, exist_ok=True)
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
    except Exception:
        Image = None
    for f in sorted(os.listdir(O["figures"])):
        p = os.path.join(O["figures"], f)
        if f.endswith(".pdf"):
            n += cp(p, fd)
        elif f.endswith(".png"):
            if Image is not None:
                im = Image.open(p)
                if im.width > 3000:
                    im = im.resize((3000, int(im.height * 3000 / im.width)), Image.LANCZOS)
                im.save(os.path.join(fd, f), optimize=True)
                n += 1
            else:
                n += cp(p, fd)
    # report, viewer, descriptions, critique summaries, human evaluation, headline numbers, forecast commitment
    n += cp(os.path.join(O["report"], "report.html"), os.path.join(REL, "report"))
    n += cp(os.path.join(O["viewer"], "index.html"), os.path.join(REL, "viewer"))
    n += cp(os.path.join(O["llm"], "descriptions.csv"), os.path.join(REL, "tree"), "topic_descriptions.csv")
    n += cp(os.path.join(O["llm"], "describe_per_level.csv"), os.path.join(REL, "tree"))
    n += cp(os.path.join(O["taxonomy"], "node_critique_summaries.json"), os.path.join(REL, "tree"))
    n += cp(os.path.join(O["tree"], "tree_main.npz"), os.path.join(REL, "tree"))
    for f in os.listdir(O["human_eval"]) if os.path.isdir(O["human_eval"]) else []:
        if "answer_key" not in f and "model_tags" not in f:   # keep the evaluation blind: answer keys stay private
            n += cp(os.path.join(O["human_eval"], f), os.path.join(REL, "human_eval"))
    n += cp(os.path.join(O["analysis"], "results.json"), REL)
    n += cp(os.path.join(O["forecast"], "SHA256.txt"), os.path.join(REL, "forecast"))
    n += cp(os.path.join(O["forecast"], "forecast_commitment.json"), os.path.join(REL, "forecast"))
    n += cp(os.path.join(PROJ, "data", "processed", "manifest.json"), REL, "data_manifest.json")
    open(os.path.join(REL, "README.md"), "w").write(
        "# ROOTS results\n\nEverything here was produced by one run of the ROOTS pipeline on all 40,768 reviewed ICLR 2027 submissions.\n\n"
        "| Folder | Contents |\n|---|---|\n"
        "| `report/report.html` | Full results report with every number and figure (open in a browser) |\n"
        "| `viewer/index.html` | Interactive ROOTS atlas (open in Chrome or Edge) |\n"
        "| `figures/` | All figures, PNG (~300 dpi) and vector PDF |\n"
        "| `tables/` | Every result table as CSV (tree, evaluation, taxonomy, analysis, insights) |\n"
        "| `tree/` | The tree (`tree_main.npz`), every topic description, per-level statistics, area critique summaries |\n"
        "| `human_eval/` | Human evaluation pack (descriptions and taxonomy) with instructions |\n"
        "| `forecast/` | SHA-256 commitment of the pre-registered acceptance forecast (the forecast file stays private until decisions) |\n"
        "| `results.json` | All headline numbers in one file |\n"
        "| `data_manifest.json` | Counts of papers, reviews and comments used |\n")
    z = os.path.join(PROJ, "outputs", "roots_results_for_repo.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(REL):
            for f in files:
                p = os.path.join(root, f)
                zf.write(p, os.path.join("results", os.path.relpath(p, REL)))
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(REL) for f in fs) / 1e6
    log(f"release: {n} files, {size:.1f} MB in {REL}; zip {z} ({os.path.getsize(z) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
