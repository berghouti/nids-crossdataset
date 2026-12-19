# R0: split and leakage manifest (fixed population, Kaggle 2026-12-19)

`xdataset manifest` on the four fixed-population tables. The Kaggle dataset is still named `xfixed3` because it
was updated in place with the xfixed5 data (CIC corrected labels, CSE CNS2022 labels) without renaming; the notebook's
input check printed `inputs OK (xfixed3): 12 files, CIC corrected, CSE CNS2022`. Consistent with this, the CSE test split
has 272,659 rows, as in fixed5_cns2022 (the schedule-label fixed3 had 288,601).

Columns (see `split_manifest` in `nids/research/xdataset.py`): `within_label_temporal_order_ok` = in every
(capture, label) the last training flow starts before the first test flow; `train_after_first_test_of_capture` =
training flows starting after the first test flow (of any label) of their capture; `train_rows_with_identical_test_features`
= training rows whose features, capture and label equal a test row; `train_test_identical_incl_timestamp` = the same
including the start timestamp (0 everywhere: no flow in both splits).
