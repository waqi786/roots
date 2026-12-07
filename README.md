# ROOTS

**R**atings **O**ver **O**rganized **T**opic **S**entences

**ROOTS: A Critique-Aware, Navigable, Entailment-Checked Map of All 40,768 ICLR 2027 Submissions**

ROOTS maps all 40,768 reviewed ICLR 2027 submissions into an entailment-checked topic tree, links every research area to what reviewers criticise and praise across 126,315 reviews, and ships a reproducible pipeline, an interactive atlas viewer and a hash-committed acceptance forecast.

---

## What ROOTS does

| Part | What it gives you |
|---|---|
| **Topic tree** | One binary tree over every reviewed submission, built by exact maximum-weight (Blossom) matching on a hybrid semantic + keyword embedding. 16 merge levels, from 40,768 papers up to one root. |
| **Entailment-checked descriptions** | Every internal topic gets a one-sentence description written by open LLMs (best of 4 drafts), kept only if both child topics entail it, penalised if it also fits papers outside the topic, and rewritten when it fails. Top-of-tree topics are rewritten again with a 72B writer. |
| **Critique map** | Every review is tagged with 11 weakness and 8 strength categories (validated with three LLM families and inter-annotator agreement), then aggregated over the tree: for any research area you see what reviewers criticise and praise more or less than the conference average (FDR-corrected). |
| **Review science** | How criticism relates to scores, which criticisms are fixable in the rebuttal and which are fatal, what drives reviewer disagreement, why some areas score lower, whether the tree groups papers by review content better than flat clusterings or the official primary areas, and split-half replication of every area profile. |
| **Rigorous evaluation** | Flat and hierarchical baselines (k-means, balanced k-means, Ward, recursive 2-means, random), NMI / ARI / purity / dendrogram purity / Dasgupta cost, stability, word-intrusion tests, membership tests with nearest, cousin and random outsiders, LLM navigation, held-out utility tests, and a five-judge validation ladder (Qwen2.5 7B / 14B / 32B / 72B and Phi-4). |
| **Interactive atlas** | One self-contained HTML file: zoomable radial and linear tree with every paper on the bottom row, colour by any of 50+ measures (ratings, calibrated ratings, disagreement, critique shares, discussion signals, description quality), search, paper and topic panels, and a compass that suggests nearby higher-scoring framings. |
| **Pre-registered forecast** | An acceptance forecast for every active submission, committed by SHA-256 before decisions are released (see below). |

Everything runs on open-weight models served locally with vLLM. No paid API is used.

---

## Key numbers at a glance

| Metric | Value |
|---|---|
| Papers indexed | 40,768 (34,426 active + 6,342 withdrawn) |
| Reviews processed | 126,315 |
| Discussion comments | 325,786 |
| Tree levels | 16 |
| Topic nodes described | 40,767 |
| Taxonomy inter-annotator kappa (mean) | 0.587 |
| Level-1 description faithfulness | 0.944 |
| LLM navigation accuracy | 73.5% |
| Rating model R² | 0.213 |
| All 15 levels: rating signal p | < 0.001 |
| Forecast pre-registration SHA-256 | `e31c2b6c...b67e50a` |

---

## Repository structure

