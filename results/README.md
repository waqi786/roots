# ROOTS results: leaf-aware experiment (branch `leaf-aware`)

This branch holds the **leaf-aware** experiment, kept for reference. The tool and the main results use the **level-aware** run on `main`.

- Tree: leaf-aware merging (each node matched on 0.5 x its description embedding + 0.5 x the mean of its papers), w_sem = 0.75.
- Descriptions: default prompt (no level-aware guidance).
- Run finished on 18 December 2026; all 16 stages completed.

Compared with level-aware, the top labels are more specific but fit their whole branch less well (mean entailment over levels 0.40 vs 0.74), while LLM navigation accuracy is a little higher (0.74 vs 0.71). See `results.json`.
