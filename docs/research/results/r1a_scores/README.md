# R1a + R1b: per-flow scores, all four representations (Kaggle, 2026-12-18/19)

R1a = W=5 and full flows; R1b = W=1 and W=10 (`early_w1/`, `early_w10/`), same configuration.

Produced by `python -m nids.research.xdataset scores` (notebook R1a in
`docs/research/revision/KAGGLE_REVISION_NOTEBOOKS.md`) on the fixed population (xfixed5, CIC corrected, CSE CNS2022
labels), ten seeds, LightGBM large (`lgbm/`) and kernel (`kernel/`, also holds the target-benign baselines
`iforest|-|seed|tb` and `robustz|-|seed|tb`). Budget per target and seed: 10,000 augmentation + 8,000 calibration
benign flows from the training period, disjoint (asserted); `budget.json` per folder.

Archived here: `thresholds.json`, `budget.json`, the `analysis_*.csv` written by
`docs/research/revision/scores_analysis.py`, and its text output `scores_analysis.txt` (the kernel/early_w5 text was
cut before the bootstrap section; `analysis_bootstrap.csv` is complete). Summary: `r1a_numbers.py` →
`r1a_numbers.txt`, `aug_vs_baselines.csv`.

Not committed (266 MB): the per-flow `scores_{target}.parquet` files. Source archive `r1a_scores.zip`,
sha256 `19fbe65e0447c2b9ae97dcf6d1023b7aed1b2beedff40742fe007c6b5723ac37`; keep it in the Kaggle output / personal
storage to rerun `scores_analysis.py`. R1b: `r1b_scores.zip`, sha256
`882188e5d916d367ff2504b58d241be0c21a759347f31c1d3b46d824b7fcc6ef`.
