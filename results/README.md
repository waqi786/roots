# ROOTS results: w_sem = 0.5 + level-aware experiment (branch `w05-level-aware`)

This branch holds the **w_sem = 0.5 + level-aware** experiment, kept for reference. The tool and the main results use the **level-aware** run (w_sem = 0.75) on `main`.

- Tree: same pipeline as `main`, with the semantic weight w_sem lowered from 0.75 to 0.5 (more weight on keywords).
- Descriptions: level-aware prompt, as on `main`.
- Run finished on 18 December 2026; all 16 stages completed.

| Path | Contents |
|:---|:---|
| `tree/` | `tree_main.npz` (the 16-level tree of this run), `topic_descriptions.csv`, `node_critique_summaries.json` |
| `figures/`, `tables/` | Figures and tables of this run |
| `results.json` | Headline numbers of this run; `experiment` holds the tree-quality evaluation, navigation and held-out utility |
| `comparison/` | Table comparing level-aware, leaf-aware and w_sem 0.5 + level-aware (PNG, Word, JSON) |
| `viewer/roots_viewer_w05_hpc.html` | Basic viewer exported by the HPC run for this tree. `roots_viewer.html` is the tool from `main` |
| `forecast/`, `decisions/` | Same as `main` (the pre-registered forecast and the official decisions) |

Compared with level-aware, middle levels are about the same or slightly better (entailment 0.697 vs 0.691, faithfulness 0.683 vs 0.677), but the top levels fit their branches less well (entailment 0.49 vs 0.72, faithfulness 0.46 vs 0.65).
