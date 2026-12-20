# Response to the reviewer (revision 1)

Each entry: concern → investigation → action → result → location → remaining limitation.

**1. Target benign sample accounting.** We traced `calibrate()`: augmentation and calibration flows are consecutive,
non-overlapping slices of one shuffled pool of the target's training-period benign flows; the test split is never
used. IoT-23 has 18,971 such flows in the fixed population, so the "10,000 further" calibration flows were in fact
8,971 for IoT-23 (all remaining); no overlap or leakage occurred. The text now states the actual size, the code
asserts disjointness, and all new runs use a common feasible budget (10,000 + 8,000). *Sec. Target-side calibration.*
Limitation: E8 numbers keep the 8,971 calibration flows for IoT-23.

**2. CSE label verification.** The raw CSE captures were deleted after extraction, so packet-level verification is
not possible (the checker is implemented and tested). We reframed the approximations as a sensitivity analysis with an
exact bound: no evaluated attack or benign label changes under the four extremes; 299,278 excluded flows (289,328
LOIC-HTTP) are ambiguous. The claim that no HTTP request was sent was removed. *Sec. Datasets, Threats.* Limitation:
residual ambiguity of excluded flows; rule transcription not compared with independent reference CSVs.

**3. Flow identity.** Flow identifiers hash the first packet's timestamp, endpoints and initiator, so equal identifiers
denote flows starting at the same packet; merged connections have no counterpart and fall outside the fixed population.
We now define this, give the collision bound (~10⁻³ expected), and separate coverage losses from merging (e.g. 97.7%
of CSE DoS connections at W≤5) from losses due to the packet count (98.9% of IoT-23 flows at W=5). *Sec. Kernel-
equivalent extraction; analyses.txt [3].*

**4. Leakage.** Splits are temporal within (capture, label); flows never cross splits; duplicates across hosts and
derived IoT-23 captures are removed. We disclose that temporal order holds only within labels, that test sets were
inspected repeatedly, and that E7 importance weighting is transductive. A split manifest is prepared (R0).

**5. Direction dominance.** Confirmed from full-precision outputs: size removal +0.083 = C→I +0.464 and +0.007 for the
other five directions (I→C −0.131); os_fingerprint at W=5 −0.027 = S→I −0.248 and +0.017 otherwise. No group is
consistent across all directions. Across seven model families, the direction signs for size are shared by five. The
ablation and model sections now report direction-level effects (new figure) and no longer call any group a general
shortcut. *Sec. Shortcut ablation, Other model families.*

**6. Natural-population ablations (E10).** Done (R2, 10 seeds, LightGBM, os_fingerprint/size/timing; baseline
reproduces E9). The reviewer's concern was justified for size: the full-flow gain from removing sizes falls from
+0.083 to +0.020 (Holm p=0.19), and in the early windows the size effect changes sign (W=1 +0.028, W=10 +0.018, both
Holm-significant, vs −0.025/−0.010 fixed). The os_fingerprint loss at W=5 (−0.042 vs −0.027) and the timing losses
at W=5/W=10 replicate. Signs agree in 41 of 60 directions with an effect above 0.02. New paragraph and Table natabl;
abstract, Discussion and Conclusion revised (size claim qualified as population-specific).

**7. Label correction vs composition.** We agree the correction changes both. Wording changed to "label policy";
the staged experiment was run (R4, Table labelvar, five seeds). Removing attempted attacks alone lowers the cross mean
(−0.047 to −0.058 at W=1, W=5 and full flows), adding the new attacks alone raises it (+0.012 to +0.048), and the two
do not add up to the full correction (at W=5 they cancel while CNS2022 gains +0.036). Either change alone reverses the
os_fingerprint ablation at W=5 (+0.024 under schedule labels; −0.024 to −0.032 under the others); the size results do
not depend on the label policy.

**8. Flow termination.** Not run in this revision; the mechanism analysis remains associational and is labelled so.

