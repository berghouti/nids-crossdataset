# Experiment plan (revision 1)

Cells are in `KAGGLE_REVISION_NOTEBOOKS.md`. All training runs on Kaggle CPU; no new GPU run.

| Order | Run | Tier | Issues | Inputs | Output | Cost | Updates in the paper | Reuses |
|---|---|---|---|---|---|---|---|---|
| 0 | models10 (DONE, received 2026-12-18; et_kernel and ftt W1 not rerun) | 1 | 9 | xfixed5 | `models10_results.zip` | done | Table models, Fig. models, Sec. other model families | 3-seed results (seeds 1337, 7, 42) |
| 1 | R0 manifest | 1 | 4 | xfixed5, xnatural | `r0_manifest.zip` | 10 min | Threats (internal validity) | – |
| 2 | R1a scores W5 + flows (DONE, received 2026-12-18) | 1/2 | 11, 13, 14, A, C | xfixed5 | `r1a_scores.zip` | 5–7 h | Calibration section (matched FPR, baselines), new capture-uncertainty paragraph, family transfer, ensembles | E1 models are re-trained identically (unit test checks the E1 ROC-AUC is reproduced) |
| 3 | R2 E10 natural ablations (DONE, received 2026-12-19) | 1 | 6 | xnatural | `r2_natural_ablation.zip` | 6–9 h | Natural-population section: fixed vs natural ablation effects, interaction, direction consistency | fixed-population E6 from xfixed5 (same seeds/config) |
| 4 | R1b scores W1 + W10 (DONE, received 2026-12-19) | 2 | same as R1a | xfixed5 | `r1b_scores.zip` | 5–7 h | same | – |
| 5 | R3 augmentation budget/contamination/weights (DONE, received 2026-12-19) | 2 | 15 | xfixed5 | `r3_augment.zip` | 6–8 h | Calibration section (budget curve, contamination, kernel-model explanation) | – |
| 6 | R4 label variants | 2 | 7 | PC: two CSE folders; Kaggle: xfixed5 + xlabelvar | `r4_labelvar.zip` | 1 h PC + 4–6 h | Label section (staged decomposition) | schedule-label run (fixed3_corrected), CNS2022 run (fixed5) |
| 8 | R6a paired bootstrap (E13) (DONE, received 2026-12-20) | 2 | review 2 | xfixed5 | `r6a_paired.zip` | 6–9 h | CIs for ablation and representation contrasts | scores code of R1 |
| 9 | R6b chronological split (E11) + cross-population test (E14) (DONE, received 2026-12-20) | 1 | review 2 | xfixed5 + xnatural | `r6b_chrono_pop.zip` | 6–9 h | Threats (iii), natural-population section | – |
| 10 | R6c shared families (E15) + termination ablation (E18) + coverage families (DONE, received 2026-12-20) | 1/2 | review 2 | xfixed5, then xnatural | `r6c_families.zip`, `r6c_natural.zip` | 5–8 h each | Gap section, evasion paragraph, Table coverage | – |
| 11 | R6d label variants E (both) and F (40 B) (E17) (DONE, received 2026-12-20) | 2 | review 2 | PC + xfixed5 + xlabelvar2 | `r6d_labelvar.zip` | 1.5 h PC + 3–5 h | Table labelvar | R4 cells |

Not planned in this revision (reasons in `RESEARCH_AUDIT.md`): fourth dataset (D), timeout sensitivity (E),
multi-window combination (F), termination-signal ablation (8), extended shift analysis (B), new kernel benchmarks.

## Analysis after each run

- R1: `.venv/bin/python docs/research/revision/scores_analysis.py <unzipped root>` per model folder.
- R2: E1/E6 rows of `results.csv` per table; the fixed-vs-natural effect difference is paired by seed and direction
  (same code path as `analyses.py` [5], with the natural rows as a second population).
- R3: `calibrate.csv` per (model, table); budget curves by `n_adapt`, contamination by `contamination`.
- R4: E1/E6 rows per variant against fixed3_corrected (schedule) and fixed5 (CNS2022).
- After every update: `check_numbers.py` must pass, `make_figures.py` re-run, paper rebuilt.
