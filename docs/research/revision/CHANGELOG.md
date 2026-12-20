# Changelog (revision 2, second review)

## Revision checklist, 80 items (2026-12-20, no retraining)
- E12 audit: degenerate (constant per-seed difference) comparisons flagged and tested with the exact sign test in
  `e12_matched_fpr.py` and `r1a_numbers.py` (4 of 144 and 1 of 192); counts unchanged.
- New `revision/e11_recall_change.py` (S11): seed and capture-day intervals of the E11 recall change and common-mix
  family recall, from the R6a/R6b score files; new Table `tab:chrono`.
- New Table `tab:budgets`; Table 16 with the ≥300-record denominator and achieved FPR; DoS stage counts; dedup key;
  caps; reopen branch; zero-window TCP condition; seed scope (E3–E5); threshold rule; Extra Trees bootstrap; causal
  wording removed (source attacks, contamination, weights, SHAP, termination); CIC test-set sizes across label releases;
  Layeghy & Portmann and Sarhan et al. added; Guida range removed; XDP artefacts listed; ID map; PDF metadata.
- Figures: colour bar on Fig. 2; Fig. 4 side labels. check_numbers 80/80; paper 32 pages.

## Fourth review (2026-12-20, text only)
- Ranking-stability claim limited to CSE and W=5; E vs D wording; S5 arithmetic (−0.053); IPv4-options assumption;
  `win_init_bwd = 0` interpretation; Sec. 4.5 wording; contiguous experiment numbering (E16, E17) and seed counts;
  check_numbers 64/64.

## Third review (2026-12-20, text only)
- Sec. 7 E11 paragraph rewritten with matched-FPR recall (CIC and IoT-23 drop under the chronological split); abstract,
  conclusion, Discussion and Threats qualified; label interaction called an observed pattern; Table labelvar rebuilt
  (A–F, S→I and Δos for all); Fig. 1 natural path; Sec. 3.4/3.5 fixed; 0.8% end-to-end; check_numbers 63/63.

## R6d results (2026-12-20)
- `results/r4_labelvar/{both,hdr40}_*.csv`; `r4_numbers.py` extended with a separate E/F block (A-D output unchanged).
- Paper: Sec. labels (E and F), Table labelvar columns E and F, Datasets and Threats (ii), supplementary S10;
  check_numbers 59/59. All R6 runs are now analysed.

## R6a results (2026-12-20)
- `results/r6a_paired/` (analysis CSVs; score parquets not archived) and `r6a_numbers.py`/`.txt`.
- Paper: paired capture-level bootstrap in Statistical conclusion validity, supplementary S9; check_numbers 58/58.

## R6b results (2026-12-20)
- `results/r6b_chrono_pop/` (E14 compare results, E11 analysis CSVs; score parquets not archived) and
  `r6b_numbers.py`/`.txt`.
- Paper: E11 paragraph (Sec. calibration), E14 paragraph (Sec. natural), Threats (iii), supplementary S8;
  check_numbers 56/56.

## R6c results (2026-12-20)
- `results/r6c_families/` (fixed and natural compare, natural calibrate) and `r6c_numbers.py`/`.txt`.
- Paper: E15 paragraph (Sec. thresholds and families), E18 sentences (mechanisms summary), Table coverage with all
  families (`analyses.py` [17] reads the R6c calibration), supplementary S7; check_numbers 53/53.

## Code
- `nids/research/xdataset.py`: `compare --shared-families` (E15), `--test-inputs` (E14; in-domain rows only on flows
  disjoint from the training table), `--no-lodo`; feature groups `fin`, `rst`, `termination`, `termination_volume`
  (E18); `scores --groups` (ablated source models, E13) and `--chrono` with `chrono_split` (E11); `evaluate`
  records recall for every attack label with at least 20 flows.
- `nids/datasets/cse2018_cns2022.py`: label variant `both` (union of `drop_attempted` and `add_new`).
- `docs/research/revision/scores_analysis.py`: capture grouping by day, `WeightedAUC`, paired capture-level bootstrap
  for variant contrasts and representation contrasts.
- Tests: 3 new in `test_xdataset.py`, 1 new in `test_cse2018_cns2022.py`.

## Analysis
- `results/r1a_scores/e12_matched_fpr.py` (+ `.txt`, `.csv`): matched-FPR recall, 144 paired tests, Holm.
- `analyses.py` [17]: coverage, conditional and end-to-end recall on the same families.