**9. Ten-seed model comparison.** Done: rf, kernel rf, logistic regression, MLP and FT-Transformer now use the same
ten seeds as LightGBM (extra trees and FT-Transformer at W=1 were completed to ten seeds in R5). Each family is tested
against LightGBM paired by seed with Holm correction. No family is significantly better; the random forest is slightly
lower at W=5 (−0.020, 0/10) and higher on full flows (+0.034, 9/10, Holm p=0.09). With ten seeds the size effect in
I→C is no longer shared by five of seven families (four of seven; the FT-Transformer gains there), and the abstract
and Section "Other model families" were corrected accordingly.

**11. Capture-aware uncertainty.** Done for W=5 and full flows (R1a): a capture-level bootstrap (first seed, 1000
draws) gives 95% intervals for single-direction ROC-AUC of the source LightGBM 0.22–0.62 wide at W=5 (mean 0.39), far
wider than seed intervals; augmented models are narrower (mean 0.16). CIC has 5 capture days and IoT-23 19 captures;
CSE's 4,450 per-host files are not independent, so its intervals are optimistic. Reported in Threats; W=1/W=10 (R1b)
not run.

**12. Statistics.** t-tests and Holm verified; we report that exact permutation inference with ten seeds cannot reach
Holm-adjusted 0.05 over 28 tests, and that directions are not independent replicates.

**13. Matched FPR.** The abstract's "same FPR" was wrong (1.15% vs 1.29% achieved at W=5); corrected everywhere.
Recall at 0.1–2% FPR and standardised partial AUC (max FPR 1%) are now reported for W=5 and full flows (R1a),
labelled as retrospective and kept separate from operational thresholds (source pAUC 0.56/0.57, augmented 0.60/0.66).

**14. Target-benign-only baselines.** Done (R1a; Isolation Forest and robust z on the same 10,000 target benign flows,
thresholded on the same 8,000; ten seeds). By ROC-AUC alone the Isolation Forest (0.86–0.96) beats every transferred
model and is within 0.05 of augmentation at W=5. At the calibrated 1% threshold, however, augmented LightGBM detects
more than both baselines in 9 of 12 direction×representation cases (10/10 seeds, Holm-significant): on CIC the
baselines detect 0% (partial AUC at chance), on CSE 8–10%, augmentation 26–30% and 48–52%. All three exceptions are on
IoT-23 (robust z 0.72 vs 0.64/0.49 at W=5, not Holm-significant; Isolation Forest 0.32 vs 0.04 for CIC→IoT full
flows). The deployment recommendation is now qualified accordingly (new Table baselines, Discussion, Conclusion).

**15. Augmentation budget/contamination.** Done (R3, 5 seeds, W5 and full flows). Large model: 100 target benign
flows already help (+0.075 ROC-AUC at W5, 5/5); gains grow to 10,000 at W5 and level off from ~2,500 on full flows.
The kernel-model loss with 10,000 flows is caused by the weight of the added flows: the same flows with total weight
1,000 perform like 1,000 flows (+0.163 over unweighted at W5). Contaminating the augmentation sample costs little
ROC-AUC but much recall at the calibrated threshold (0.45 → 0.32 with 0.1%, 0.23 with 1%, 0.14 with 5% at W5), so
augmentation needs a cleaner capture than recalibration. New Table budget; Discussion updated.

**16. Alert burden.** Added (Fig. burden): at 0.1% hypothetical prevalence, 28–500 false alerts per detected attack.

**17. Coverage.** Added Table coverage: e.g. IoT-23 at W=5, 77% conditional recall (same families as coverage; revision 2) but about 1% end-to-end recall.

**18. Pooled training.** Wording corrected; pooled training beats the mean of single sources in 18/24 cases (+0.042),
the oracle best source in 9/24. *Sec. Pooled training.*

**19. Domain adaptation.** The exact target data used by each method is now stated; "label-free" removed.

**20. Timing equivalence.** The kernel uses `bpf_ktime_get_ns` (truncated ns differences), the extractor µs capture
timestamps: ≤1 µs difference for identical inputs, but a different clock source in deployment; the paper no longer
claims full kernel equivalence for timing features.

