# December 16: decisions day

1. **Kaggle:** run `fetch_decisions_kaggle.py` as one notebook cell (Internet on) and download `iclr2027_decisions.csv`.
2. **Forecast:** the private file `iclr2027_acceptance_forecast.csv` (cluster: `iclr_all_papers/outputs/forecast/`) is published here once decisions are public; its SHA-256 must be `e31c2b6c6d60720213e14151da08c68238c150aafbcbfc0b966b18259b67e50a`.
3. **Score it:** `python dec16/score_forecast.py iclr2027_acceptance_forecast.csv iclr2027_decisions.csv dec16/results`
   (AUC with bootstrap CI, accuracy, precision, recall, F1, Brier, oral/spotlight AUC, and whether the tree-calibrated rating beats the raw mean).
4. **GPU:** rebuild the tree over the accepted papers only.