## Manuscript
- Abstract, Secs. 3.4, 4.1, 5, 6, 7, 8, Threats, Discussion, Conclusion corrected (see REVIEWER_RESPONSE, revision 2).
- New: matched-FPR paragraph, Definitions paragraph, Table config, Fig. pipeline, Data and code availability with
  supplementary files S1–S6, two verified references (Apruzzese 2023, Ganin 2016); Table coverage rebuilt.

# Changelog (revision 1)

## Code
- `nids/research/xdataset.py`
  - `scores`: per-flow test scores of source models (identical to E1; unit test checks the ROC-AUC is reproduced),
    augmented models, and target-benign-only detectors (Isolation Forest, robust z-score) on a common, disjoint target
    budget (10,000 augmentation + 8,000 calibration); thresholds in `thresholds.json`; resumable.
  - `calibrate`: `aug_contamination` (attack flows hidden in the augmentation sample) and `aug_weight_total`
    (controlled weight of the augmentation flows); disjointness of augmentation, calibration and test asserted.
  - `split_manifest` (`manifest` CLI): split sizes, duplicate rows across splits, temporal ordering guarantee.
  - `_assert_disjoint`, robust-z helpers.
- `nids/datasets/cse2018_cns2022.py`: `label_variant` (`--variant drop_attempted|add_new --schedule`) for the
  staged label-policy experiment.
- Tests: 4 new in `tests/unit/test_xdataset.py`, 1 new in `tests/unit/test_cse2018_cns2022.py` (all 22 pass).

## Analysis
- `docs/research/revision/analyses.py` (+ `analyses.txt`, CSVs): accounting, coverage losses, direction-level
  ablation (LightGBM and other families), permutation check, achieved FPR, alert burden, coverage-adjusted recall,
  pooled training vs oracle and deployable references.
- `docs/research/revision/scores_analysis.py`: matched-FPR recall, pAUC, operational points, baselines, family
  transfer, seed ensembles, capture bootstrap (for the R1 output).
- `docs/research/revision/check_numbers.py`: 25 manuscript numbers recomputed and found in the TeX (all pass).
- Figures: `fig_ablation_dirs.pdf`, `fig_burden.pdf` added to `make_figures.py`.

## Manuscript (`main.tex`)
- Abstract rewritten (452 → 255 words): direction-specific effects, achieved FPRs (1.1% vs 1.3%), coverage-adjusted
  recall, natural population.
- Introduction: "any finding applies directly to a deployable system" removed; timing caveat; RQ1–RQ5; four
  contributions instead of six.
- Related work: Verkerken et al. added; positioning table extended (corrected labels, population control, target
  adaptation).
- Method: CSE approximations described as a sensitivity analysis (PCAPs unavailable); "no HTTP request was ever sent"
  removed; flow-identity definition and collision bound; timing-equivalence limits; statistics paragraph (permutation
  floor, directions not independent, seed counts not pooled); E7 renamed.
- E2: "More training data rarely helps" → oracle and deployable references; "always worse" corrected.
- Ablation: direction-level analysis and Fig. ablation_dirs; "shortcut" limited to direction-specific dependence.
- E7: exact target data used by each method; "label-free" removed.
- Other model families: "equal" → "similar observed mean"; "model-independent" replaced by the direction-level
  finding; model dependence of os_fingerprint located in CSE→IoT.
- Calibration: actual IoT-23 calibration size; "fixes" → "brings close to its target"; achieved FPRs; open question
  of target-benign-only baselines; alert-burden paragraph and Fig. burden.
- Natural population: coverage-adjusted detection table (tab:coverage).
- Label correction: "label noise" → "label policy"; composition confound stated.
- Discussion: deployment advice qualified; threats restructured (internal, external, construct, statistical, tuning);
  conclusion rewritten.

## Revision 1b (models10 received)
- `results/models_cns2022/*/*.csv`: seeds 123, 2026, 11, 21, 31, 99, 2024 appended for rf, rf_kernel, logreg, mlp,
  ftt (W5, W10, flows); original three seeds unchanged (checked frame-equal). et_kernel and ftt W1 stay at 3 seeds.
- `model_numbers.py`: n_seeds column; paired-by-seed tests against LightGBM large with Holm correction.
- Manuscript: tab:models, fig:models, Sec. "Other model families", Methods (seed counts), Threats and the abstract
  updated. Correction: the size I→C loss is shared by four (not five) of seven families with ten seeds.