**21. Kernel performance.** Claims already limited to verifier acceptance and program CPU time; unchanged.

**References.** Pinto et al. and Cantone et al. verified; Verkerken et al. added. *Guida et al. (2026)* verified by the
authors against the citation published in the cited authors' GitHub repository (same authors, title and venue, TPS
2026); the bibliography entry was already identical.


# Response to the second review (revision 2)

Each point was checked against the code, the archived results and the TeX. Status: FIXED (text or analysis from
archived results), DONE (new analysis of archived results), R6 (code ready and tested; needs the Kaggle run in
`KAGGLE_REVISION_NOTEBOOKS.md`, section R6; nothing is reported before it returns), DECLINED (reason given).

## Major issues

- **Matched-FPR comparison of augmentation and target-benign detectors.** Valid: the earlier comparison used each
  detector's own calibrated threshold, whose achieved FPRs differ. DONE (E12): recall at 0.1%, 0.5% and 1% FPR on
  the test benign flows for all four representations, 10 seeds, 144 paired tests with Holm correction
  (`results/r1a_scores/e12_matched_fpr.py`, `.txt`, `.csv`; paper S4). Augmentation is above both baselines in
  16/16 enterprise-target cells at 0.5% FPR and in 15/16 at 0.1% and 1%; on IoT-23 in at most 1 of 8. The reversed
  FPR argument in Sec. calibration is replaced by this paragraph; abstract and conclusion now quote matched-FPR recall
  (16–53% vs 0–10%).
- **Coverage table mixed denominators.** Valid: coverage used all families, conditional recall only those with a
  per-family estimate. FIXED: coverage, conditional and end-to-end recall now use the same estimable families
  (`analyses.py` [17], `coverage_adjusted_recall.csv`); the sampled-mix recall is kept as a separate column. IoT-23
  W=5 conditional recall is 77% (was 81%). DONE (R6c): the natural-population calibration was rerun with per-family
  recall for every label (it reproduces E9 to within 0.0004 ROC-AUC), so the table now covers all families,
  including IoT-23 other malware and CSE infiltration (IoT-23 W=5: 77% conditional, 0.8% end-to-end).
- **Bootstrap CIs only for single detectors, not for contrasts.** Valid. DONE (R6a, E13, 5 seeds, 1,000 draws,
  capture days resampled: CIC 5, CSE 10, IoT-23 16 units, paired across compared models). Augmentation gain excludes
  zero in 16/18 direction cells; only 13/54 direction-level ablation effects do (including CIC→IoT size on full flows,
  +0.45 [0.09, 0.72], and CIC→IoT timing at W5, -0.61); representation contrasts 2/6 (W5 vs flows) and 1/6 (W5 vs
  W10). Added to Statistical conclusion validity (S9).
  `scores_analysis.py` implements it (scores sorted once, weighted ROC-AUC in O(n) per draw; verified against scikit-learn).
- **Temporal overlap of the target adaptation pool and the test set.** Partly valid: the split is temporal per
  (capture, label), so benign adaptation flows can be later than attack test flows. Threats (iii) now restricts the
  claim. DONE (R6b, E11, W5 and flows, 5 seeds): with a strictly chronological re-split per capture across labels,
  CSE and IoT-23 results are unchanged (augmentation gain 0.327 vs 0.319 and 0.074 vs 0.071 at W5). On CIC the strict
  cut leaves almost only the Friday DDoS (59,838 of 60,230 test attacks), so aggregates change, but family-restricted
  AUCs do not (DDoS 0.918 vs 0.916 at W5, 0.768 vs 0.771 on flows). New paragraph in Sec. calibration; Threats (iii)
  updated (S8).
