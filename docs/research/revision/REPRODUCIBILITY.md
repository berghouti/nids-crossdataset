# Reproducing the study

The repository already holds the extraction, labelling, experiment and analysis code; this file maps the paper to it.
Raw datasets are not redistributed (licences of the dataset owners); obtain them from the original sources.

## Data
| Dataset | Source | Labels used |
|---|---|---|
| CIC-IDS2017 | Canadian Institute for Cybersecurity (raw PCAPs) | corrected labels of Engelen et al. (2021), joined by `nids.datasets` (5-tuple + start time, −2 h clock offset) |
| CSE-CIC-IDS2018 | AWS Open Data registry (raw PCAPs) | CNS2022 rules (Liu et al. 2022), `nids.datasets.cse2018_cns2022` |
| IoT-23 | Stratosphere Lab / Zenodo 10.5281/zenodo.4743746 | Zeek `conn.log.labeled` |
Excluded IoT-23 derived captures: `DEFAULT_EXCLUDE` in `nids/research/xdataset.py`.

## Pipeline (Windows/Ubuntu PC for extraction, Kaggle for training)
1. Extraction: `python -m nids.datasets.extract_local --pcaps … --labels … --out …` (tables `early_w1/5/10`, `flows`).
2. CSE relabel: `python -m nids.datasets.cse2018_cns2022 --features <schedule> --out <cns2022>`; audit:
   `--audit`; label variants: `--variant drop_attempted|add_new --schedule <schedule>`.
3. Prepare (fixed population): `python -m nids.research.xdataset prepare --features … --dataset … --table … \
   --population early_w1,early_w5,early_w10,flows --out …` (natural population: omit `--population`).
4. Kaggle runs: `docs/research/kaggle_main_xfixed5_cells.md` (E1–E7), `kaggle_e8_calibrate_cells.md` (E8),
   `reviewer_population_labels.md` (E9), `kaggle_models_10seeds_cells.md` (model families),
   `revision/KAGGLE_REVISION_NOTEBOOKS.md` (R0–R4).
5. Analysis (no training, Ubuntu `.venv`): `results/fixed5_cns2022/paper_numbers.py`, `results/e8_calibrate/e8_numbers.py`,
   `results/natural/natural_numbers.py`, `results/models_cns2022/model_numbers.py`, `revision/analyses.py`,
   `revision/scores_analysis.py`.
6. Figures: `python docs/research/paper/figures/make_figures.py`; consistency: `revision/check_numbers.py`.
7. Paper: `pdflatex main; bibtex main; pdflatex main; pdflatex main` in `docs/research/paper`.

## Fixed settings
- Seeds (order used everywhere): 1337, 7, 42, 123, 2026, 11, 21, 31, 99, 2024 (E9: first five; model families: 1337, 7, 42).
- Sampling: ≤600 k benign, ≤150 k per attack label, deterministic flow-key hash; split 70/5/25 temporal per (capture, label);
  ≤400 k training / ≤300 k test rows per dataset (fixed sample with seed 1337); validation = random 15 % of training.
- Threshold: 1 % FPR on validation (source) or on target benign calibration flows (E8).
- Models: `make_model` in `xdataset.py` (LightGBM large 300 trees/63 leaves/lr 0.05/subsample 0.8/colsample 0.8,
  balanced; kernel 16 trees/depth 8/lr 0.3; RF 200 trees min leaf 5; RF/ET kernel 16 trees depth 8; logistic regression
  on signed-log standardised features; MLP and FT-Transformer in `nids/research/ftt.py`).
- Feature groups: `EARLY_GROUPS` and `FLOW_GROUP_PATTERNS` in `xdataset.py`.
- Software: `pyproject.toml` / `.venv` (Python 3.13, LightGBM, scikit-learn, pandas, pyarrow); Kaggle images as of the run dates.

## Output schemas
`results.csv` / `calibrate.csv`: experiment, train, test, model, seed, features|method, n, attack_share, pr_auc,
roc_auc, recall, fpr, precision, f1, recall_<family>, score_<label>, threshold (+ n_adapt, contamination, n_used,
n_cal_used for E8). `scores_<target>.parquet`: capture_file, first_ts_us, label, attack, one float32 column per
`model|source|seed|variant`; `thresholds.json`: `{target::column: {src, cal}}`.
