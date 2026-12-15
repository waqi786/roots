# 🧪 Experiments

The main ROOTS result (in [`../results/`](../results/)) uses the hybrid weight **w_sem = 0.75** and the default
description prompt. The runs below change **one thing at a time** so that its effect can be measured against
that baseline. Every run used the same 40,768 papers, the same models and the same seed (42).

| Experiment | What changes | Config | Status |
|:---|:---|:---|:---|
| **Baseline** | nothing (w_sem = 0.75, default prompt) | [`configs/config.json`](../configs/config.json) | ✅ all 16 stages done |
| **w_sem = 0.5** | equal weight for semantic and keyword channels, so a **new tree** is built | [`configs/experiments/w_sem_0.5.json`](../configs/experiments/w_sem_0.5.json) | ✅ all 16 stages done |
| **Level-aware prompt** | same tree as baseline; descriptions get level-dependent guidance (sub-field, broad area, general theme) | [`configs/experiments/level_aware.json`](../configs/experiments/level_aware.json) | ✅ stages 1-13, 15, 16 done; ⏳ s14 (optional 72B top-topic rewrite) to be re-run |
| **Leaf-aware merging** | merge similarity mixes node-summary text and mean leaf embedding; needs describe and match interleaved per level | - | ⏳ planned |

Each run's tables, figures, report and viewer go in `experiments/<run>/`, and the side-by-side numbers in
`experiments/comparison/`, as soon as they are exported from the cluster.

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
- **GPU memory at s14.** When `s14_fixes` starts the 32B judge after earlier stages in the same job, GPU 0 can
  still hold memory from the previous server (CUDA out of memory). Re-running only `s14_fixes` and `s16_export` in a
  fresh job fixes it (w_sem = 0.5: 53 minutes).