- **Population dependence is shown, not tested.** Valid. DONE (R6b, E14, 5 seeds, identical cross-dataset test
  flows): training on the population that is not tested changes the cross-dataset mean by -0.092/-0.037/+0.038/-0.173
  (natural test, W1/W5/W10/flows) and -0.050/-0.025/-0.035/+0.038 (fixed test); 6 of 8 significant after Holm; IoT-23
  in-domain 0.70 (W1) and 0.69 (flows) for a fixed-trained model on natural flows. New paragraph in Sec. natural (S8).
- **Attack-composition shift confounds network shift.** Valid. DONE (R6c, E15, 5 seeds, both populations):
  training and testing each pair on benign plus only the shared attack labels does not close the gap (fixed
  population: cross-dataset mean -0.06, -0.005, -0.07, -0.06 at W1/W5/W10/flows; natural +0.02, -0.05, -0.02, +0.07).
  7 of 24 (fixed) and 8 of 24 (natural) direction cells change significantly after Holm, only 2 upwards in each.
  Added to Sec. thresholds and families (S7).
- **Termination-based evasion is asserted, not measured.** Partly valid; the abstract and conclusion now call it a
  potential evasion path. DONE (R6c, E18): removing FIN, RST, both, or both with packet counts changes the
  cross-dataset mean by at most 0.03; nothing is significant after Holm (16 tests per population). The models do not
  use these counts for transfer; the evasion path concerns flow boundaries. Added to Sec. mechanisms summary. An adversarial replay
  (E25) needs the kernel code and is outside the public repository: DECLINED for this revision.
- **Label policies may not add up.** Valid. DONE (R6d, E17, 5 seeds). E (exactly the removals of B plus the additions
  of C) reproduces CNS2022: cross means within 0.029 of D in every representation, none significant (Holm over 16);
  its gain over A exceeds the sum of the separate gains by +0.023 to +0.037 (5/5 seeds each, n.s. after Holm), so
  the non-additivity is an interaction, not the unknown→benign changes. F (ambiguous attempted flows as attacks):
  +0.008 to +0.016 vs D (significant only at W5); os_fingerprint and size conclusions keep their signs. Added to
  Sec. labels, Table labelvar (columns E, F), Datasets and Threats (ii) (S10).
- **Reproducibility: internal paths in the text.** FIXED: in-text paths replaced by supplementary files S1–S6, with a
  Data and code availability section pointing to the public repository `berghouti/nids-crossdataset`.
- **Missing formal definitions, model configurations and an overview figure.** FIXED: Definitions paragraph
  (cross-dataset mean, ablation effect, natural and fixed populations, coverage-adjusted recall), Table config with
  every hyperparameter, Fig. pipeline (TikZ).
- **Literature.** FIXED with verified references only: Apruzzese et al., SoK EuroS&P 2023 (DOI checked); Ganin et
  al., DANN, JMLR 17(59) 2016 (stated as not evaluated because it needs a neural model outside the kernel budget).

## Errors fixable without retraining (all FIXED)

Abstract: seed counts per experiment; kernel equivalence restricted to non-timing early features; label effects
called non-additive; 252 words. Sec. 3.4: seed sentence. Sec. 4.1: kernel vs large model "within 0.021 in the early
windows, 0.038 below on full flows" (was "within 0.02"). Sec. 5: size-shortcut directions (C→I, more weakly S→I and
I→S; useful signal I→C and C→S). Sec. 6: "six further model configurations"; MLP/logreg size sentence;
"similar at W=1 and W=10". Sec. 7: four budgets clarified. Sec. 8: IoT family ranking (port scan largest, other
malware second). Table 14 caption: twelve tests including W1 timing. Threats (ii), (iii); statistical validity (the
extra-trees exception removed); Discussion (capped weights, TCP-feature recommendation restricted to the direction
that drives it, timing). Appendix tables no longer float into the references (`\FloatBarrier`).

## Proposed experiments E11–E25