```
roots/
├── README.md                     # this file: overview, structure, how to run, outputs
├── LICENSE                       # MIT licence
├── requirements.txt              # Python dependencies (vLLM, pandas, networkx, scikit-learn, statsmodels, ...)
├── setup_env.sh                  # one-time setup: creates env/venv inside the project and installs requirements
├── env.sh                        # sourced by every job: sets PROJ to this folder and keeps all caches inside it
├── .gitignore                    # keeps raw data, caches, logs and generated outputs out of git
│
├── paper/
│   └── README.md                 # where the ROOTS paper draft (PDF and source) is kept; the atlas links to it
│
├── configs/
│   └── config.json               # every setting in one place: models, tree, description, evaluation and analysis parameters
│
├── data_collection/
│   └── canopy_data_collection.ipynb   # Kaggle notebook that downloads every ICLR 2027 record from the OpenReview API into one CSV
│
├── data/
│   └── raw/                      # put ICLR2027_ALL_DATA.csv here (output of the notebook above; not committed)
│
├── scripts/
│   ├── 00_preflight.sbatch       # Slurm job: installs the env, downloads models, tests every vLLM server and the Blossom solver
│   ├── run_all.sbatch            # Slurm job: the full pipeline (stages 1 to 13) with auto-save and self-resubmission
│   ├── run_v2.sbatch             # Slurm job: quality upgrades and new analyses (stages 14 to 16), re-runs figures, report, atlas, release
│   ├── atlas.sbatch              # Slurm job: rebuilds only the interactive atlas from finished results (no GPU servers)
│   └── status.sh                 # prints stage status, last log lines, LLM calls saved and queue state
│
├── preflight/
│   ├── inventory.py              # checks the raw CSV: papers, reviews, comments, statuses, eligible submissions
│   ├── vllm_test.py              # sanity test for one vLLM server: generation, yes/no probabilities, an entailment probe
│   └── blossom_bench.py          # timing benchmark of exact Blossom matching on 1k / 2k / 4k node blocks
│
├── src/
│   ├── common.py                 # shared helpers: paths, config, logging, JSON, results store, plotting style, signal handling
│   ├── llm.py                    # vLLM server manager (start, health, revive) and the cached concurrent client (gen / yes / pick)
│   ├── treelib.py                # tree utilities: Blossom matching tree, hierarchy format, LCA, level cuts, hierarchy metrics
│   ├── pipeline.py               # runs the stages in order; skips finished stages; --force re-runs named stages; 15-minute heartbeat
│   ├── fake_server.py            # tiny OpenAI-compatible stand-in for vLLM, only for offline tests (FAKE_VLLM=1)
│   ├── s01_prepare.py            # stage 1: clean paper, review and discussion tables from the raw OpenReview export
│   ├── s02_embed.py              # stage 2: MPNet + BGE semantic embeddings, keyword LSA channel, SPECTER2 independent encoder
│   ├── s03_tree.py               # stage 3: Blossom tree, robustness variants, every flat and hierarchical baseline, structure metrics
│   ├── s04_describe.py           # stage 4: entailment-checked description for every internal topic, bottom-up
│   ├── s05_evaluate.py           # stage 5: faithfulness, informativeness and membership evaluation of the descriptions
│   ├── s06_taxonomy.py           # stage 6: critique and praise tags for every review, agreement across three model families
│   ├── s07_ladder.py             # stage 7: five-judge validation ladder on the same items
│   ├── s08_extras.py             # stage 8: baseline descriptions, intrusion test, LLM navigation, critic and compass tools
│   ├── s09_analysis.py           # stage 9: all statistics (score structure, criticism model, area profiles, calibration, forecast, ...)
│   ├── s10_figures.py            # stage 10: every publication figure (900 dpi PNG + vector PDF)
│   ├── s11_viewer.py             # stage 11: basic single-file viewer
│   ├── s12_report.py             # stage 12: HTML report with every number and figure, output manifest, key tables
│   ├── s13_atlas.py              # stage 13: the full interactive ROOTS atlas (colour by 50+ measures, compass suggestions)
│   ├── s14_fixes.py              # stage 14: 72B rewrite of top topics, cousin/random outsider tests, intrusion and ladder v2
│   ├── s15_insights.py           # stage 15: fixable vs fatal criticism, disagreement, area gap decomposition, homogeneity, replication
│   ├── s16_export.py             # stage 16: builds the git-ready release (results/) and a zip of it
│   ├── atlas_template.html       # canvas template of the interactive atlas: map, search, topic numbers, Insights tab, light/dark, responsive layout
│   └── viewer_template.html      # template of the basic viewer
│
└── results/                      # published results of the full run (report, viewer, figures, tables, tree, forecast hash)
    └── README.md                 # what each results folder contains
```

