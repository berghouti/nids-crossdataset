# Research audit (revision 1)

This audit covers the manuscript (`docs/research/paper/main.tex`), the extraction, labelling and experiment code
(`nids/features`, `nids/datasets`, `nids/research/xdataset.py`, `kernel/`), and the archived outputs
(`docs/research/results/`). Every finding below is backed by code or by recomputation from full-precision CSVs
(`docs/research/revision/analyses.py` → `analyses.txt`). "Status" says what was done in this revision.

Severity: **P0** critical validity · **P1** major method/experiment · **P2** additional validation · **P3** writing.

## Reusable results (verified)

| Result set | Location | Verified how |
|---|---|---|
| Fixed-population E1–E7, LightGBM large + kernel, 10 seeds | `results/fixed5_cns2022/*.csv` | `check_numbers.py` reproduces tab:overview and the ablation table |
| E8 calibration, 10 seeds | `results/e8_calibrate/` | source rows reproduce E1 exactly; `n_req` recovered from row order (asserted) |
| E9 natural population, 5 seeds | `results/natural/` | `natural_numbers.py` |
| Other model families, 10 seeds (et_kernel, ftt W1: 3) | `results/models_cns2022/` | `model_numbers.py` |
| Eligibility counts | `results/eligibility/` | sums checked against tab:eligibility |
| CSE label-approximation audit | `results/cse_cns2022/audit/` | exact bound over 4.3 M flows |

## Issues