| Exp. | Decision | Reason / where |
|---|---|---|
| E11 chronological split | DONE (R6b) | family-level results unchanged; S8 |
| E12 matched FPR | DONE | archived scores suffice (S4) |
| E13 paired bootstrap | DONE (R6a) | gain robust, most direction-level ablation effects not; S9 |
| E14 cross-population test | DONE (R6b) | training population matters; S8 |
| E15 shared families | DONE (R6c) | gap not closed; S7 |
| E16 capture-disjoint in-domain | DECLINED | cross-dataset tests are already disjoint in network and capture; in-domain numbers are not a main claim |
| E17 label union / 40 B extreme | DONE (R6d) | E reproduces D; F leaves conclusions unchanged; S10 |
| E18 termination ablation | DONE (R6c) | no significant effect; S7 |
| E19, E20 | DECLINED (future work) | outside the scope of the stated research questions |
| E21 per-family transfer | DONE descriptively | `analysis_families.csv` of R1a/R1b |
| E22–E24 | DECLINED (future work / limitation) | need a fourth network or live traffic (planned: UNSW-NB15 as a fourth test network, January 2027) |
| E25 adversarial termination replay | DECLINED | needs the kernel program, not part of the public research code |

# Response to the third review (no retraining)

Every point was checked against the archived results; all were valid and are FIXED.

**Critical**
- *Chronological recall collapse (Sec. 7).* Confirmed from S8 (augmented LightGBM, recall at matched 1% FPR, 5 seeds):
  CIC W5 16.2% → 1.7%, CIC full flows 19.9% → 0.3%, IoT-23 W5 37.9% → 26.5%, CSE W5 53.0% → 53.5% (IoT-23 and CSE
  full flows unchanged: 41.1 → 41.4%, 48.1 → 48.7%). The earlier "nothing changes / not an artefact" wording was
  wrong and is replaced by a paragraph that reports these values. Ranking quality is unchanged. The IoT-23 drop happens
  with a similar attack mix, so it is real split sensitivity. The CIC collapse coincides with a test set that becomes
  almost only DDoS, so these runs cannot separate the two causes. Threats (iii) and Discussion updated.
- *Abstract and conclusion.* 16–53% is now stated as "under our temporal split" and "retrospectively matched"; both
  report the chronological drop (CIC 0.3–2%, IoT-23 38 → 27%) and the changed CIC attack mix.
- *Label interaction (Sec. 9).* The excess of E over the sum of the parts is described as an observed pattern
  (consistent sign, not significant after Holm), not an established interaction; same in Threats (ii); "not
  additive" removed from the abstract.

**Major**
- "Each enough to make the header features look like a shortcut" → "At W=5, correcting either labelling issue
  reversed the TCP-header ablation effect."
- Table labelvar rebuilt with one row per policy A–F, including S→I and Δos at W5/W10 for E and F.
- Policy F: the significant +0.016 at W5 is acknowledged; the direction of the ablation effects is unchanged.
- Training-population recommendation qualified: mismatched training raises the cross mean by 0.038 in two
  configurations, so matching the population is a safer default rather than a rule.
- Termination: "no statistically significant dependency on these counts was detected".
- Sec. 3.5 lists E11–E15, E17 and E18.

**Other**: the abstract distinguishes W5 (TCP-header) from W5 and W10 (timing) replication; Sec. 3.4 lists E10 as a
natural-population experiment with ten seeds; Fig. 1 shows the natural-population path (dashed); Sec. 7 quantifies the
differences; Sec. 8 and the conclusion give the 0.8% IoT-23 end-to-end recall at W5; the conclusion acknowledges
chronological sensitivity. check_numbers: 63/63, including the four E11 recall values.

# Response to the fourth review (no retraining)

All seven points were checked and are valid; all are FIXED.

- *Ranking stability overstated (Secs. 7, 11, 12).* Confirmed from S8: augmented full-flow ROC-AUC falls from 0.863
  to 0.770 on CIC and from 0.786 to 0.759 on IoT-23 (CSE 0.952 vs 0.953). Sec. 7, Threats (iii) and the conclusion
  now limit the stability claim to CSE and W=5.
