# Independent review of the revised manuscript (revision 1, before the pending Kaggle runs)

> **Update (revision 2, after the 80-item checklist; no retraining).** What changed:
> - *A confound is resolved.* Recall at each split's own threshold, reweighted to a common attack mix (S11), shows
>   that the CIC collapse under the chronological re-split comes from the changed test mix (port scans disappear;
>   common-mix recall 6.6 vs 6.3%), not from timing.
> - *Another claim got weaker.* The IoT-23 drop (37.9 → 26.5% at W=5) now has intervals that include zero (seed
>   [−29.0, +6.3] pp, capture-day bootstrap [−20.3, +5.3]). The paper calls it uncertain, also in the abstract.
> - *Statistics audited.* Degenerate (constant-difference) comparisons in E12 and S3 are tested with an exact sign
>   test, and counts under the strictest rule are reported; the E12 win counts are unchanged.
> - *Errors corrected.* CIC test flows are not identical across label releases; the Extra Trees "per-bootstrap"
>   weighting was wrong; "no better than recalibration" held only at W=5; Table 16's denominator; the IoT robust-z
>   value at 0.1% FPR; the DoS stage counts. The earlier statement in this file that "policy E reproduces CNS2022" was
>   too strong: E is within 0.0286 on the cross mean but differs by 0.188 in one direction, and a non-significant
>   difference is not equivalence.
> - *Precision of wording.* Nominal budgets, contamination counts and weights; record-based end-to-end recall; E11
>   and E15 described as sensitivity and retrospective analyses; causal claims removed (source attacks, SHAP,
>   termination, contamination).
> - *Literature and reproducibility.* Layeghy & Portmann (2023) and Sarhan et al. (2022) verified and added, the
>   novelty claim framed as a combination, and the unverifiable Guida range removed. The unavailable XDP artefacts are
>   listed, and archive identifiers are mapped. Supplementary S11 added; `check_numbers.py` 80/80.
>
> Revised self-assessment:
> - Results 13 → 14 (the CIC split/composition confound is resolved, and the deployment claims are now stated with
>   their uncertainty).
> - Literature 7 → 8 (the two closest cross-dataset/SHAP studies added and verified; the novelty claim narrowed).
> - Unchanged:
>   - Originality 14.
>   - Technical quality 17.
>   - Methodology 15: the checklist sharpened the reporting but added no new controls.
>   - Practical impact and reproducibility 9: the XDP part is still not reproducible from the release, though it is
>     now disclosed precisely.
>   - Writing 7: more exact, but 32 pages and denser.
>
> Total **84/100** (was 82): Accept after minor revision. Remaining weaknesses:
> - The evidence rests on three networks.
> - IoT-23 labels are unaudited.
> - The CSE rule approximations are bounded but not verified at packet level.
> - Several checks need data that were not retained: SHAP subgroups, W=1 float32 ties, identifier-level cohorts.
> - The paper is long.
>
> A fourth independently collected network (UNSW-NB15, check scheduled for 4 January) remains the step most likely to
> raise the score. This is the same reviewer's estimate, not an independent assessment.

> **Update (revision 2, after the second and third reviews; R6a–R6d run and reported).** What changed:
> - *Controls the reviewers asked for are now run.* Matched-FPR comparison (E12, 144 tests); a strictly chronological
>   target split (E11); training on one population and testing on the other (E14); shared attack families only (E15);
>   termination-feature ablation (E18); label policies E and F (E17); a paired bootstrap over capture days (E13).
>   Coverage now includes every attack family.
> - *Several claims got weaker, and the paper says so.* Low-FPR recall of augmentation is split-sensitive: IoT-23
>   37.9 → 26.5% with a similar attack mix; CIC 16.2 → 1.7% with a changed mix, a confound these runs cannot resolve.
>   Only 13 of 54 direction-level ablation effects survive capture-day resampling. The label "interaction" is an
>   observed pattern, not significant after Holm. Training on the tested population is a default, not a rule.
> - *Claims that held.* Augmentation gain (16/18 cells exclude zero under capture resampling) and, on CSE and at
>   W=5, ranking quality under the chronological split (full-flow ROC-AUC drops on CIC and IoT-23, fourth review). Attack composition does not explain the gap (E15). Policy E reproduces CNS2022,
>   and the 40 B extreme changes magnitudes, not directions. Termination counts show no significant dependency.
> - *Presentation and reproducibility.* Formal definitions, model-configuration table, pipeline figure,
>   supplementary files S1–S10, public repository with an availability statement, two verified references,
>   `check_numbers.py` 63/63.
>
> Revised self-assessment:
> - Methodology 14 → 15 (every requested control run, including the chronological split and capture-day resampling).
> - Literature 6 → 7 (two verified references; still a short related-work section).
> - Practical impact and reproducibility 8 → 9 (public code and results, cited supplementary files).
> - Unchanged:
>   - Originality 14.
>   - Technical quality 17.
>   - Results 13: better validated, but the low-FPR deployment claim is now explicitly split-dependent.
>   - Writing 7: clearer structure, but 28 pages and denser.
>
> Total **82/100**: Accept after minor revision, borderline with major because the evidence still rests on three
> networks. Remaining weaknesses: three networks; the CIC split/composition confound; unaudited IoT-23 labels; CSE
> rule approximations, now bounded (policy F) but not verified at packet level; length. A fourth independently
> collected network (UNSW-NB15, check scheduled for 4 January) remains the step most likely to raise the score. This
> is the same reviewer's estimate, not an independent assessment.

