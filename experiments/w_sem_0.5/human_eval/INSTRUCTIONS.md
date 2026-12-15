# Human evaluation pack

1. `description_eval.html`: open in a browser, answer every item, download answers.csv. Compare with `description_eval_answer_key.csv` (member vs outsider papers) to get human faithfulness, outsider fit and specificity.
2. `taxonomy_check_sheet.csv`: mark 1/0 for each weakness category per review, then compute Cohen's kappa against `taxonomy_check_model_tags.csv`.
Two annotators per file give human-human agreement as an upper bound.