- *"8,064 unknown→benign changes do not matter" (Sec. 9).* Replaced: no statistically significant difference in the
  cross mean was detected between E and D, but single directions can differ substantially (CSE→IoT at W=1: 0.689 vs
  0.501, Table labelvar).
- *Arithmetic (Sec. 8).* Verified against S5: the four other directions average −0.053 (−0.030, −0.077, −0.031,
  −0.076), not −0.03; corrected and added to check_numbers.
- *Packet-size bound (Sec. 3.1).* The 40–80 B bound now states its assumption (no IPv4 options; options could add up
  to 40 B, 120 B in total).
- *`win_init_bwd = 0` (Sec. 3.2 and Appendix).* Confirmed in the extractor: the value is the window of the first
  responder TCP packet, so 0 also arises from zero-window replies, which includes most RSTs. Both places now say so;
  the appendix states that the two cases were not separated with `bwd_pkts`.
- *Causal wording (Sec. 4.5).* Replaced by "Restricting evaluation to shared attack labels did not consistently close
  the gap."
- *Experiment numbering and seeds (Sec. 3.5).* The paper's list is now contiguous: E16 = label policies E/F (the
  review's E17), E17 = termination ablation (the review's E18). Revision documents keep the review's numbering. The
  seed sentence now says E12 reuses the ten-seed scores; E11, E13–E15 and E17 use five.

check_numbers: 64/64.

## Revision checklist (80 checks, 2026-12-20; no retraining)

Every item was checked against the archived outputs or the code before editing. Status: **fixed** (text/analysis
changed), **added** (new analysis from existing scores), **qualified** (evidence missing, claim narrowed), or
**not feasible** (needed data were not retained; stated in the paper).

**Priority items**
- #1 Budget: verified in `fit_and_score` (random 15% holdout of the concatenated source+target rows). Text says "10,000
  supplied, about 8,500 expected in fitting"; baselines fit all 10,000; new Table `tab:budgets` (#45). Per-seed fitted
  counts were not logged.
- #2 Contamination/weight: "ten attack flows" and the total weight 1,000 are labelled nominal (≈8.5 attacks and ≈850
  of the weight in the fitted part; before LightGBM class weighting).
- #3 E11: described as a sensitivity re-split of the rows retained after the original 5% gap, within capture files;
  not a network-wide chronology (Sec. 3.5, Sec. 7, Threats).
- #4 Table 16: verified 198 CIC (web 190, infiltration 7, exploit 1) and 283 CSE (web) records excluded by the
  ≥300-record rule; caption, definition and text corrected; sampled-mix column kept separate.
- #5 Full-flow rule stated (idle/active timeout, or SYN without ACK after an observed FIN/RST); end-to-end recall is a
  record-based estimate (Sec. 3.3 table, Sec. 8, App. C).
- #6 Seeds: E3 (one fixed seed), E4 (one fixed split) and E5 (descriptive) separated from repeated fits.
- #7 E12 described as linear interpolation on the test ROC; calibrated recall and achieved FPR shown next to it.
- #8 CSE→IoT W5 os_fingerprint: bootstrap −0.265 [−0.556, +0.227] next to −0.248; deployment advice limited.
- #9 DoS: 26,021 = all W=5 records before the eligibility filter; 25,605 = reached five packets or FIN/RST (416
  records). Both stages now named.
- #12 Dedup key (protocol, unordered endpoints, start second; keep-first) and both failure modes documented; not
  quantifiable (keys not retained).
- #23 Group lists by representation: not yet published as resolved lists (see open items); code patterns are in
  `xdataset.py` (`EARLY_GROUPS`, `FLOW_GROUP_PATTERNS`).
- #33 E12 audit: no comparison had exactly zero variance, but 4 of 144 had a constant per-seed difference (scipy
  returned near-zero p from catastrophic cancellation). These are now flagged and tested with the exact sign test
  (p = 0.002, Holm 0.047); counts unchanged (15/17/16 of 24). Under the strictest rule (p = 1) they would be 14/16/16;
  both are reported. The same rule applied to S3 changes one Holm p (robust z, W1, C→I, a loss: 0.000 → 0.057); no
  claim depends on it.