| # | Issue | Sev. | Evidence | Consequence | Action / status | Retrain | PCAP | Cost |
|---|---|---|---|---|---|---|---|---|
| 1 | Target-benign accounting | P0→P3 | `calibrate()`: augmentation = `pool[:n]`, calibration = `pool[n:n+10000]` of one shuffled training-period benign pool; both drawn from the training split. IoT-23 has 18,971 such flows; the calibration set for augment-10k was **8,971**, not 10,000 (`analyses.txt` [1]). | No leakage or overlap; the manuscript overstated the calibration size for IoT-23. | Text corrected; `_assert_disjoint` now asserts aug/cal/test disjointness in `calibrate` and `scores`; new runs use a common feasible budget (10,000 + 8,000). **Done** | no | no | – |
| 2 | CSE "no payload"/RST approximations; "no HTTP request was ever sent" | P0 | A 60 B IPv4/TCP packet can carry 20 B payload. Raw CSE PCAPs were deleted after extraction, so per-packet verification is impossible. The audit bound shows no evaluated label depends on the approximations; 299,278 excluded flows do. | The claim "proves" was unsupported; the labels of the evaluated flows are not affected. | Reworded as sensitivity analysis; unsupported claim removed; remaining ambiguity quantified. `pcap_check` implemented and tested for if the PCAPs become available. **Done (verification BLOCKED)** | no | yes (unavailable) | – |
| 2b | 70-rule transcription | P1 | `test_rules_transcribed_completely` checks the count and order; rule semantics checked against the notebook during the relabel work. Independent reference CSVs not compared. | Residual transcription risk. | Listed in threats. **Open** | no | no | low |
| 3 | Flow identity across windows | P1 | `flow_uid` = BLAKE2b-64 of (dataset, capture, proto, initiator, responder, first-packet ts). Equal uid ⇒ same first packet and initiator ⇒ the features summarise prefixes of the same packet stream. Merging losses separated from packet-count losses from the eligibility tables (`analyses.txt` [3]): e.g. CSE DoS 97.7% lost to merging at W≤5, IoT-23 98.9% lost to the packet count at W=5. Expected 64-bit collisions ≈ 10⁻³. | "Identical flows" justified as "same flow records"; coverage losses have two distinct causes. | Definition and collision bound added to Method. **Done** | no | no | – |
| 4 | Split / leakage | P1 | Temporal split per (capture, label): train flows of one label may follow test flows of another label in the same capture (by design). CSE multi-host duplicates removed by key hash; IoT-23 derived captures excluded. Test sets were inspected repeatedly during the study. | Temporal independence holds within label only. | Documented in Threats; `xdataset manifest` writes a split manifest with duplicate and ordering checks (R0). **Code done, run PENDING** | no | no | 10 min |
| 4b | E7 importance weighting uses unlabelled target **test** features; benign-quantile and drop-domain-predictive use target **benign** labels | P0 (disclosure) | `run()` E7 code | "Label-free" was inaccurate. | Renamed "without target attack labels", data use described exactly. **Done** | no | no | – |
| 5 | Shortcut effects dominated by one direction | P0 | `analyses.txt` [5]: size (full flows) +0.083 = C→I +0.464, other five +0.007, I→C −0.131 (0/10 seeds); os_fingerprint W5 −0.027 = S→I −0.248, without it +0.017. No group consistent across all six directions. [5b]: the direction signs for size are shared by 5/7 model families. | "Model-independent size shortcut" overstated; the effect is a property of network pairs. | Ablation and model sections rewritten; per-direction forest plot (Fig. ablation_dirs); CSVs `ablation_by_direction*.csv`. **Done** | no | no | – |
| 6 | Ablations not repeated on natural populations | P1 | – | Unknown whether ablation conclusions survive realistic eligibility. | E10 notebook R2 (`compare` on xnatural, 10 seeds, os_fingerprint/size/timing). **PENDING (Kaggle)** | yes | no | 6–9 h CPU |
| 7 | Label correction confounded with attack composition | P1 | CNS2022 removes attempted attacks and adds new families at once. | Causal language "label noise" too strong. | Wording changed to "label policy"; `label_variant` (drop_attempted / add_new) implemented and tested; notebook R4. **PENDING (PC + Kaggle)** | yes | no | 1 h PC + 4–6 h CPU |
| 8 | Role of flow termination | P2 | Mechanism section already stratifies by flow length; no ablation of termination signals (fin/rst counts) alone. | Association only. | Feasible with `run --drop-groups flags` plus a new group; **deferred** (Tier 2/3), stated in threats. | yes | no | 3 h |
| 9 | Ten-seed alternative models | P1 | 3 seeds only; `models10_results.zip` pending. Text said "five further models" with six listed. | Weak model comparison. | Count corrected; 10 seeds merged; paired tests vs LightGBM added. **COMPLETED** | yes | yes | done |
| 10 | Capacity/efficiency | P2 | Kernel cost measured only for 8/16 trees (test-run µbenchmark). | – | Claims limited to verifier acceptance and program CPU time. **Deferred** | no | no | – |
| 11 | Capture-aware uncertainty | P1 | No per-flow scores saved. | CIs are seed-only. | `scores` run (R1) + `scores_analysis.py` capture bootstrap. Threats rewritten ("large test sets do not imply small error"). **PENDING (Kaggle)** | yes | no | in R1 |
| 12 | Statistical testing | P1 | t-test and Holm verified (`analyses.txt` [12]). Exact sign-flip with 10 seeds has minimum p = 0.00195, so Holm over 28 tests cannot go below 0.055. Wilcoxon agrees in sign/order. | Significance relies on the t-test's normality assumption. | Stated in Method; "equal" → "similar observed means". **Done** | no | no | – |
| 13 | "Same FPR" claim | P0 | W5: recalibration 1.15%, augmentation 1.29% achieved FPR (maxima 2.6%, 2.2%). | The abstract was wrong. | Corrected everywhere; recall at 0.1/0.5/1/2% FPR and pAUC prepared (R1). **Done (text) / PENDING (matched-FPR)** | yes | no | in R1 |
| 14 | Target-benign-only baselines | P1 | Missing. | Value of source attacks beyond target normality unknown. | Isolation Forest and robust-z with equal budget in `scores` (R1); stated as open in paper. **PENDING** | yes | no | in R1 |
| 15 | Augmentation budget / contamination / kernel degradation | P2 | Only 1k/10k budgets, clean. | Kernel-model "capacity" explanation untested. | `calibrate --aug-contamination --aug-weight-total`; notebook R3; text says "presumably … not tested". **PENDING** | yes | no | 6–8 h |
| 16 | Alert burden | P2 | Computed from observed W5 operating points (`alert_burden_w5.csv`). | – | Paragraph + Fig. burden; marked hypothetical. **Done** | no | no | – |
| 17 | Coverage-aware detection | P1 | End-to-end recall = Σ_f eligible_f × recall_f / Σ_f N_f (uniform within-class sampling). IoT W5 augmented: conditional 0.81, end-to-end 0.011. | Conditional metrics hid unclassified attacks. | Table coverage + text; families without a recall column reported as not estimable. **Done** | no | no | – |
| 18 | Pooled-training wording | P0 | "Always worse with CSE as target" false for kernel W10/flows. Pooled vs mean of sources: 18/24 better, +0.042 (11 sig. better, 4 worse). | Oracle comparison presented as the only reference. | Section rewritten with oracle and deployable references. **Done** | no | no | – |
| 19 | E7 audit | P1 | See 4b. Fraction of dropped features fixed a priori (len/4); weights clipped [0.05, 20]; no tuning on target. | – | Documented in paper. **Done** | no | no | – |
| 20 | Timing equivalence | P1 | Kernel: `bpf_ktime_get_ns`, ns difference truncated to µs; extractor: µs capture timestamps; both clip <0 to 0 and saturate at 2³²−1. ≤1 µs difference with identical inputs; different clock source live. Parity test excludes time features. | "Kernel-equivalent" overstated for timing. | Method + intro corrected. **Done (live-clock measurement not possible here)** | no | no | – |
| 21 | Kernel performance reporting | P2 | Existing text already limits to program CPU time in a VM. | – | Kept; no new claims. **Verified** | no | no | – |
| A | Family-matched transfer | P2 | Needs per-flow scores. | – | In `scores_analysis.py` [A] (family vs all benign). **PENDING (R1)** | – | no | – |
| B | Distribution shift vs transfer | P3 | E5 exists; correlations over 6 directions not informative. | – | Not extended. **Deferred** | | | |
| C | Seed ensembles | P2 | Needs scores. | – | `scores_analysis.py` [C]. **PENDING (R1)** | | | |
| D | Fourth dataset | P2 | Not feasible in this revision (download + extraction on PC). | External validity. | Threats; future work. **Deferred** | | | |
| E | Timeout sensitivity | P3 | – | – | Deferred. | | | |
| F | Multi-window | P3 | Prepared tables drop flow keys; joining across tables needs a new prepare. | – | Deferred. | | | |
| L1 | Reference *Guida et al. 2026* could not be located by web search | P1 | Search returned no record of the title. | Citation may be unpublished or mis-titled. | **Author must verify** before submission (keep only if the paper is accessible). | RESOLVED 2026-12-19: the author found the same BibTeX entry (authors, title, TPS 2026) in the authors' GitHub repository; refs.bib already matched it. The figures quoted from it (3–21 macro-F1 points at three packets) should still be checked against the paper itself. | | |
| L2 | Other references | P3 | Pinto et al. (ICISSP 2025, DOI 10.5220/0013131900003899) and Cantone et al. (IEEE Access 2024, DOI 10.1109/ACCESS.2024.3472907) confirmed; Verkerken et al. 2022 added. | – | **Done** | | | |
| W | Writing (Phase 14 list) | P3 | "applies directly to a deployable system", "model-independent", "equal", "rarely helps", "always worse", "fixes", "same FPR", "proves" | Overclaims | All replaced (grep in CHANGELOG). **Done** | | | |

## Dependencies

R1 (scores) feeds issues 11, 13, 14, A, C. R2 feeds 6. R3 feeds 15. R4 needs the PC step first and feeds 7.
`models10_results.zip` feeds 9 and updates Table models / Fig. models. None of these blocks the corrections already
made; each will update specific sections listed in `EXPERIMENT_PLAN.md`.
