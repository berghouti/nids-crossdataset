# Results status (revision 1)

VERIFIED = existing output re-checked against full-precision data · RECOMPUTED = new number computed in this revision
from existing outputs · COMPLETED = new experiment run and verified · PENDING = code/notebook ready, not yet run ·
BLOCKED = cannot be run with the available data · INVALIDATED = earlier claim withdrawn.

| Result (manuscript location) | Status | Source |
|---|---|---|
| Cross-dataset / in-domain ROC-AUC, 10 seeds (tab:overview, tab:pairs, tab:pairs_kernel) | VERIFIED | fixed5_cns2022; check_numbers.py |
| Ablation means, p, Holm (tab:ablation) | VERIFIED | analyses.txt [12] |
| Ablation per direction (fig:ablation_dirs) | RECOMPUTED | ablation_by_direction.csv |
| Ablation per direction, other families (Sec. models) | RECOMPUTED (10 seeds, all families after R5) | ablation_by_direction_models.csv |
| "Size shortcut is model-independent" | INVALIDATED (replaced by direction-level statement) | [5], [5b] |
| Sign-flip permutation / Wilcoxon checks | RECOMPUTED | analyses.txt [12] |
| E2 pooled vs oracle best source (tab:e2full) | VERIFIED | [18] |
| E2 pooled vs mean of sources (18/24, +0.042) | RECOMPUTED | [18] |
| "With CSE as target pooling is always worse" | INVALIDATED | [18] (kernel W10, flows) |
| E7 domain adaptation (tab:e7full) | VERIFIED; description corrected (target data used) | code audit |
| E8 calibration (tab:calibration, fig:calibration) | VERIFIED | e8_numbers.txt |
| E8 calibration size for IoT-23 augment-10k = 8,971 | RECOMPUTED (was stated as 10,000) | [1] |
| Achieved FPR recal 1.15% vs augment 1.29% (W5) | RECOMPUTED | [13] |
| "Same false-positive rate" (abstract) | INVALIDATED | [13] |
| Alert burden at hypothetical prevalences (fig:burden) | RECOMPUTED (arithmetic on measured points) | alert_burden_w5.csv |
| E9 natural population (tab:natural) | VERIFIED (5 seeds) | natural_numbers.txt |
| Coverage-adjusted end-to-end recall (tab:coverage) | RECOMPUTED (5 seeds; families with recall columns) | coverage_adjusted_recall.csv |
| Coverage losses: merging vs packet count | RECOMPUTED | [3] |
| CSE approximation bound (Sec. datasets) | VERIFIED | results/cse_cns2022/audit |
| CSE packet-level verification | BLOCKED (raw CSE PCAPs deleted) | – |
| "No HTTP request was ever sent" (LOIC-HTTP) | INVALIDATED (not provable from 60 B bound) | – |
| Timing feature equivalence | VERIFIED as definition-level (≤1 µs, different clock); live clock not measured | code audit |
| Other model families, 10 seeds (tab:models, fig:models), paired tests vs LightGBM | COMPLETED (all families and tables with 10 seeds; et_kernel and ftt W1 completed in R5) | models_cns2022/model_numbers.txt |
| "Size C→I+/I→C− sign shared by 5 of 7 families" | CORRECTED: C→I gain 5/7, I→C loss 4/7 (FT-Transformer gains in I→C with 10 seeds) | [5b] |
| E10 natural-population ablations (tab:natabl) | COMPLETED (R2, 10 seeds) | r2_natural_ablation/r2_numbers.txt |
| "Removing sizes from full flows raises mean transfer (+0.083)" | QUALIFIED: fixed population only; natural +0.020, n.s. | r2_numbers.txt |
| Size effect in early windows | REVERSES on the natural population (W1, W10) | r2_numbers.txt |
| os_fingerprint W5 loss, timing loss W5/W10 | REPLICATED on the natural population | r2_numbers.txt |
| Target-benign-only baselines (tab:baselines + text for W1/W10) | COMPLETED (R1a + R1b, 10 seeds; 16/24 for augmentation) | r1a_scores/r1a_numbers.txt [1], [2] |
| Matched-FPR recall, partial AUC | COMPLETED (all four representations; R1a + R1b) | r1a_numbers.txt [1] |
| Capture-level bootstrap | COMPLETED (W5 + flows, first seed) | r1a_numbers.txt [3] |
| Seed ensembles, family-restricted AUC | COMPLETED (W5 + flows) | r1a_numbers.txt [4], [5] |
| R1a/R1b source scores reproduce E1 | VERIFIED for large model (233/240 identical, max 0.003); kernel 193/240, single-seed deviations up to 0.155 (W10) | r1a_numbers.txt [R0] |
| "Whether augmentation beats a target-benign detector remains to be shown" | RESOLVED (yes on CIC/CSE, no on IoT-23) | [2] |
| Augmentation budget / contamination / weighting (tab:budget) | COMPLETED (R3, 5 seeds) | r3_augment/r3_numbers.txt |
| Kernel-model loss with 10,000 augmentation flows | EXPLAINED: caused by augmentation weight (weight 1,000 restores the 1,000-flow level); capacity speculation removed | r3_numbers.txt [3] |
| Label policy vs composition (R4, tab:labelvar) | COMPLETED (variants rebuilt after the add_new fix; 5 seeds, large model) | r4_labelvar/r4_numbers.txt |
| Split manifest (Threats, temporal dependence) | COMPLETED (R0, fixed population) | r0_manifest/ |
| Fourth dataset, timeout sensitivity, multi-window | not planned | – |
| Matched-FPR recall vs target-benign baselines (E12) | COMPLETED (archived R1 scores, 10 seeds, 144 tests) | r1a_scores/e12_matched_fpr.txt |
| Coverage table, consistent denominators | CORRECTED (IoT-23 W5 conditional 0.77, was 0.81) | analyses.txt [17] |
| Coverage of IoT-23 other malware / CSE infiltration | COMPLETED (R6c natural rerun; all families in Table coverage) | analyses.txt [17] |
| Paired capture bootstrap of contrasts (E13) | COMPLETED (R6a; aug 16/18, ablation 13/54 exclude zero) | r6a_paired/r6a_numbers.txt |
| Strictly chronological target split (E11) | COMPLETED (R6b; CSE/IoT unchanged, CIC composition changes, family AUCs unchanged) | r6b_chrono_pop/r6b_numbers.txt |
| Cross-population test (E14) | COMPLETED (R6b; 6/8 significant, both signs) | r6b_numbers.txt |
| Shared-family transfer (E15) | COMPLETED (R6c; gap not closed) | r6c_families/r6c_numbers.txt |
| Termination-feature ablation (E18) | COMPLETED (R6c; max 0.03, none significant) | r6c_numbers.txt |
| Label union and 40 B extreme (E17) | COMPLETED (R6d; E = D within 0.029, F changes <= 0.016) | r4_labelvar/r4_numbers.txt |

