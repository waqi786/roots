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

[🌐 Viewer](results/viewer/roots_viewer.html) &nbsp;·&nbsp; [📊 Results](results/) &nbsp;·&nbsp; [🖼️ Figures](results/figures/) &nbsp;·&nbsp; [🚀 Quick Start](#-how-to-run)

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
| 🔒 Forecast SHA-256 | `e31c2b6c...b67e50a` |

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

Download [`results/viewer/roots_viewer.html`](results/viewer/roots_viewer.html) and open it in Chrome, Edge, Safari or Firefox: it is one self-contained file (37 MB) that works offline, phones included.

- **Tree:** every reviewed ICLR 2027 submission in one 16-level topic tree. Click a topic to zoom into its branch, colour the tree by any of 40 measures, search titles, keywords or `#id`.
- **Side panel:** the topic's description, its path from the root, suggestions (nearby higher- and lower-rated topics and the most similar papers), every measure, and an insights view of what reviewers criticise and praise in it.
- **Conference insights:** the whole conference at once: what reviewers criticise and praise, which criticism costs rating points, which criticism the rebuttal can fix and which comes before a withdrawal, **reviewer disagreement by research area**, **withdrawn vs active papers**, and an interactive **critique heatmap** (click an area to open it on the tree).

Rebuild: `python viewer/make_viewer.py`.

---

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
│   └── canopy_data_collection.ipynb    Kaggle notebook: OpenReview → CSV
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

**2. Get the data** - run `data_collection/canopy_data_collection.ipynb` on Kaggle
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

Before ICLR 2027 decisions were released, ROOTS produced an acceptance forecast for every active submission (assumed accept rate: 32%). The forecast file stays private until decisions are public; its SHA-256 is committed here:

```
e31c2b6c6d60720213e14151da08c68238c150aafbcbfc0b966b18259b67e50a
```

After decisions, the file will be published. Anyone can verify it:
```bash
sha256sum iclr2027_acceptance_forecast.csv
```

---

## 📖 Citation

```bibtex
@misc{roots2027,
  title     = {ROOTS: Structuring Peer-Review Critique into an
               Entailment-Checked Research Taxonomy},
  author    = {Waqar Ali and Haw-Shiuan Chang},
  year      = {2026},
  note      = {https://github.com/waqi786/roots}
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