Generated at run time (not in git): `data/processed/` (parquet tables, embeddings), `state/` (stage status, LLM call cache, heartbeat), `logs/` (Slurm and vLLM logs), `cache/` (model weights and library caches), `env/` (virtual environment), `outputs/` (all results before export).

---

## How to run

**Hardware used for the paper:** one node with 4 x NVIDIA A100 40 GB, 64 CPU cores, 400 GB RAM. The full pipeline takes roughly 6 hours of wall time; the v2 job a few more.

```bash
# 1. get the code
git clone https://github.com/waqi786/roots.git
cd roots

# 2. get the data: run data_collection/canopy_data_collection.ipynb on Kaggle (add your OpenReview password as the
#    Kaggle secret OR_PASS and your email in the first cell), then copy the CSV here:
cp /path/to/ICLR2027_ALL_DATA.csv data/raw/

# 3. edit the Slurm account / partition at the top of scripts/*.sbatch for your cluster

# 4. one-time setup and checks (installs the env, downloads the models, tests every server)
sbatch scripts/00_preflight.sbatch          # or, without Slurm:  bash setup_env.sh

# 5. the full pipeline in one job (saves every LLM call as it finishes and resubmits itself before the time limit)
sbatch scripts/run_all.sbatch

# 6. quality upgrades, new analyses, report, atlas and the release folder
sbatch scripts/run_v2.sbatch

# progress at any time
bash scripts/status.sh
```

Always submit from the repository root (the scripts use it as the project folder). Every stage can also be run alone:
`source env.sh && python src/pipeline.py --force s13_atlas`.

**Developer test mode:** with `FAKE_EMB=1 FAKE_VLLM=1` the pipeline uses random embeddings and the stand-in LLM server in `src/fake_server.py` instead of vLLM, which is handy for checking code changes on a small CSV without GPUs.

---

## Outputs

| Path | Contents |
|---|---|
| `outputs/report/report.html` | full report: every headline number, table and figure |
| `outputs/viewer/index.html` | the interactive ROOTS atlas (open in Chrome or Edge, desktop or phone) |
| `outputs/figures/` | all figures, 900 dpi PNG and vector PDF |
| `outputs/tables/` | key result tables as CSV |
| `outputs/analysis/results.json` | every headline number in one JSON file |
| `outputs/human_eval/` | blind human evaluation pack for descriptions and critique tags |
| `outputs/roots_results_for_repo.zip` | the release that is copied into `results/` of this repository |

---

## Pre-registered acceptance forecast

Before ICLR 2027 decisions were released, ROOTS produced an acceptance forecast for every active submission (five models, from the raw mean rating to a tree-calibrated multi-dimension model). The forecast file stays private until decisions are public; its SHA-256 is committed here:

```
e31c2b6c6d60720213e14151da08c68238c150aafbcbfc0b966b18259b67e50a
```

After decisions, the file will be published and anyone can check it with `sha256sum iclr2027_acceptance_forecast.csv`.

---

## Models

All open weights, served with vLLM: Qwen2.5-14B-Instruct (writer), Qwen2.5-32B-Instruct (judge), Qwen2.5-72B-Instruct-AWQ (top-topic writer, ladder), Qwen2.5-7B-Instruct and microsoft/phi-4 (ladder and taxonomy agreement). Encoders: all-mpnet-base-v2 (768-dim), bge-base-en-v1.5 (768-dim), SPECTER2 (768-dim). Keyword channel: TF-IDF + LSA (384-dim). Hybrid weight: w_sem = 0.75.

---

## Citation

```bibtex
@misc{roots2027,
  title  = {ROOTS: Ratings Over Organized Topic Sentences - A Critique-Aware, Navigable, Entailment-Checked Map of All 40,768 ICLR 2027 Submissions},
  author = {Anonymous},
  year   = {2026},
  note   = {https://github.com/waqi786/roots}
}
```

## Licence

Code: MIT. The ICLR 2027 submissions and reviews belong to their authors and are used here from the public OpenReview API.