- #45 Budget protocol table added. #47 Causal attribution to source attacks removed. #48 IoT robust z: 70.3% at 0.1%
  and 72.2% at 0.5–1%. #54 Achieved FPR column in Table 16. #55 Stage difference and its assumption stated.
- #63 B.3 renamed ("not supported by the aggregate analysis"); "refuted" removed; pooled subgroups acknowledged.

**Revision/editorial items fixed**: #10 (per-day match counts, unmatched → unknown; tolerance/tie rule not in the
archive), #13 (400k/300k driver caps; CIC/CSE training splits subsampled), #15 ("later within each capture and
label"; overlap is in time, not duplicates), #17 (CIC test set differs between label releases, 203,479 vs 202,766; the
earlier "identical" claim was wrong), #18, #19, #20 (reopen branch), #21, #25 (no time bound for the studied model),
#26, #27 (threshold rule scope, order statistic, Fig. 1 labels), #28, #29, #30 (Extra Trees has no bootstrap, so
"per-bootstrap" was wrong), #32 (0.0547, this family only), #34 (two bootstraps described, marginal intervals,
1,000/1,000 valid draws), #36, #37 (oracle chosen by mean over seeds), #38 (family supports), #39 (E15 retrospective),
#40, #41 (candidate shortcut, 0.005 threshold, Fig. 4 labels), #43, #46, #49, #50 (|ΔAUC| < 0.0001; 0.0023/0.1553;
signed means), #51 (paired interval: W5 +0.027 [−0.041, +0.095], full flows +0.064 [+0.032, +0.096], so "no better"
held only at W5), #52, #53, #56, #58 (0.85% / 0.10%), #59, #60, #61, #62, #64 (claim restricted to the short-flow
subset), #65, #66, #67 (unavailable XDP artefacts listed), #68 (colour bar), #70 (+0.014), #71 (PDF metadata; fonts
embedded), #72, #73 (Layeghy & Portmann 2023 and Sarhan et al. 2022 verified on dblp and added), #74 (Guida 3–21
range removed: not verifiable), #76 (ID map E16/E17 ↔ interim E17/E18 and R-run labels; S7 script relabelled).

**Added analyses (no retraining; S11, `revision/e11_recall_change.py`)**, using the R6a (original split) and R6b
(chronological) per-flow scores of the same five seeds:
- Seed intervals of the matched-recall change: CIC W5 −14.4 [−18.4, −10.4] pp, full −19.6 [−20.3, −18.8]; IoT W5
  −11.3 [−29.0, +6.3] (4/5 seeds); CSE and IoT full flows ≈0.
- Joint capture-day bootstrap (1,000 draws; 992 valid for CIC): IoT W5 [−20.3, +5.3]; CIC intervals uninformative
  (five days).
- Common attack mix: CIC recall over the shared families is unchanged (6.6 vs 6.3% at W5), so the CIC collapse follows
  the change of test mix (port scans disappear); the IoT drop remains under a common mix (39.8 → 27.6%), in DDoS.
- New Table `tab:chrono` (checklist page 10) with calibrated recall and achieved FPR; the IoT drop is now described as
  uncertain, and the abstract/conclusion were changed accordingly.

**Not feasible (stated in the paper)**: #11 IoT-23 scenario manifest, #14 identifier-level membership checks, #16
end-time availability, #22 per-dataset schema tables, #24 parity test counts, #42 E7 removed lists, #57 E14
retained-row recomputation, #62 score comparison on common targets, #77 float32 tie counts at W=1 (W=1 score files not
retained), #78 SHAP subgroups (row-level SHAP not retained), and capture-level bootstraps for the three-seed mechanism
runs. #31 and #35 are partly addressed (paired units and seed counts stated; population differences called observed
shifts); #44 and #69 partly (natural retest limited to three groups is stated; figure 3 scales unchanged).

check_numbers: 80/80. Paper: 32 pages.
