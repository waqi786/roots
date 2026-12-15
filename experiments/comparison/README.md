# 🔀 Three-way comparison

Baseline (w_sem 0.75) vs w_sem 0.5 vs level-aware prompt. Every number is read from a file; nothing is typed by hand.

```bash
python experiments/comparison/make_comparison.py        # tables, significance tests, figures (a few seconds)
python experiments/comparison/make_new_viewer_template.py  # new_viewer_template.html from src/atlas_template.html
python experiments/comparison/build_new_viewer.py         # results/viewer/new_roots_viewer.html
```

| File | What it holds |
|:---|:---|
| `headline_comparison.csv` | 33 headline metrics for the three runs, each with its source file and direction (higher/lower) |
| `per_level_comparison.csv` | faithfulness (with 95% CI), entailment, outsider fit, specificity, informativeness per tree level |
| `description_length_by_level.csv` | words per description at writing time, and the share of level-aware texts that changed |
| `significance_tests.csv` | paired bootstrap over topics (baseline vs level-aware, same tree) and two-proportion z tests for navigation |
| `figures/` | `cmp01`-`cmp07`, 900 dpi PNG + vector PDF |
| `data/<run>/` | the exact input files copied from the cluster (results.json, stage-s04/s05/s08 tables, tree MD5) |
| `make_new_viewer_template.py`, `new_viewer_dashboards.js`, `new_viewer_template.html` | the new viewer: atlas template + run switcher, Compare tab and the two dashboards |
| `build_new_viewer.py` | packs the three runs (paper texts stored once) and all dashboard data into one offline file |

**Fairness rule.** Stage s14 (72B rewrite of the top topics) finished for the baseline and w_sem 0.5 but not for the
level-aware run, so description and navigation numbers come from stages s04, s05 and s08 (before s14) for all three
runs. Intrusion is the exception: its s08 first pass is broken in every run (about 98% empty answers) and s14
re-scores it, so the level-aware intrusion value is marked invalid until s14 is re-run. Levels 14-16 (1-3 topics
each) are left out of averages.

<img src="figures/cmp01_key_metrics.png" width="760">
<img src="figures/cmp02_faithfulness_by_level.png" width="760">