## Revision 1b (R1a received)
- `results/r1a_scores/`: thresholds, budgets, analysis CSVs and text for LightGBM large/kernel at W5 and full flows;
  `r1a_numbers.py` (reproduction of E1, per-target summary, augmented vs baselines paired by seed with Holm over 96
  tests, capture bootstrap, ensembles, family AUC). Per-flow parquets (266 MB) not committed; sha256 in README.
- Manuscript: new paragraph and Table `tab:baselines` (target-benign-only baselines), paragraph on partial AUC,
  ensembles and family-restricted AUC; capture-level bootstrap in Threats; abstract, contributions, Discussion and
  Conclusion updated (augmentation recommendation qualified: not better than a target-benign detector on IoT-23).
- `check_numbers.py`: 32 checks (7 new), all pass.

## Revision 1c (R2 received)
- `results/r2_natural_ablation/`: compare results per table, `r2_numbers.py` → `r2_numbers.txt`, `r2_effects.csv`,
  `r2_effects_by_direction.csv`.
- Manuscript: E10 in the experiment list; paragraph and Table `tab:natabl` in the natural-population section;
  abstract, contributions, Discussion and Conclusion: the size effect is population-specific (full-flow gain
  +0.020 n.s. on the natural population; early-window sign reversal); os_fingerprint at W5 and timing replicate.
- `check_numbers.py`: 36 checks, all pass.

## Revision 1d (R1b received)
- `results/r1a_scores/{kernel,lgbm}/{early_w1,early_w10}/` added; `r1a_numbers.py` covers all four representations
  (Holm over 192 tests).
- Manuscript: reproduction statement corrected for all representations (large model identical within 0.003; kernel
  model single-seed deviations up to 0.155 at W10); W1/W10 baseline comparison (augmentation > both baselines in 16 of
  24 combinations, seven of eight exceptions on IoT-23; W1 thresholds overshoot because of tied scores); bootstrap
  widths for the other representations.

## Revision 1e (R3 received; R4 variants fixed)
- `results/r3_augment/`: calibrate.csv per (budget|contam, model, table), `r3_numbers.py` → `r3_numbers.txt`.
- Manuscript: paragraph "How much target traffic, and how clean?" and Table `tab:budget`; the kernel-model loss is
  attributed to augmentation weight (measured), replacing the capacity speculation; Discussion: clean capture,
  small budgets help, capped weight for the kernel model.
- `nids/datasets/cse2018_cns2022.py`: `label_variant` bug fixed. `add_new` only took benign→attack, but the CNS2022
  additions (562,384 infiltration scans, 44,315 reverse botnet flows) were unknown under the schedule; both variants
  now treat benign and unknown as non-attack. `label_variant` also fails loudly when it writes no file. Test extended.
- `results/r4_labelvar/`: variant reports of the first (wrong) build archived for the record.
- `check_numbers.py`: 40 checks, all pass.

## Revision 1f (R0 received)
- `results/r0_manifest/`: split manifest of the fixed population (no row in both splits; within-(capture, label)
  temporal order holds; cross-label later training flows 54% CIC, 80% IoT, 1.9% CSE; identical feature vectors across
  splits 6.7/1.2/15% at W5).
- Manuscript: Threats (iii) quantified with these numbers. PDF not rebuilt yet (no LaTeX in the current container).

## Revision 1g (R4 and R5 received)
- R5: et_kernel (all tables) and FT-Transformer W=1 completed to ten seeds; tab:models and fig:models without
  three-seed marks; extra trees stays at chance (0.45-0.51, 0/10 above LightGBM, Holm p<0.001); analyses [5b] rerun
  (the per-direction size counts of the models paragraph are unchanged).
- R4: `results/r4_labelvar/` with `r4_numbers.py`/`.txt`; new paragraph "Removals and additions" and tab:labelvar in
  the label section; Threats (ii), Discussion wording ("label policy" instead of "label noise"), abstract and
  Conclusion updated. check_numbers 46/46.

## Revision 1h (structure)
- Mechanisms and Flow-boundaries sections moved to Appendices B and C; a one-paragraph summary section
  ("Mechanisms and flow boundaries") stays in the main text. The main text now ends on page 21; total
  25 pages. No numbers changed.
