# Independent review of the revised manuscript (revision 1, before the pending Kaggle runs)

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