> **Update (revision 1g, after R0, R3, R4 and R5; all planned Kaggle runs done).** Weakness 1 is resolved: every
> extension listed there has now been run. R3 gives the augmentation budget (LightGBM +0.075 at W=5 with 100 target
> benign flows; the kernel model needs its augmentation weight capped near 1,000 flows) and shows contamination costs
> recall (0.45 → 0.23 with 1% attacks in the "benign" data). R4 separates the CSE correction: removals alone lower
> transfer, additions alone raise it, and the two interact rather than add; either alone reverses the os_fingerprint
> ablation, while the size results are label-independent (five seeds; CSE test sets differ by policy). R0 rules out
> split leakage and quantifies cross-label temporal overlap and identical feature vectors across splits (up to 15% at
> W=5 on IoT-23; 50–98% at W=1), which can inflate in-domain but not cross-dataset scores. R5 puts every model family
> at ten seeds; extra trees stays at chance.
> Revised self-assessment: Technical quality 16 → 17 (leakage check, contamination test), Methodology 13 → 14 (all
> planned controls run, uniform seeds), Results 12 → 13 (budget and label decomposition validate the deployment and
> label-policy claims), total **79/100**: Accept after minor-to-major revision. Not raised: Originality (14),
> Literature (6; the Guida et al. reference has since been located in its authors' GitHub repository), Writing (7; the paper grew to 25 pages and is denser),
> Practical impact (8). Weaknesses 2–6 remain: three networks only, unaudited IoT-23 labels and unverified CSE
> approximations, t-tests over seeds, length (weakness 6, the reference, is resolved). A fourth independently collected network is
> the step most likely to raise the score further. This is the same reviewer's estimate, not an independent
> assessment.

> **Update (revision 1b, after models10 and R1a).** Weakness 1 is partly resolved: the ten-seed model comparison
> (with paired tests against LightGBM), the target-benign-only baselines, partial AUC / matched-FPR recall and the
> capture-level bootstrap are now run and reported. The baselines give a qualified answer (augmentation adds clear
> low-FPR detection on both enterprise targets, not on IoT-23), which supports a narrower but defensible deployment
> claim. The capture bootstrap shows single-direction values are much less certain than seed intervals suggested.
> Since then R2 and R1b are done too. R2 confirms the os_fingerprint and timing effects but shows the size effect is
> population-specific (full-flow gain +0.020 n.s.; sign reversal at W1/W10); the paper now says so.
> Then still open (since done, see above): R4, R3, R0, extra trees at ten seeds.
> Revised self-assessment: after models10 and R1a, Results 10 → 12 and Methodology 11 → 12 (74/100); after R2 and
> R1b, Methodology 12 → 13 and Technical quality 15 → 16, total **76/100**: Borderline, leaning to accept after a
> minor-to-major revision. This is the same reviewer's estimate, not an independent assessment.

**Summary.** The paper re-extracts three NIDS benchmarks with kernel-equivalent features, evaluates six transfer
directions on fixed and natural populations, ablates feature groups per direction and across learners, and tests
benign recalibration and augmentation with achieved operating points and coverage-adjusted recall.

**Strengths.** Careful control of feature semantics and population; honest reporting of negative and reversed results;
direction-level analysis that corrects a mean-driven narrative; coverage-adjusted recall is a useful and rarely
reported practical metric; the re-arm/flow-boundary observation is original; code, CSVs and consistency checks make
the numbers auditable.

**Weaknesses.**
1. Several central extensions are prepared but not run: target-benign-only baselines (needed to establish the value of
   augmentation), natural-population ablations, staged label decomposition, capture-level uncertainty, and the
   ten-seed model comparison. Until then, RQ3 and RQ4 rest on the fixed population and on seed-only intervals.
2. Three environments only; many conclusions are explicitly direction-specific, which limits generality.
3. CSE label approximations could not be verified at packet level; IoT-23 labels are unaudited.
4. Statistical evidence depends on t-tests over ten seeds; exact tests cannot reach corrected significance.
5. The paper is long (21 pages) and still dense with numbers; the mechanism and boundary sections could move partly
   to an appendix.
6. One reference (Guida et al. 2026) is unverified.

**Scores.**

| Criterion | Max | Score |
|---|---|---|
| Originality and novelty | 20 | 14 |
| Technical and scientific quality | 20 | 15 |
| Methodology and experimental design | 15 | 11 |
| Results and validation | 15 | 10 |
| Literature review | 10 | 6 |
| Academic writing and structure | 10 | 7 |
| Practical impact and reproducibility | 10 | 8 |
| **Total** | 100 | **71** |

The score is lower than the earlier 79 because this review counts the direction dominance, the unrun baselines and
the unverifiable labels against the claims, which the previous assessment did not. With R1 and R2 completed (and the
baselines showing either a clear or no added value of source attacks), I would expect roughly 76–80.

**Recommendation: Borderline (major revision).** The corrected claims are now defensible, but the paper's main
practical claim, that benign augmentation is the recommended deployment step, needs the target-benign-only baseline,
and its shortcut claims need the natural-population ablations.
