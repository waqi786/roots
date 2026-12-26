<div align="center">

<h1>
<br>
🌱&nbsp;&nbsp;ROOTS&nbsp;&nbsp;🌱
<br><br>
</h1>

<h3><b>R</b>atings &nbsp;<b>O</b>ver &nbsp;<b>O</b>rganized &nbsp;<b>T</b>opic &nbsp;<b>S</b>entences</h3>

<h4>Structuring Peer-Review Critique into an Entailment-Checked Research Taxonomy</h4>

<br>

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Papers](https://img.shields.io/badge/Papers-40%2C768-orange.svg?style=for-the-badge)]()
[![Reviews](https://img.shields.io/badge/Reviews-126%2C315-red.svg?style=for-the-badge)]()
[![Tree Levels](https://img.shields.io/badge/Tree_Levels-16-purple.svg?style=for-the-badge)]()
[![Models](https://img.shields.io/badge/Open--weight_only-✓-brightgreen.svg?style=for-the-badge)]()

<br>

> *ROOTS structures peer-review critique into a 16-level entailment-checked research taxonomy,*
> *linking every research area to what reviewers criticise and praise across 126,315 reviews,*
> *with a fully reproducible pipeline and a hash-committed acceptance forecast.*

<br>

[📄 Paper (draft)](https://waqi786.github.io/blossom-topic-compass/ROOTS_draft.pdf) &nbsp;·&nbsp; [🌐 Live tool](https://roots-iclr2027.vercel.app) &nbsp;·&nbsp; [🖥️ Viewer file](results/viewer/roots_viewer.html) &nbsp;·&nbsp; [📊 Results](results/) &nbsp;·&nbsp; [🖼️ Figures](results/figures/) &nbsp;·&nbsp; [🚀 Quick Start](#-how-to-run)

<br>

</div>

---

## ✨ What ROOTS Does

<table>
<tr>
<td width="50%" valign="top">

### 🌲 Topic Tree
One binary tree over every reviewed submission, built by exact maximum-weight Blossom matching on a hybrid semantic + keyword embedding. **16 merge levels**, from 40,768 papers up to one root node.

### 📝 Entailment-Checked Descriptions
Every internal topic gets a one-sentence description written by open LLMs (best of 4 drafts) with a **level-aware prompt**: a specific sub-field low in the tree, a broad area in the middle and a general theme at the top. A description is kept only if both child topics entail it, penalised if it also fits papers outside the topic, and rewritten when it fails.

### 🔍 Critique Map
Every review is tagged with **11 weakness** and **8 strength** categories (validated with three LLM families and inter-annotator agreement), then aggregated over the tree - for any research area you see what reviewers criticise and praise more or less than the conference average (FDR-corrected).

</td>
<td width="50%" valign="top">

### 📈 Review Science
How criticism relates to scores, which criticisms are fixable in rebuttal and which are fatal, what drives reviewer disagreement, why some areas score lower, and split-half replication of every area profile.

### 📐 Validated Statistics
Review tags checked across three LLM families with inter-annotator agreement, FDR-corrected area profiles, permutation tests at every tree level, a mixed model, empirical-Bayes rating calibration and **split-half replication** of every area profile.

### 🗺️ Interactive Viewer
One self-contained HTML file: zoomable radial and linear tree, **40 colour measures** (ratings, calibrated ratings, disagreement, withdrawals, critique shares), search, paper and topic panels, a compass that suggests nearby higher-scoring framings, and a **Conference insights** dashboard.

</td>
</tr>
</table>

> **No paid API used.** Everything runs on open-weight models served locally with vLLM.

---

## 📊 Key Results at a Glance

<div align="center">

| Metric | Value |
|:---|:---:|
| 📄 Papers indexed | **40,768** (34,426 active + 6,342 withdrawn) |
| 💬 Reviews processed | **126,315** |
| 🗣️ Discussion comments | **325,786** |
| 🌲 Tree levels | **16** |
| 🏷️ Topic nodes described | **40,767** |
| 🏷️ Review tags | **19** (11 weaknesses + 8 strengths) |
| 📉 Rating model R² | **0.213** |
| 📌 Rating signal at every tested level | **15 of 15**, permutation p = 0.001 |
| 🔁 Area profiles, split-half replication | **r = 0.82 to 0.98** |
| ✅ ICLR 2027 decisions | **10,895 accepted / 22,056 rejected** (33.1%) |
| 🔒 Pre-registered forecast | hash **matched**; AUC **0.914** (tree-calibrated) |

</div>

---

## 🖥️ The ROOTS Viewer

<div align="center">

| Tree view | Topic insights |
|:---:|:---:|
| <img src="assets/screenshots/viewer_tree.png" width="420"> | <img src="assets/screenshots/viewer_insights.png" width="420"> |
| **Critique heatmap** | **Reviewer disagreement** |
| <img src="assets/screenshots/viewer_heatmap.png" width="420"> | <img src="assets/screenshots/viewer_disagreement.png" width="420"> |
| **Withdrawn vs active** | **On a phone** |
| <img src="assets/screenshots/viewer_withdrawn.png" width="420"> | <img src="assets/screenshots/viewer_phone.png" width="200"> |

</div>

The viewer accompanies the ROOTS system demonstration paper. Download [`results/viewer/roots_viewer.html`](results/viewer/roots_viewer.html) and open it in Chrome, Edge, Safari or Firefox: it is one self-contained file (37 MB) that works offline, phones included.

- **Tree:** every reviewed ICLR 2027 submission in one 16-level topic tree. Click a topic to zoom into its branch, colour the tree by any of 40 measures, search titles, keywords or `#id`.
- **Side panel:** the topic's description, its path from the root, suggestions (nearby higher- and lower-rated topics and the most similar papers), every measure, and an insights view of what reviewers criticise and praise in it.
- **Conference insights:** the whole conference at once: what reviewers criticise and praise, which criticism costs rating points, which criticism the rebuttal can fix and which comes before a withdrawal, **reviewer disagreement by research area**, **withdrawn vs active papers**, and an interactive **critique heatmap** (click an area to open it on the tree).

Rebuild: `python viewer/make_viewer.py`.

---

## 📈 Hype Trend Tab

The viewer has a **Hype Trend** tab (button in the header, or the last tab of Conference insights). It shows which ICLR topics grew or shrank from ICLR 2023 to ICLR 2027, without building new topics.

- **Data:** every accepted or rejected paper of ICLR 2023, 2024, 2025 and 2026 from OpenReview (31,788 papers, `hype/fetch_iclr_past.py`), and the 32,951 accepted or rejected ICLR 2027 papers.
- **Placement:** the same rule as ROOTS-Shift for NeurIPS. Each paper goes to the level-1 topic of the ICLR 2027 tree with the highest score `0.5 · cos(paper, topic sentence) + 0.5 · cos(paper, mean of the topic's own 2027 papers)` (all-mpnet-base-v2 on "title. abstract", abstracts cut at 650 characters as in the atlas), and counts for every topic above it. ICLR 2027 papers are counted where they sit in the tree, so every count matches the tree view. As a check, a 2027 paper placed by the same rule with itself left out lands back in its own sub-field (level 8) 68% of the time, against 0.6% by chance.
- **Trends:** for every topic at every level: share of ICLR per year, slope of log2 share with a bootstrap 95% CI, a label (rising, new, stable, declining), and the **growth score** = growth in share per year.
- **Growth vs rating** (160 sub-fields, level 8, ratings z-scored within each year):

| Measure | Spearman rho | 95% CI | Noise baseline (years shuffled) |
|:---|---:|:---:|:---:|
| Growth 2026 to 2027 vs ICLR 2027 rating | **-0.27** | -0.43 to -0.12 | -0.17 to 0.15 |
| 5-year growth score vs ICLR 2027 rating | **-0.16** | -0.31 to -0.01 | -0.14 to 0.18 |

  Sub-fields that grew faster got lower ratings, both over the last year and over five years. Inside one sub-field over the years, share and rating do not move together (median rho 0.05, noise -0.10 to 0.10).
- **Topic Flow page:** `results/viewer/stacked.html` (built by `viewer/make_stacked.py`) is the full ROOTS-Shift style Topic Flow page for ICLR 2023-2027: stacked or stream chart you can open area by area down the tree, coloured by review score by default (green = higher), with sub-topic names joined to their areas by a line, Who grew, Growth vs rating, Browse topics and Guide. Put it next to the viewer as `stacked.html`; the viewer and every five-year trend curve link to it, and its tree links open the viewer in a new tab.
- **In the tab:** the fastest growing and declining topics with a sparkline and growth score, a Topic Flow stacked area chart of where ICLR papers went (about 4, 8 or 16 areas; tap an area to open the topics inside it, with a path to go back, share inside or share of ICLR, colour by topic or by trend), one scatter of growth against rating, a search box for a topic or a paper title, and a deep link: `?paper=<OpenReview id>` opens the trend of that paper's topic. Selecting a topic on the tree also shows how its sub-topics moved from 2023 to 2027.
- **On the tree:** select any topic (or a paper) and press **Five-year trend** to see its share of ICLR from 2023 to 2027, the papers per year, its label and growth score, and a rough damped-trend guess for 2028 (as in ROOTS-Shift). For a paper, the curve is for its smallest topic with at least 50 papers in 2027.
- **Files:** code in `hype/` (fetch, embed, place and analyse, figures), results in `results/hype/` (tab data, penalty tables, topic trends, all placements, 900-dpi figures).

<p align="center"><img src="results/hype/figures/fig_hype_stacked_area.png" width="95%" alt="Where ICLR papers went, 2023 to 2027"></p>

## 🔄 Pipeline Overview

<div align="center">

![ROOTS Pipeline](assets/pipeline.png)

</div>

---

## 🗂️ Repository Structure

```
roots/
│
├── 📄 README.md                        this file
├── 📜 LICENSE                          MIT licence
├── 📦 requirements.txt                 Python dependencies
├── ⚙️  setup_env.sh                    one-time setup (venv + pip install)
├── 🔧 env.sh                           sourced by every job: sets PROJ path
│
├── 📁 configs/
│   └── config.json                     every setting in one place
│
├── 📁 data_collection/
│   └── roots_data_collection.ipynb    Kaggle notebook: OpenReview → CSV
│
├── 📁 data/
│   └── raw/                            put ICLR2027_ALL_DATA.csv here
│
├── 📁 scripts/
│   ├── 00_preflight.sbatch             Slurm: install env, test servers
│   ├── run_all.sbatch                  Slurm: full pipeline (stages 1-13)
│   ├── run_v2.sbatch                   Slurm: quality upgrades (stages 14-16)
│   ├── atlas.sbatch                    Slurm: rebuild the viewer only (no GPU)
│   └── status.sh                       print stage status + last log lines
│
├── 📁 src/
│   ├── common.py                       shared helpers: paths, config, logging
│   ├── llm.py                          vLLM manager + cached concurrent client
│   ├── treelib.py                      Blossom tree, hierarchy metrics, LCA
│   ├── pipeline.py                     stage runner with 15-min auto-resubmit
│   ├── fake_server.py                  stand-in LLM for offline tests
│   ├── s01_prepare.py                  clean paper/review/discussion tables
│   ├── s02_embed.py                    MPNet + BGE + LSA + SPECTER2
│   ├── s03_tree.py                     Blossom tree + baselines + metrics
│   ├── s04_describe.py                 entailment-checked topic descriptions
│   ├── s05_evaluate.py                 faithfulness + membership evaluation
│   ├── s06_taxonomy.py                 11 weakness + 8 strength tags per review
│   ├── s07_ladder.py                   five-judge validation ladder
│   ├── s08_extras.py                   intrusion, navigation, critic, compass
│   ├── s09_analysis.py                 all statistics + calibration + forecast
│   ├── s10_figures.py                  all figures (900dpi PNG + vector PDF)
│   ├── s12_report.py                   full HTML report
│   ├── s13_atlas.py                    interactive viewer (colour measures)
│   ├── s14_fixes.py                    72B top-topic rewrite + extended tests
│   ├── s15_insights.py                 fixability, disagreement, replication
│   ├── s16_export.py                   git-ready release zip
│   ├── atlas_template.html             viewer canvas template
│   └── viewer_template.html            basic viewer template
│
├── 📁 extra_visuals/                   critique heatmap (script + 900 dpi figure)
│
├── 📁 assets/
│   ├── pipeline.png                    pipeline diagram
│   └── screenshots/                    viewer screenshots
│
├── 📁 paper/                           ROOT_DRAFT.pdf: the system demonstration paper (draft)
│
├── 📁 viewer/
│   ├── make_viewer.py                  builds results/viewer/roots_viewer.html
│   ├── dashboards.js                   Conference insights dashboard
│   └── data/                           viewer data used by the build
│
└── 📁 results/                         published outputs (committed to git)
    ├── viewer/roots_viewer.html        🌐 interactive ROOTS viewer
    ├── figures/                        🖼️  all figures (900dpi PNG + PDF)
    ├── tables/                         📋 result tables as CSV
    ├── tree/                           🌲 tree + all topic descriptions
    ├── forecast/                       🔒 SHA-256 of the acceptance forecast
    ├── results.json                    every headline number
    └── README.md                       what each folder contains
```

---

## 🚀 How to Run

### Prerequisites
- 4 × NVIDIA A100 40GB (or equivalent), 64 CPU cores, 400GB RAM
- Slurm cluster
- Python 3.10+

### Steps

**1. Clone the repository**
```bash
git clone https://github.com/waqi786/roots.git
cd roots
```

**2. Get the data** - run `data_collection/roots_data_collection.ipynb` on Kaggle
```bash
# Add your OpenReview password as Kaggle secret OR_PASS and email in first cell
# Then copy the output CSV:
cp /path/to/ICLR2027_ALL_DATA.csv data/raw/
```

**3. Configure your cluster**
```bash
# Edit Slurm account / partition at the top of each sbatch file
nano scripts/run_all.sbatch
```

**4. One-time setup**
```bash
# Installs the env, downloads models, tests every vLLM server
sbatch scripts/00_preflight.sbatch

# Without Slurm:
bash setup_env.sh
```

**5. Run the full pipeline**
```bash
# Saves every LLM call as it finishes; self-resubmits before time limit
sbatch scripts/run_all.sbatch
```

**6. Quality upgrades + final viewer + release**
```bash
sbatch scripts/run_v2.sbatch
```

**7. Check progress any time**
```bash
bash scripts/status.sh
```

> **Single stage:** `source env.sh && python src/pipeline.py --force s13_atlas`
>
> **Developer test mode:** `FAKE_EMB=1 FAKE_VLLM=1` - random embeddings + stand-in LLM, no GPUs needed.

---

## 📦 Outputs

| Path | Contents |
|:---|:---|
| `outputs/report/report.html` | Full report: every headline number, table and figure |
| `outputs/viewer/index.html` | Interactive ROOTS viewer (published here as `results/viewer/roots_viewer.html`, built by `viewer/make_viewer.py`) |
| `outputs/figures/` | All figures, 900dpi PNG and vector PDF |
| `outputs/tables/` | Key result tables as CSV |
| `outputs/analysis/results.json` | Every headline number in one JSON file |
| `outputs/human_eval/` | Blind human evaluation pack |
| `outputs/roots_results_for_repo.zip` | Release copied into `results/` |

---

## 🤖 Models Used

<div align="center">

| Role | Model | Dim |
|:---|:---|:---:|
| Topic writer | Qwen2.5-14B-Instruct | - |
| Judge | Qwen2.5-32B-Instruct | - |
| Top-topic writer + ladder | Qwen2.5-72B-Instruct-AWQ | - |
| Ladder + taxonomy | Qwen2.5-7B-Instruct, microsoft/phi-4 | - |
| Semantic encoder | all-mpnet-base-v2 | 768 |
| Semantic encoder | bge-base-en-v1.5 | 768 |
| Independent encoder | SPECTER2 | 768 |
| Keyword channel | TF-IDF + Truncated SVD (LSA) | 384 |

**Hybrid weight:** w_sem = 0.75 (semantic) · w_kw = 0.25 (keyword)

All models served locally with **vLLM** - no paid API at any stage.

</div>

---

## 🔒 Pre-registered Acceptance Forecast

ROOTS made a prediction of which ICLR 2027 submissions would be accepted **before any decision was public**, saved it as one file, and published only the SHA-256 hash of that file. When the decisions are out, the file is released and anyone can check two separate things: that it is the same file (the hash) and how good the prediction was (accuracy metrics).

### What it predicts

For every paper in the forecast, five scores, and for each score:

| Column | Meaning |
|:---|:---|
| `<model>` | the score itself (higher = more likely to be accepted) |
| `<model>_predict_accept` | `1` if the paper is in the top 32% of that score, else `0` |
| `<model>_p_accept` | a smooth 0 to 1 version of the same ranking: a logistic curve that is exactly 0.5 at the top-32% cut-off. It is a **ranking score, not a calibrated probability** |

Each row also has `forum` (OpenReview id) and `paper_number`. The file holds no review text and no reviewer or author information.

### Which papers and data

- **Papers:** the **34,426** submissions that were *Active / under review* in the snapshot. The 6,342 papers already withdrawn at that time are not in the forecast.
- **Data:** only the public OpenReview reviews in the snapshot of **19 November 2026, 22:31 UTC** (review ratings, reviewer confidence and the soundness, presentation and informativeness scores) plus the ROOTS topic tree built from the papers' own text. No decision of any kind was available, and no weight was fitted to outcomes.
- **Created:** 30 November 2026, 17:16 UTC (stage `s09`, function `forecast()` in [`src/s09_analysis.py`](src/s09_analysis.py)).

### The five models

| Model | Score |
|:---|:---|
| **M1** raw mean | mean review rating |
| **M2** confidence-weighted | mean rating, each review weighted by the reviewer's confidence |
| **M3** tree-calibrated | the raw mean pulled toward the mean of the paper's ROOTS topic (tree level 7, 319 topics) by empirical Bayes: papers with few or noisy reviews borrow strength from similar papers |
| **M4** multi-dimension | z(rating) + 0.5 z(soundness) + 0.25 z(presentation) + 0.25 z(informativeness) - 0.25 z(rating spread); weights fixed by hand before decisions |
| **M5** multi-dimension + tree | M4 with the same tree-based empirical-Bayes calibration as M3 |

M1 and M2 are the usual ways to rank papers by their reviews; M3 and M5 add what ROOTS knows about each paper's research topic.

### The assumed acceptance rate (32%)

The forecast has to turn scores into accept / reject, so it assumes that **32% of the forecast papers will be accepted** (about ICLR's usual rate; set by `assumed_accept_rate` in [`configs/config.json`](configs/config.json)). For each model, the 32% of papers with the highest score get `predict_accept = 1`, and the cut-off is the 0.5 point of `p_accept`. This number only sets the cut-off: it is not a prediction of the real acceptance rate. If the real rate turns out different, the yes / no columns are judged at the wrong cut-off, but the ranking (and so the AUC) is unaffected. Papers tied exactly at the cut-off are all marked `1`, so a model can mark slightly more than 32%.

### How the hash makes the forecast checkable

SHA-256 turns a file into a 64-character fingerprint. Changing even one byte gives a completely different fingerprint, and it is practically impossible to make a different file with the same fingerprint. So publishing the hash first fixes the exact file without showing its contents.

| Step | When | What |
|:---:|:---|:---|
| 1 | 30 Nov 2026 | Forecast file written once; its SHA-256 saved in [`results/forecast/SHA256.txt`](results/forecast/SHA256.txt) and [`forecast_commitment.json`](results/forecast/forecast_commitment.json). The pipeline never rewrites it: if a commitment exists, `s09` keeps it unchanged. |
| 2 | before decisions | Only the hash was published; the file stayed private. |
| 3 | 17 Dec 2026 | The original file was released unchanged in [`results/forecast/`](results/forecast/iclr2027_acceptance_forecast.csv). |
| 4 | anyone | Computes the SHA-256 of the released file and compares it with the hash below. |

**Committed hash** (first recorded in this repository on 7 December 2026, re-checked against the file on the cluster on 15 December 2026):
```
e31c2b6c6d60720213e14151da08c68238c150aafbcbfc0b966b18259b67e50a  iclr2027_acceptance_forecast.csv
```

**Verify** (the output must be exactly the hash above):
```bash
sha256sum iclr2027_acceptance_forecast.csv                       # Linux
shasum -a 256 iclr2027_acceptance_forecast.csv                   # macOS
Get-FileHash -Algorithm SHA256 iclr2027_acceptance_forecast.csv  # Windows PowerShell
```
PowerShell prints the hash in capital letters; that is the same hash. The file must be checked byte for byte as released. Opening and re-saving it in Excel, or letting git change its line endings, changes the hash; [`.gitattributes`](.gitattributes) keeps git from touching it.

**Public timestamp.** [`results/forecast/SHA256.txt.ots`](results/forecast/SHA256.txt.ots) is an [OpenTimestamps](https://opentimestamps.org) proof for `SHA256.txt` (the file holding the hash above), stamped on 16 December 2026 before the decisions were public. It anchors the file in the Bitcoin blockchain, so anyone can check, without trusting us, that the hash existed by that date. Check it by dropping `SHA256.txt` and `SHA256.txt.ots` on opentimestamps.org, or with `ots verify results/forecast/SHA256.txt.ots`. The proof becomes complete a few hours after stamping, once the Bitcoin block is mined; `ots upgrade results/forecast/SHA256.txt.ots` then stores the finished proof in the file.

**Independent public records of the hash** (all made on 16 December 2026, before the ICLR 2027 decisions were public):

| Record | Time (UTC) | Who keeps it |
|:---|:---|:---|
| Public note [rentry.co/s4n3o6wd](https://rentry.co/s4n3o6wd) holding the hash line | published 16:03 | Rentry |
| Its [Wayback Machine snapshot](https://web.archive.org/web/20261216160645/https://rentry.co/s4n3o6wd) (the hash is visible in the archived page) | 16:06:45 | Internet Archive |
| OpenTimestamps proof [`SHA256.txt.ots`](results/forecast/SHA256.txt.ots) | Bitcoin block time | Bitcoin blockchain |

The Internet Archive snapshot is the simplest check: open it and compare the hash with the one above. Neither ROOTS nor its authors can change an archived snapshot or its date.

### Result (scored 17 December 2026)

The official decisions were read from OpenReview on 17 December 2026 ([`results/decisions/iclr2027_decisions.csv`](results/decisions/iclr2027_decisions.csv)) and the forecast file is now released unchanged as [`results/forecast/iclr2027_acceptance_forecast.csv`](results/forecast/iclr2027_acceptance_forecast.csv).

- **Hash check: MATCH.** The released file has SHA-256 `e31c2b6c...b67e50a`, the committed hash.
- Of the 34,426 forecast papers, **10,895 were accepted** and **22,056 rejected** (real acceptance rate **33.1%**, close to the assumed 32%); 925 were withdrawn and 540 desk-rejected after the snapshot, and 10 had no record. The **32,951** accepted or rejected papers are scored.

| Model | AUC (95% CI) | Accuracy | Precision | Recall | F1 | Brier |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| M1 raw mean | 0.914 (0.911-0.917) | 85.4% | 75.9% | 81.7% | 0.787 | 0.108 |
| M2 confidence weighted | 0.916 (0.913-0.919) | 85.4% | 77.1% | 79.7% | 0.783 | 0.106 |
| M3 tree calibrated | 0.914 (0.911-0.917) | 85.0% | 77.4% | 77.1% | 0.772 | 0.108 |
| M4 multi dimension | 0.894 (0.891-0.898) | 82.5% | 73.6% | 73.5% | 0.736 | 0.122 |
| M5 multi dimension tree calibrated | 0.894 (0.891-0.897) | 82.8% | 74.1% | 73.8% | 0.739 | 0.122 |

All five scores rank accepted above rejected papers well (AUC 0.89 to 0.92). Paired bootstrap on the AUC: M3 minus M1 = -0.0003 (95% CI -0.0012 to +0.0006); M5 minus M4 = -0.0002 (95% CI -0.0004 to -0.0000). OpenReview had not yet published oral / spotlight / poster tiers, so that AUC is not computed.

<p align="center"><img src="results/forecast/fig_forecast_roc.png" width="560" alt="ROC curves of the five pre-registered forecast models"></p>

Files: [`forecast_scores.csv`](results/forecast/forecast_scores.csv), [`forecast_summary.json`](results/forecast/forecast_summary.json), [`fig_forecast_roc.pdf`](results/forecast/fig_forecast_roc.pdf). Re-run: `python dec16/score_forecast.py results/forecast/iclr2027_acceptance_forecast.csv results/decisions/iclr2027_decisions.csv results/forecast`. The viewer shows the decisions on the tree (colour **Accepted share**) and in **Conference insights, Acceptance decisions**.

### A matching hash shows the file is unchanged, not that the forecast is right

A match proves only **integrity**: the released file is the one that existed when the hash was recorded. It says nothing about **accuracy**. Accuracy is measured separately against the real decisions with [`dec16/score_forecast.py`](dec16/score_forecast.py), which first checks the hash and then reports, for each model:

- **ROC AUC** with a 95% bootstrap interval (how well the score ranks accepted above rejected papers; independent of the 32% cut-off)
- **accuracy, precision, recall and F1** of the top-32% rule
- **Brier score** of `p_accept` (read with care: `p_accept` is a ranking score, not a calibrated probability)
- **AUC for oral / spotlight vs other accepted papers**
- **paired bootstrap tests**: does the tree help, M3 vs M1 and M5 vs M4

Only papers with a final *accept* or *reject* are scored; papers withdrawn or desk-rejected after the snapshot are counted and reported, not scored.

### What the hash alone cannot prove

- **When** it was made, on its own. The hash proves *which* file, not *when*. This repository is private, so its commit dates are not public evidence; the timing evidence is the independent public records above (Internet Archive snapshot and OpenTimestamps), which show the hash existed on 16 December 2026.
- **That no other forecast exists.** Hashing many forecasts and later revealing the best one would defeat the purpose. The pipeline writes one commitment per output folder and never replaces it. Experimental re-runs in other folders on the cluster can write forecast files of their own; those are not published and are not the pre-registered forecast. **The hash above is the only ROOTS forecast commitment.**

---

## 📖 Citation

```bibtex
@misc{ali2026roots,
  title  = {{ROOTS}: Structuring Peer-Review Critique into an
            Entailment-Checked Research Taxonomy},
  author = {Waqar Ali and Haw-Shiuan Chang},
  year   = {2026},
  note   = {System demonstration paper (draft)}
}
```

---

## 📜 Licence

**Code:** MIT. The ICLR 2027 submissions and reviews belong to their authors and are used here from the public OpenReview API.

---

## 🙏 Acknowledgements

This work was carried out under the supervision of **[Professor Haw-Shiuan Chang](https://www.linkedin.com/in/haw-shiuan-chang-95172874/)**, and I am deeply grateful for the opportunity.

The research direction, the core ideas behind the pipeline, and the confidence to tackle a problem at this scale all came from Professor Chang's guidance. Whenever I was stuck, he was generous with his time, offered clear and thoughtful feedback, and explained difficult concepts with patience and kindness. The results in this repository would simply not exist without his mentorship.

Working under Professor Chang's supervision has been one of the most valuable experiences of my academic journey. Thank you, Professor, for your trust, your encouragement, and for believing in this work. 🙏

- [Waqar Ali](https://www.linkedin.com/in/waqi786/)

---

<div align="center">

Made with 🌱 for the research community

**[⬆ Back to top](#-roots)**

</div>
