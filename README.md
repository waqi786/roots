<div align="center">

<h1>
<br>
🌱&nbsp;&nbsp;ROOTS&nbsp;&nbsp;🌱
<br><br>
</h1>

<h3><b>R</b>atings &nbsp;<b>O</b>ver &nbsp;<b>O</b>rganized &nbsp;<b>T</b>opic &nbsp;<b>S</b>entences</h3>

<h4>A Critique-Aware, Navigable, Entailment-Checked Map of All 40,768 ICLR 2027 Submissions</h4>

<br>

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Papers](https://img.shields.io/badge/Papers-40%2C768-orange.svg?style=for-the-badge)]()
[![Reviews](https://img.shields.io/badge/Reviews-126%2C315-red.svg?style=for-the-badge)]()
[![Tree Levels](https://img.shields.io/badge/Tree_Levels-16-purple.svg?style=for-the-badge)]()
[![Models](https://img.shields.io/badge/Open--weight_only-✓-brightgreen.svg?style=for-the-badge)]()

<br>

> *ROOTS maps every reviewed ICLR 2027 submission into a 16-level entailment-checked topic tree,*
> *links each research area to what reviewers criticise and praise across 126,315 reviews,*
> *and ships a fully reproducible pipeline, an interactive atlas, and a hash-committed acceptance forecast.*

<br>

[📄 Paper](#-citation) &nbsp;·&nbsp; [🌐 Interactive Atlas](results/viewer/index.html) &nbsp;·&nbsp; [📊 Results](results/) &nbsp;·&nbsp; [🚀 Quick Start](#-how-to-run)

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
Every internal topic gets a one-sentence description written by open LLMs (best of 4 drafts), kept only if both child topics entail it, penalised if it also fits papers outside the topic, and rewritten when it fails. Top-of-tree topics are rewritten with a 72B writer.

### 🔍 Critique Map
Every review is tagged with **11 weakness** and **8 strength** categories (validated with three LLM families and inter-annotator agreement), then aggregated over the tree — for any research area you see what reviewers criticise and praise more or less than the conference average (FDR-corrected).

</td>
<td width="50%" valign="top">

### 📈 Review Science
How criticism relates to scores, which criticisms are fixable in rebuttal and which are fatal, what drives reviewer disagreement, why some areas score lower, and split-half replication of every area profile.

### 📐 Rigorous Evaluation
Flat and hierarchical baselines (k-means, balanced k-means, Ward, recursive 2-means, random), NMI / ARI / purity / dendrogram purity / Dasgupta cost, stability, word-intrusion, membership tests, LLM navigation, and a **five-judge validation ladder**.

### 🗺️ Interactive Atlas
One self-contained HTML file: zoomable radial and linear tree, **50+ colour measures** (ratings, calibrated ratings, disagreement, critique shares), search, paper and topic panels, and a compass that suggests nearby higher-scoring framings.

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
| 🤝 Taxonomy inter-annotator kappa | **0.587** |
| ✅ Level-1 description faithfulness | **0.944** |
| 🧭 LLM navigation accuracy | **73.5%** |
| 📉 Rating model R² | **0.213** |
| 📌 All 15 levels: rating signal | **p < 0.001** |
| 🔒 Forecast SHA-256 | `e31c2b6c...b67e50a` |

</div>

---

## 🔄 Pipeline Overview

```
╔══════════════════════════════════════════════════════════════════════════════╗
║                          ROOTS  PIPELINE                                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                            ║
║   ┌───────────────┐                                                        ║
║   │  OpenReview   │  40,768 papers · 126,315 reviews · 325,786 comments   ║
║   │     API       │                                                        ║
║   └──────┬────────┘                                                        ║
║          │                                                                 ║
║          ▼                                                                 ║
║   ┌──────────────┐                                                         ║
║   │   Stage 1    │  Clean & merge paper / review / discussion tables       ║
║   │   Prepare    │                                                         ║
║   └──────┬───────┘                                                         ║
║          │                                                                 ║
║          ▼                                                                 ║
║   ┌──────────────────────────────────────────────────────────────────┐    ║
║   │                         Stage 2 · Embed                          │    ║
║   │                                                                   │    ║
║   │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │    ║
║   │  │  MPNet 768-dim  │  │  BGE  768-dim   │  │ SPECTER2 768-dim│  │    ║
║   │  │  (semantic)     │  │  (semantic)     │  │ (independent)   │  │    ║
║   │  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘  │    ║
║   │           │                    │                     │            │    ║
║   │           └─────── avg ────────┘           separate encoder      │    ║
║   │                     │                                             │    ║
║   │             w_sem=0.75                                            │    ║
║   │                     │                                             │    ║
║   │  ┌──────────────────┴──────────┐                                 │    ║
║   │  │   TF-IDF + LSA  384-dim     │  keyword channel (w_kw=0.25)   │    ║
║   │  └──────────────────┬──────────┘                                 │    ║
║   │                     │                                             │    ║
║   │            Hybrid embedding per paper                             │    ║
║   └─────────────────────┬────────────────────────────────────────────┘    ║
║                         │                                                  ║
║                         ▼                                                  ║
║   ┌──────────────────────────────────────────────────────────────────┐    ║
║   │                     Stage 3 · Tree                                │    ║
║   │                                                                   │    ║
║   │  kNN graph (k=30)  ──▶  Blossom maximum-weight matching          │    ║
║   │                         (exact, block-by-block)                   │    ║
║   │                              │                                    │    ║
║   │                              ▼                                    │    ║
║   │            16-level binary tree  ·  40,768 leaves                 │    ║
║   │            40,767 internal nodes  ·  K halves each level          │    ║
║   └─────────────────────┬────────────────────────────────────────────┘    ║
║                         │                                                  ║
║          ┌──────────────┼──────────────────────┐                          ║
║          │              │                       │                          ║
║          ▼              ▼                       ▼                          ║
║   ┌────────────┐ ┌────────────┐         ┌────────────────────────┐        ║
║   │  Stage 4   │ │  Stage 6   │         │       Stage 7           │        ║
║   │  Describe  │ │  Taxonomy  │         │   5-Judge Ladder        │        ║
║   │            │ │            │         │                         │        ║
║   │ Qwen2.5-   │ │ 11 weak +  │         │  7B → 14B → 32B →       │        ║
║   │ 14B writer │ │ 8 strength │         │  72B → phi-4            │        ║
║   │ best of 4  │ │ tags per   │         │                         │        ║
║   │ drafts     │ │ review     │         │  kappa = 0.587          │        ║
║   └─────┬──────┘ └────────────┘         └────────────────────────┘        ║
║         │                                                                  ║
║         ▼                                                                  ║
║   ┌────────────┐                                                           ║
║   │  Stage 5   │  Faithfulness · Informativeness · Membership             ║
║   │  Evaluate  │  Level-1 faithfulness = 0.944                            ║
║   └─────┬──────┘                                                           ║
║         │                                                                  ║
║         ▼                                                                  ║
║   ┌──────────────────────────────────────────────────────────────────┐    ║
║   │                     Stage 9 · Analysis                            │    ║
║   │                                                                   │    ║
║   │  Score structure · Criticism model · Area profiles               │    ║
║   │  Empirical-Bayes calibration · Acceptance forecast               │    ║
║   │  Mixed models · FDR correction · Split-half replication          │    ║
║   └─────────────────────┬────────────────────────────────────────────┘    ║
║                         │                                                  ║
║          ┌──────────────┼─────────────────────┐                           ║
║          ▼              ▼                      ▼                           ║
║   ┌────────────┐ ┌────────────┐        ┌──────────────────────────┐       ║
║   │  Stage 10  │ │  Stage 12  │        │       Stage 13            │       ║
║   │  Figures   │ │   Report   │        │   Interactive Atlas       │       ║
║   │  900dpi    │ │   HTML     │        │   37MB self-contained     │       ║
║   │  PNG+PDF   │ │            │        │   50+ colour measures     │       ║
║   └────────────┘ └────────────┘        │   search + compass        │       ║
║                                        └──────────────────────────┘       ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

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
│   ├── atlas.sbatch                    Slurm: rebuild atlas only (no GPU)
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
│   ├── s13_atlas.py                    interactive atlas (50+ colour measures)
│   ├── s14_fixes.py                    72B top-topic rewrite + extended tests
│   ├── s15_insights.py                 fixability, disagreement, replication
│   ├── s16_export.py                   git-ready release zip
│   ├── atlas_template.html             atlas canvas template
│   └── viewer_template.html            basic viewer template
│
├── 📁 paper/
│   └── README.md                       paper draft location + build notes
│
└── 📁 results/                         published outputs (committed to git)
    ├── viewer/index.html               🌐 interactive ROOTS atlas
    ├── report/report.html              📊 full results report
    ├── figures/                        🖼️  all publication figures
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

**2. Get the data** — run `data_collection/canopy_data_collection.ipynb` on Kaggle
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

**6. Quality upgrades + final atlas + release**
```bash
sbatch scripts/run_v2.sbatch
```

**7. Check progress any time**
```bash
bash scripts/status.sh
```

> **Single stage:** `source env.sh && python src/pipeline.py --force s13_atlas`
>
> **Developer test mode:** `FAKE_EMB=1 FAKE_VLLM=1` — random embeddings + stand-in LLM, no GPUs needed.

---

## 📦 Outputs

| Path | Contents |
|:---|:---|
| `outputs/report/report.html` | Full report: every headline number, table and figure |
| `outputs/viewer/index.html` | Interactive ROOTS atlas (open in Chrome or Edge) |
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
| Topic writer | Qwen2.5-14B-Instruct | — |
| Judge | Qwen2.5-32B-Instruct | — |
| Top-topic writer + ladder | Qwen2.5-72B-Instruct-AWQ | — |
| Ladder + taxonomy | Qwen2.5-7B-Instruct, microsoft/phi-4 | — |
| Semantic encoder | all-mpnet-base-v2 | 768 |
| Semantic encoder | bge-base-en-v1.5 | 768 |
| Independent encoder | SPECTER2 | 768 |
| Keyword channel | TF-IDF + Truncated SVD (LSA) | 384 |

**Hybrid weight:** w_sem = 0.75 (semantic) · w_kw = 0.25 (keyword)

All models served locally with **vLLM** — no paid API at any stage.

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
  title  = {ROOTS: Ratings Over Organized Topic Sentences -
             A Critique-Aware, Navigable, Entailment-Checked
             Map of All 40,768 ICLR 2027 Submissions},
  author = {Anonymous},
  year   = {2026},
  note   = {https://github.com/waqi786/roots}
}
```

---

## 📜 Licence

**Code:** MIT. The ICLR 2027 submissions and reviews belong to their authors and are used here from the public OpenReview API.

---

<div align="center">

Made with 🌱 for the research community

**[⬆ Back to top](#-roots)**

</div>
