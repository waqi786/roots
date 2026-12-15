# 🧪 Experiments

The main ROOTS result (in [`../results/`](../results/)) uses the hybrid weight **w_sem = 0.75** and the default
description prompt. The runs below change **one thing at a time** so that its effect can be measured against
that baseline. Every run used the same 40,768 papers, the same models and the same seed (42).

| Experiment | What changes | Config | Status |
|:---|:---|:---|:---|
| **Baseline** | nothing (w_sem = 0.75, default prompt) | [`configs/config.json`](../configs/config.json) | ✅ all 16 stages done |
| **w_sem = 0.5** | equal weight for semantic and keyword channels, so a **new tree** is built | [`configs/experiments/w_sem_0.5.json`](../configs/experiments/w_sem_0.5.json) | ✅ all 16 stages done |
| **Level-aware prompt** | same tree as baseline; descriptions get level-dependent guidance (sub-field, broad area, general theme) | [`configs/experiments/level_aware.json`](../configs/experiments/level_aware.json) | ✅ stages 1-13, 15, 16 done; ⏳ s14 (optional 72B top-topic rewrite) to be re-run |
| **Leaf-aware merging** | merge similarity = alpha * cos(description) + (1 - alpha) * cos(mean leaf vector), describe and match interleaved per level (`src/leafaware.py`) | [`configs/experiments/leaf_aware.json`](../configs/experiments/leaf_aware.json) | ⏳ code ready and tested offline, GPU run next |

Each run's folder (`w_sem_0.5/`, `level_aware/`) holds its full release: tables, figures, report, tree with every
description, the atlas viewer (`viewer/old_roots_atlas_viewer_<run>.html`), the exact `config_used.json` and the
`stage_status.json` from the cluster. The side-by-side numbers are in [`comparison/`](comparison/).

## Results in one paragraph

| Metric (before any 72B rewrite) | Baseline | w_sem 0.5 | Level-aware |
|:---|:---:|:---:|:---:|
| Faithfulness, node weighted (L1-13) | 0.783 | 0.784 | **0.816** |
| Outsider fit, node weighted (lower = better) | 0.696 | **0.690** | 0.729 |
| Specificity gap, node weighted | 0.087 | **0.094** | 0.087 |
| LLM navigation accuracy | 0.735 | **0.736** | 0.711 |
| K-free area agreement of the tree | 0.230 | **0.237** | 0.230 (same tree) |

**w_sem = 0.5** builds a different tree (level-1 pairs overlap the baseline's by Jaccard 0.51 on average) but the
quality numbers hardly move. **Level-aware**, compared topic by topic on the same tree (paired bootstrap, levels 3-13,
10,187 topics): faithfulness **+0.057** [0.051, 0.063], entailment **+0.136** [0.128, 0.146], but outsider fit also
**+0.057** [0.049, 0.064], specificity gap **+0.000** [-0.008, 0.008], and navigation **-2.4 points** (p = 0.025).
The descriptions become more general, not more precise. At levels 1-2, where the prompt is unchanged, every
difference is exactly 0. Source files: `comparison/headline_comparison.csv`, `comparison/significance_tests.csv`.

## How each run is reproduced

```bash
# w_sem = 0.5: copy the config, start from an EMPTY outputs/ folder (otherwise s03 reloads the old tree)
cp configs/experiments/w_sem_0.5.json configs/config.json
sbatch scripts/run_all.sbatch

# level-aware: same tree as the baseline, only the description prompt changes
cp configs/experiments/level_aware.json configs/config.json
sbatch --export=ALL,SUMMARY_PROMPT=level_aware scripts/run_all.sbatch
```

The level-aware switch lives in `src/s04_describe.py` (`level_text`). It is off by default; it turns on when
`SUMMARY_PROMPT=level_aware` is set or the config has `"summary_prompt": "level_aware"`. Levels 1-2 keep the
default prompt. From level 3 the prompt asks for a sub-field (levels 3-5), a broad area (levels 6-8) or a general
theme (level 9 and up).

## Lessons recorded on the way

- **Tree reuse.** `s03_tree.py` loads `outputs/tree/tree_main.npz` if it exists. A first w_sem = 0.5 attempt
  therefore reused the baseline tree (identical MD5). The fix was to start from an empty `outputs/` folder; the
  real w_sem = 0.5 tree has a different MD5 and took 55 minutes to build.
- **Scaling before normalising is a no-op.** An early "leaf-aware" attempt divided centroid sums by a count before
  L2-normalising; normalisation removes any scalar factor, so the tree did not change. That attempt was dropped and
  is not reported.
- **Intrusion first pass.** The stage-s08 intrusion test cuts the 3-token answer, so about 98% of answers are empty
  in every run; stage s14 re-scores it from option probabilities. The level-aware intrusion number therefore stays
  invalid until its s14 is re-run.
- **GPU memory at s14.** When `s14_fixes` starts the 32B judge after earlier stages in the same job, GPU 0 can
  still hold memory from the previous server (CUDA out of memory). Re-running only `s14_fixes` and `s16_export` in a
  fresh job fixes it (w_sem = 0.5: 53 minutes).
