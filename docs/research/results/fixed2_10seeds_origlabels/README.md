# fixed2 population, 10 seeds, ORIGINAL CIC-IDS2017 labels (Kaggle run "xfixed3", 2026-12-13)
Intended as the corrected-label run, but the CIC inputs used on Kaggle were the ORIGINAL-label files: CIC test set
size/attack share are identical to `results/fixed2/`, and on the 5 shared seeds (W=5) E1 and E2 ROC-AUC are
identical; E6/E7 differ by at most 0.006 (thread-level numeric noise). Valid as: 10-seed version of fixed2 (original labels)
and a random-forest check (rf/, W=5 and W=10, 5 seeds). The corrected-label run must be repeated.
