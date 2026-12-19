# Research protocol: cross-dataset generalisation and shortcut learning in early-packet NIDS

Status: first real results on `early_w5` (run 3, 10 seeds; see section 9). Other tables not run yet.

## 1. Motivation
NIDS papers routinely report >99% accuracy on CIC-IDS2017 / CSE-CIC-IDS2018, yet models trained on one dataset
collapse on another. The usual explanation is "different networks", but two confounds are rarely separated:
1. **Feature-extraction confound**: each dataset's CSVs come from different CICFlowMeter versions/bugs and different
   tools (Argus, Zeek, nfdump), so features are not the same quantities across datasets.
2. **Shortcut learning**: models exploit testbed artefacts (attacker OS TCP windows, fixed ports, tool timing)
   instead of attack behaviour.

This project re-extracted every dataset **from raw PCAP with one implementation** whose semantics are identical to a
deployable in-kernel detector (bit-exact parity tests). That removes confound 1 and lets us measure confound 2.

## 2. Research questions and hypotheses
| RQ | Question | Hypothesis |
|---|---|---|
| RQ1 | How large is the cross-dataset gap when extraction is identical? | Large drops remain (H1): the gap is not only an extraction artefact |
| RQ2 | Which features carry the gap? | A few testbed-revealing features (TCP initial windows, first flags, responder port) dominate importance in-domain and are the most dataset-identifiable (H2) |
| RQ3 | Does removing shortcut features improve transfer? | Removing them costs little in-domain and improves (or preserves) cross-dataset performance (H3) |
| RQ4 | Do label-free domain-adaptation methods help? | Benign-anchored normalisation and importance weighting recover part of the gap without target attack labels (H4) |
| RQ5 | How does the gap depend on how early we decide (W=1..20) and on model capacity (kernel-budget vs large GBDT)? | Earlier windows rely more on handshake artefacts -> larger gap (H5) |
| (RQ6, optional) | Is the gap smaller with identical extraction than with the datasets' original CICFlowMeter CSVs? | Yes, partly (quantifies confound 1) |

## 3. Data
| Dataset | Flows extracted | Families used | Notes |
|---|---|---|---|
| CIC-IDS2017 | 2.04 M | dos, ddos, bruteforce, portscan, botnet_c2, web_attack | ORIGINAL CIC release labels (TrafficLabelling `*.pcap_ISCX.csv`), verified on the extraction PC 2026-12-12: no "Attempted" labels; Distrinet-corrected labels NOT used |
| CSE-CIC-IDS2018 | 62.1 M | dos, ddos, bruteforce, botnet_c2, (web_attack: 432 flows) | schedule labels, measured offset +4 h; per-host duplicate captures -> dedup |
| IoT-23 | ~325 M (in progress) | portscan, botnet_c2, ddos, malware_other | derived cut-down captures excluded (leakage) |

Shared label space: binary benign vs attack (main), plus per-family recall for families present in 2+ datasets.
`unknown` flows are excluded. Infiltration (17 flows in CSE) is not analysed.

## 4. Sampling, deduplication, splits (`prepare`)
* **Caps per class** (default 600 k benign, 150 k per attack label) using exact label counts from the extraction
  markers; sampling is a **deterministic hash** of (protocol, unordered endpoints, start second), so the same flow
  captured on two hosts is kept or dropped together, and duplicates are removed after sampling.
* **Kernel semantics**: for early tables only flows that reached W packets (or ended by FIN/RST) are kept.
* **Splits**: temporal within each (capture file, label): earliest 70% train, next 5% gap (dropped), last 25% test.
  Every family is in both splits; no flow crosses; time order preserved (asserted in tests).
* Excluded by default (IoT-23): `*.only<N>.pcap`, `*.irc.pcap`, Capture-35-1 filtered views, `telnet.pcap`,
  `test.pcap` (cuts of a scenario's main capture).

## 5. Experiments (`run`)
| ID | What | Output |
|---|---|---|
| E1 | Transfer matrix: train on A's train split, test on each B's test split (3 seeds, LightGBM + kernel-budget GBDT) | PR-AUC, ROC-AUC, recall/FPR at the source threshold, per-family recall |
| E2 | Leave-one-dataset-out: train on all-but-B, test on B | PR-AUC |
| E3 | Attribution: mean abs TreeSHAP per feature per training dataset; Spearman agreement of importance ranks | `E3_importance*.csv` |
| E4 | Dataset identifiability: balanced accuracy of predicting the DATASET from same-class flows (all features; each feature alone) | `E4_dataset_identifiability.csv` |
| E5 | Distribution shift: KS statistic per feature, per class, per dataset pair | `E5_shift_ks.csv` |
| E6 | Ablation: remove each feature group (OS fingerprint, port, protocol, size, volume, timing, flags) | change in in-domain vs cross PR-AUC |
| E7 | Label-free domain adaptation: benign-quantile normalisation, importance weighting (domain classifier), invariant subset (drop most dataset-identifiable features) | cross-dataset PR-AUC vs E1 |

**Thresholds** are fixed on the training domain's validation data at FPR 1% (an operator cannot tune on unseen
attacks). PR-AUC is threshold-free; recall/FPR show the operational effect of the threshold shift.

**Shortcut criterion** (RQ2/RQ3): a feature group is a shortcut if (a) it ranks high in E3 for the training dataset,
(b) it is highly dataset-identifiable in E4 *within the same class*, and (c) removing it (E6) costs little
in-domain but does not hurt, or improves, cross-dataset performance.

Run E1-E7 for `early_w1, early_w3, early_w5, early_w10, early_w20` (RQ5) and `flows` (full-flow reference).

## 6. Threats to validity
* **Label quality** differs: CIC CSV join (99.8% matched) vs schedule windows (CSE) vs Zeek (IoT-23). Mitigation:
  report per-family results. CIC-2017 uses the ORIGINAL labels (verified 2026-12-12; an earlier note claiming the
  Distrinet-corrected labels was wrong). Follow-up: re-label with the corrected CSVs and re-run (labels only).
* **Class-prior shift** between datasets inflates/deflates PR-AUC: report ROC-AUC and per-family recall too.
* **Family mismatch**: some families exist in one dataset only; the binary task mixes families. Mitigation: per-family
  recall on shared families; optional family-restricted runs.
* **Sampling**: caps change priors; results reported with the sampling rates (`*.json`) and 3 seeds.
* **Temporal split within captures** can leak session-level context between train/test of the same capture; it is
  still stricter than random splits and identical across datasets. A leave-capture-out variant is a robustness check.
* **Kernel semantics** (early windows, flow re-arming) differ from CICFlowMeter: intended (deployability), but
  results do not transfer 1:1 to CICFlowMeter-feature papers (RQ6 addresses this).

## 7. Related work to position against (to verify and complete)
Engelen et al. 2021 (CIC-IDS2017 troubleshooting); Lanvin et al. 2022 (CIC-IDS2017 errors); Arp et al. (Dos and
Don'ts of ML in security); Sarhan et al. (NetFlow v2 standard feature sets / cross-dataset evaluation); Layeghy et
al. (cross-domain NIDS evaluation); Apruzzese et al. (cross-evaluation of NIDS); shortcut learning (Geirhos et al.
2020). Check recent work on dataset artefacts in NIDS before claiming novelty.

## 8. How to run
See `python -m nids.research.xdataset prepare -h` and `run -h`; step-by-step commands are in the README section
"Research: cross-dataset" and in the chat log of 2026-12-10.

## 9. Results so far: `early_w5`, run 3 (10 seeds, 2026-12)
Test sets: CIC-2017 210k flows (30% attack), CSE-2018 288k (48%), IoT-23 104k (78%). ROC-AUC, mean over 10 seeds.
Runs 1-2 were superseded: run 1 sampled IoT-23 from all flows instead of flows that reach W (8k test flows).

**Supported (stable across runs and seeds)**
1. In-domain 0.99-1.00 everywhere. CIC-2017 <-> CSE-2018 transfer partly (LightGBM 0.88 / 0.88, kernel 0.87 / 0.78).
   Every pair involving IoT-23 is 0.37-0.60; LightGBM CSE -> IoT is consistently inverted (0.375 +- 0.015).
2. Underspecification: identical in-domain scores, cross-dataset spread over seeds up to 0.37
   (kernel CSE -> IoT 0.40-0.77; kernel IoT -> CSE 0.43-0.77; LightGBM CIC -> IoT 0.46-0.79). The kernel model has no
   bagging: only the 15% validation hold-out differs between seeds. CIC <-> CSE LightGBM spread is only 0.86-0.90.
3. Thresholds fixed at 1% FPR on the source give 0.4-84% FPR on targets.
4. Family-dependent transfer: brute force transfers (0.74-1.00 CIC <-> CSE); CIC DDoS is caught in CSE at 0.21
   (both models, all runs). IoT-23 `malware_other` gets mean scores <= 0.02 from every enterprise model (never seen).
5. Negative transfer: adding IoT-23 to training lowers ROC-AUC on CIC (0.767 vs 0.876 CSE-only) and CSE
   (0.771 vs 0.881 CIC-only).
6. Datasets are 98.7% identifiable from benign flows alone.
7. **TCP-initial-window shortcut (E6):** removing `win_init_fwd/bwd, flags_first` costs 0.000 in-domain and raises
   mean cross-dataset ROC-AUC by +0.063 +- 0.026, positive in 10/10 seeds. The effect is concentrated in
   CIC -> IoT (+0.40: about 0.50 -> 0.90) and CSE -> IoT (+0.06); it is negative for CSE -> CIC (-0.04) and
   IoT -> CSE (-0.04). Interpretation to verify: CIC-2017 attack hosts have distinctive TCP stacks.
8. **E7:** importance weighting +0.049 +- 0.020 (10/10 seeds), almost all from CIC -> IoT (+0.23).
   Benign-quantile normalisation is pair-dependent (-0.44 to +0.50): unusable. Dropping the most
   dataset-revealing features: +0.002 (no effect).

**Not supported:** a general "small kernel model transfers better" (it does not on CIC <-> CSE); port, size,
volume and flag groups as shortcuts (effects within seed noise).

**Next:** (a) the whole battery without the OS-fingerprint group (`run --drop-groups os_fingerprint`), for both
models; (b) `flows` and `early_w1` tables (RQ5; `early_w5` keeps only atypical port scans); (c) inspect
`win_init_*` values per dataset and label to confirm the mechanism of finding 7.

## 10. Window sweep and shortcut-free run (5 seeds, from the reports; per-seed CSVs pending)
Mean cross-dataset ROC-AUC over the 6 train->test pairs:

| table | kernel | LightGBM | E6: removing OS fingerprint (cross / in-domain) |
|---|---|---|---|
| early_w1 | 0.616 | 0.546 | +0.073 / -0.004 |
| early_w5 (10 seeds) | 0.668 | 0.624 | +0.063 / 0.000 |
| early_w10 | 0.666 | 0.681 | +0.051 / -0.001 |
| flows | 0.526 | 0.631 | +0.055 / 0.000 (port +0.071, size +0.069 too) |
| **early_w5 without OS fingerprint** | **0.724** | **0.691** | (removed) |

* The OS-fingerprint shortcut appears at every window, with near-zero in-domain cost; strongest at W=1.
* Removing it: CIC -> IoT goes 0.58 -> 0.94 (kernel) and 0.50 -> 0.94 (LightGBM), seed sd 0.10 -> 0.002-0.007;
  kernel CIC -> IoT recall 0.93 at 1.1% FPR (threshold transfers). Costs: CSE -> CIC -0.03/-0.04, IoT -> CIC -0.07/-0.03.
* H5 (earlier decision -> larger gap) is NOT supported: full-flow models do not transfer better; enterprise -> IoT is
  strongly inverted on `flows` (0.11-0.35) and `early_w1` (0.08-0.15). The shortcut-free W=5 kernel model has the best
  mean transfer of all configurations.
* Confound: each window keeps a different population (IoT-23 test 270k flows at W=1, 104k at W=5, 58k at W=10;
  attack share 0.44 / 0.78 / 0.88). A fixed-population comparison (flows reaching W=10 evaluated at W=1, 5, 10) is
  needed before any claim about the window itself.

### 10.1 With 95% intervals over seeds (`docs/research/summary.md`, `python -m nids.research.xsummary`)
* OS-fingerprint shortcut (E6, LightGBM, paired by seed): W=1 +0.073 ± 0.017 (5/5 seeds, p=3e-4); W=5 +0.063 ± 0.018
  (10/10, p=3e-5); W=10 +0.051 ± 0.015 (5/5, p=7e-4); flows +0.055 ± 0.056 (4/5, p=0.054, not significant).
  On flows, port (+0.071 ± 0.035, p=0.005) and size (+0.069 ± 0.028, p=0.002) are the significant shortcuts.
  The pair that benefits changes with the window (W=5: CIC -> IoT +0.40; W=1: IoT -> CSE +0.18).
* Shortcut-free W=5 vs full W=5 (paired by seed): LightGBM mean cross +0.055 ± 0.023 (significant); kernel
  +0.049 ± 0.058 (NOT significant overall; only CIC -> IoT +0.318 ± 0.108, p=0.001). LightGBM CSE -> CIC -0.044.
  Corrects section 10: "best transfer" holds for the mean, but the kernel gain is not significant across pairs.
* Label-free DA is unreliable: each method's sign flips with the window (benign-quantile +0.197 at W=1, +0.091 on
  flows, ~0 at W=5/10; importance weighting +0.049 at W=5, -0.041 at W=10 and on flows) and single pairs swing +-0.6.
* Fixed-population comparison now possible: `prepare --population early_w10` keeps exactly the same flows in every table.

## 11. Closest related work found (2026-12-11 search; verify against the papers before citing)
* **Guida et al., "Shortcut Learning in Early Intrusion Detection: Header Fingerprints Across Four Datasets",
  IEEE TPS 2026** (artifact: github.com/micheleguidaa/early-nids-artifact). Own flow reconstruction, first 1-5 packets,
  CIC-IDS2017/2018, ToN-IoT, CIC-IoT2023; random forest + byte models; 5 seeds, paired differences. Removing the two
  initial-TCP-window features at 3 packets costs 10/16/21/3 macro-F1 points IN-DOMAIN. Explicitly within-dataset only
  ("generalization to unseen hosts and tools is not tested here"); no kernel deployment (per README).
  -> Same shortcut family, but we show its CROSS-dataset consequence (removing it costs ~0 in-domain ROC-AUC and
  significantly improves transfer, collapsing seed variance on CIC -> IoT), add IoT-23 and full flows, and deploy in XDP.
  Contrast to discuss: their in-domain cost (multi-class macro-F1) vs our ~0 (binary ROC-AUC).
* **Flow exporter effect:** Pinto et al. 2024 (arXiv 2412.14021, HERA re-extraction of UNSW-NB15/CIC-IDS2017) and the IoT
  follow-up (arXiv 2511.08345: Bot-IoT, IoT-23, CICIoT23); a ResearchGate preprint "Flow Exporter Provenance as a Major
  Confounder in Cross-Dataset IoT Intrusion Detection" (reports seed sd up to 0.18 AUC). -> Our "identical extraction"
  premise is shared; not novel on its own.
* **Cross-dataset NIDS:** e.g. arXiv 2402.10974 (cross-dataset generalisation of ML NIDS); many CIC-2017 -> CSE-2018 studies
  on CICFlowMeter CSVs. Underspecification: D'Amour et al., JMLR 2022.
* Positioning: novelty = combination (identical kernel-equivalent extraction from PCAP x cross-dataset x early windows
  x paired shortcut ablation x underspecification linked to the shortcut x in-kernel deployment), not any single part.

## 12. Fixed population (flows eligible at W=10; 3 seeds; `docs/research/summary_fixed.md`)
Mean cross ROC-AUC, kernel / LightGBM: W=1 0.630 / 0.625, W=5 0.640 / 0.748, W=10 0.668 / 0.683, flows 0.519 / 0.590.
* Full-flow models transfer WORST on both populations -> "seeing the whole flow does not generalise better" holds.
* The OS-fingerprint effect is population-dependent: on >=10-packet flows it is +0.044 (W=10, p=0.017), ~0 at W=5
  (-0.002 +- 0.040) and n.s. at W=1/flows. On this population CIC -> IoT at W=5 already reaches 0.89 / 0.91 WITHOUT
  removing it (vs 0.58 / 0.50 on the W=5 population), and IoT benign mean scores drop from 0.27-0.44 to 0.01-0.05.
  => the shortcut's harm sits in short IoT-23 flows (5-9 packets) whose TCP windows look like CIC attackers'.
  To verify with `xdataset explain` on the W=5 vs fixed W=5 parquets.
* Full flows: direction (+0.068), size (+0.060), volume (+0.031) removals help cross (3/3 seeds, p<0.03).
* E7 on full flows is positive in both populations (benign-quantile +0.133 here, +0.091 before) -> the one stable DA result.
* Caveat: CIC/CSE W=1 and W=5 tables hold ~13% fewer test flows than W=10/flows (204k vs 235k; attack share
  0.30 vs 0.39): some W=10-eligible flows are missing from the W=1/W=5 samples. Check with `xdataset popcheck`.

## 13. Mechanism (descriptive `explain`, W=5; one of the two runs, to confirm which)
* CSE-2018 -> IoT-23 inversion: CSE attacks all carry win_init_bwd in {26883, 0, 26847}; only 5% of CSE benign do (CSE
  benign hosts virtually always answer the SYN), but 80% of IoT-23 benign flows have win_init_bwd = 0 (no TCP reply /
  non-TCP). "No answer = attack" is a testbed artefact of CSE that is false on an IoT network. Same for ports
  (CSE attack ports 21/22/8080: 26% of IoT benign).
* CSE flags_first = 194 (SYN+ECE+CWR, ECN setup) in ~60% of BOTH classes vs 2 (plain SYN) in CIC/IoT: pure dataset
  identity (feeds E4), not class information.
* CIC-2017: no single window value is attack-pure; 1024 (31% of attacks vs 5% of benign; nmap's default SYN window)
  is enriched. The CIC -> IoT shortcut is therefore multivariate; single-feature analysis does not explain it.

## 14. Why the fixed population was not fixed: flow boundaries depend on W

`popcheck` (CIC-2017, `early_w5` against flows eligible in `early_w10`): 28.1% of DDoS, 78.0% of DoS and 1.5% of
benign W=10 flows **do not exist** in `early_w5`. None of them is "present but not eligible". All other families
are at 0%.

The cause is the kernel re-arm rule (ADR-014). A TCP SYN without ACK starts a new flow only if the current flow
was *terminated*, meaning it saw FIN/RST **inside its window**.
- A short connection with its FIN at packets 6–10 is terminated at W=10, so the next connection on the same
  5-tuple (source-port reuse) is a new flow.
- At W=5 the same connection was classified at packet 5 without a FIN, so it is not terminated. Every later
  connection on that 5-tuple joins the old flow until 120 s of idle.

The DoS/DDoS tools (Hulk, GoldenEye, slowloris, LOIC) open huge numbers of short HTTP connections from a few
hosts, so source ports are reused within 120 s. A unit test (`test_flow_boundaries_depend_on_window`) reproduces
it: three connections on one 5-tuple give 3 flows at W=10 and 1 at W=5.

Consequences:
1. **Results:** the section 12 "fixed population" (eligible at W=10) is not shared by W=1/W=5. Their CIC/CSE test
   sets are about 13% smaller and contain fewer DoS flows (attack share 0.30 vs 0.39). Section 12 comparisons
   *across W* for CIC/CSE are therefore confounded. IoT-23 is not affected (58.2k in every table), and within-W
   comparisons (E6 ablation, kernel vs lgbm) are unaffected.
2. **Fix:** `prepare --population early_w1,early_w5,early_w10,flows` now keeps only flows eligible in **all**
   listed tables (per-file intersection of `flow_uid`). Use the same value for every table being compared.
3. **Security (detection gap, not a research artefact):** a deployed kernel at small W never classifies the
   later connections on a reused 5-tuple. Each one is folded into a flow already classified as benign at packet
   W. An attacker who opens one benign-looking connection and then reuses its source port within the idle timeout
   is not re-examined by L1. This needs a threat-model entry and a decision: re-arm on SYN-without-ACK after
   classification, regardless of FIN.

## 15. Truly fixed population (eligible in W=1, W=5, W=10 and flows; 5 seeds; `docs/research/summary_fixed2.md`)

The population check passes: every table has identical test sets. CIC-2017 has 203,479 flows (attack share 0.304),
CSE-2018 288,601 (0.477) and IoT-23 58,239 (0.883).
Raw per-seed results are in `docs/research/results/fixed2/`. Section 15 supersedes section 12 wherever they differ.

**Mean cross-dataset ROC-AUC (kernel / lgbm):**

| W=1 | W=5 | W=10 | flows |
|---|---|---|---|
| 0.654 / 0.667 | 0.699 / 0.728 | 0.639 / 0.646 | 0.597 / 0.605 |

Paired differences for lgbm:
- W=5 − W=10: +0.082±0.018
- W=1 − W=5: −0.061±0.018
- W=10 − flows: +0.041±0.020

Full flows remain the worst-transferring representation, as in every earlier population. **However, the best
window is pair-dependent, and the mean is dominated by CIC→IoT.** For lgbm, CIC→IoT gives 0.38, 0.91, 0.43 and
0.26 at W=1, W=5, W=10 and flows. CSE→IoT reverses the pattern (0.83, 0.55, 0.73, 0.78). Claim only "transfer is
strongly non-monotonic in W and pair-specific", not "W=5 transfers best".

**os_fingerprint ablation (lgbm, paired):**

| Window | Δ cross ROC-AUC | Seeds positive | p | Pairs |
|---|---|---|---|---|
| W=10 | **+0.092±0.009** | 5/5 | 1e-5 | positive in all 6 pairs (+0.04 to +0.18), in-domain cost −0.001 |
| W=5 | +0.029±0.016 | 5/5 | 0.008 | |
| W=1 | −0.018±0.015 | 1/5 | 0.026 | CSE→IoT −0.275, CIC→IoT −0.103 |
| flows | +0.014 (n.s.) | | | |

At W=1 the removal hurts on this population (sign reversed vs section 10). The robust claim is therefore limited
to W≥5, and is strongest at W=10. Other shortcut groups:
- W=10: `flags` +0.042 (5/5, p=0.003).
- flows: `size` +0.092 (5/5, p=8e-4), `direction` +0.039 and `port` +0.027. This is consistent with sections 10
  and 12.

**E7 adaptation becomes consistent with more features.** `drop_domain_predictive`:
- flows: +0.161±0.014 (5/5).
- W=10: +0.063±0.013 (5/5).
- W=5: −0.012.

`benign_quantile_norm`:
- flows: +0.112 (5/5).
- W=10: +0.056 (5/5).
- W=1 and W=5: negative.

Hypothesis, untested: with many redundant features, dropping or normalizing domain-specific ones leaves enough
signal; with few, it removes the signal itself.

**Thresholds still do not transfer.** CIC-trained lgbm at W=5 ranks IoT well (ROC 0.91), but mean scores are tiny
(IoT benign 0.014, IoT portscan 0.16). Only the ranking transfers, not the operating point.

**Underspecification persists.** Kernel CSE→IoT at W=5 ranges from 0.40 to 0.69 over 5 seeds.

**Mechanism on the fixed W=5 population (`explain`) is the same as section 13.**
- CSE's attack-only `win_init_bwd` values {0, 26847, 26883} cover 100% of CSE attacks and 80.2% of IoT benign.
- CSE attack ports {21, 22, 8080} cover 26% of IoT benign.
- New: CIC also has `win_init_bwd = 0` enriched (61% of attacks vs 9% of benign), covering 79.9% of IoT benign. This
  is a candidate cause of CIC→IoT failing at W=10 and flows. Why it does not fail at W=5 needs the model-based
  (SHAP interaction) analysis.
- IoT attacks carry crafted first-packet flags (191, 255) and `win_init_fwd = 0` (57%). These are IoT-23 tool
  signatures absent elsewhere.

## 16. Model-based mechanism of CIC→IoT across windows (`interact`, lgbm, 3 seeds, same flows)

Source: `docs/research/results/interact/`. Flows are grouped by the number of packets inside the W=10 window, and the
groups are identical at W=5 and W=10.

**IoT-23 ROC-AUC (CIC-trained) by flow length:**

| Flow length | Share of IoT test | W=5 | W=10 |
|---|---|---|---|
| < 5 packets | 79% | 0.944 | **0.376** (0.34–0.40) |
| 5–9 packets | 5% | 0.771 | 0.656 |
| ≥ 10 packets | 16% | 0.752 | 0.700 |

The W=10 collapse (0.907 → 0.450 overall) is located almost entirely in the short flows. These are flows that ended
(FIN/RST) before 10 packets.

**Mechanism: the W=10 model learns "ended before 10 packets → attack".**
- In the CIC test sample, 62% of attacks but only 15% of benign flows have < 5 packets.
- The W=10 model gives `fwd_pkts` +4.5 log-odds on short CIC attacks and +2.0 on short CIC benign flows, and
  −1.0/−1.7 on long ones.
- 83% of IoT-23 benign flows are short (unanswered or short-lived connections; compare `win_init_bwd = 0` in
  section 15). `fwd_pkts` pushes them by +2.5 at W=10 against +0.06 at W=5.
- At W=5 `fwd_pkts` carries almost nothing (|SHAP| ≤ 0.35 in every group). The model relies instead on
  `duration_us`, which pushes IoT benign *down* (−2.1) and transfers.

Within the short IoT flows, the W=10 model also ranks attacks below benign (mean score 0.008 vs 0.136). It has no
learned way to separate short benign from short attack traffic. The pairwise interactions are smaller than the main
effects. The largest is `fwd_pkts × iat_min_us`, −1.5 on IoT benign at W=10, partly offsetting the `fwd_pkts` main
effect. The CIC→IoT failure is therefore mainly a *window-length artefact*, not a header-value shortcut: how early a
flow terminates relative to W is attack-indicative in the CIC lab and benign-typical on the IoT network.

Caveats:
- One direction only. The CSE→IoT reverse case was not run.
- Removing the `volume` group at W=10 barely helped (E6, +0.007). Timing/duration features probably carry the same
  "ended early" information, so a fix would need to remove the termination signal itself, not one feature group.
  This is untested.

## 17. Model-based mechanism of CSE→IoT (`interact`, lgbm, 3 seeds) — corrects section 13

Source: `docs/research/results/interact/cse_to_iot.md`.

**IoT-23 ROC-AUC (CSE-trained) by flow length:**

| Flow length | W=5 | W=10 |
|---|---|---|
| all | 0.582 | 0.707 |
| < 5 packets | 0.586 | 0.750 |
| 5–9 packets | 0.358 | 0.451 |
| ≥ 10 packets | 0.708 | 0.758 |

CSE→IoT is the mirror case of CIC→IoT: better at W=10, and better in every length group.

- **Port shortcut, at W=5 only.** `resp_port` pushes IoT benign flows towards "attack" by +1.42 log-odds at W=5
  (+1.96 on short flows) and *down* by −0.91 at W=10. This matches the descriptive finding that CSE attack ports
  (21, 22, 8080) cover 26% of IoT benign, port 22 alone 19%.
- **The dominant CSE shortcut does not fire on IoT.** `win_init_fwd` is the strongest feature in the source (+5.9 on
  CSE attacks, −2.8 on CSE benign at W=5; CSE attack tools use windows 26883/65535). On IoT flows its contribution is
  close to 0 (−0.7 to +0.3), so it gives no signal there.
- **Missed attacks rather than false alarms.** `win_init_bwd` pushes IoT-23 *attacks* strongly towards benign (−3.2
  at W=5, −4.0 at W=10). The IoT attack responders' windows (39620, 64206) never occur among CSE attacks.
- **Correction to section 13.** The model does *not* use `win_init_bwd = 0` ("no reply") to raise IoT benign scores:
  the mean contribution on IoT benign is negative (−0.72 at W=5, −1.69 at W=10). The descriptive overlap (80% of IoT
  benign on CSE attack-only values) did not translate into model behaviour, presumably because other features
  (duration, iat) dominate those flows. The descriptive "no reply = attack" explanation of the CSE→IoT inversion is
  therefore withdrawn. The port overlap is confirmed by the model.
- The original 0.375 inversion was on the W=5-only population. On the fixed population, CSE→IoT at W=5 is 0.55–0.58,
  poor but not inverted. Only the 5–9 packet group stays below 0.5 at both windows.

## 18. Review response (2026-12-12): multiple testing, E2/E5, positioning

**Holm correction over the 28 E6 tests** (7 groups × 4 representations, lgbm, fixed2):
- Improvements that survive: `os_fingerprint` at W=10 (p_Holm = 3e-4), full-flow `size` (0.020) and full-flow
  `direction` (0.033).
- Harmful removals that survive: `timing` at W=5 and W=10, `size` at W=5.
- **No longer significant:** `os_fingerprint` at W=5 (p=0.008 → p_Holm 0.16), `flags` at W=10 (0.07) and `port`
  everywhere.

The W=5 shortcut claim is therefore downgraded to "consistent in 5/5 seeds, not significant after correction".
Sections 10 and 15 are superseded on this point.

**E2 (leave-one-dataset-out):** the pooled model is below the better single source in 19 of 24 cases. Pooled
CIC+CSE scores 0.254 (W=10) and 0.202 (flows) on IoT-23, below both single sources.

**E5 (KS, W=5):** mean benign KS is 0.28 for CIC–CSE, 0.57 for CIC–IoT and 0.63 for CSE–IoT, matching the transfer
ordering. Raw file: `results/fixed2/extra/early_w5_E5_shift_ks.csv`.

**Related work added:**
- D'hooge et al., DIMVA 2022: destination port as a metadata shortcut.
- Cantone et al., arXiv:2402.10974: cross-dataset CIC-2017/2018 with the original features.
- Pinto et al., ICISSP 2025: reference corrected.
- Guida et al. 2026 could not be found by web search; its venue is unconfirmed.

## 19. Label-source correction (2026-12-12)
A check of `label_raw` over all five CIC `early_w5` files on the extraction PC gave the original CIC label set
(`BENIGN`, `Bot`, `PortScan`, `Web Attack ? Brute Force` (broken dash, as in the release), ...; 3,813 unmatched) and no `- Attempted` labels; the label
CSVs are the original `*.pcap_ISCX.csv` files. All results therefore use the ORIGINAL CIC-IDS2017 labels. The paper
and sections 3 and 6 were corrected. Consequence: failed/attempted attacks are labelled as attacks; they are short
flows and may contribute to the CIC->IoT flow-length shortcut (section 16). Follow-up: re-label CIC with the
Distrinet-corrected CSVs (attempted -> unknown) and re-run fixed2 + interact; features need not be re-extracted.
Tool: `python -m nids.datasets.cic_relabel --features <features>/cic_ids2017 --labels <corrected CSV dir>
--out <new features root>/cic_ids2017` writes a relabelled COPY (label columns + `_done` label counts only; features,
flow_uid and row order unchanged; clock offset re-measured per capture; attempted -> unknown via the taxonomy).
Then `prepare` from the new root with the same `--population early_w1,early_w5,early_w10,flows`, and re-run on Kaggle.

### 19.1 Relabel run on the extraction PC (relabel_report.json, 2026-12-12)
Clock offset -2 h for all five days; 2,992-2,997 of 3,000 sampled flows matched per day. early_w5 (all flows,
before population/caps), original -> corrected: benign 1,595,257 -> 1,593,898; dos 30,437 -> 26,021;
ddos 62,077 -> 62,991; portscan 159,105 -> 159,149; bruteforce 6,922 -> 6,953; botnet_c2 2,208 -> 738;
web_attack 2,005 -> 190; infiltration 22 -> 6; unknown (unmatched + attempted) 3,813 -> 11,900. Totals identical
(1,861,847). Most original web-attack and bot flows are attempted (no attack behaviour), as Engelen et al. report.
Caveat: the label folder held each day's CSV twice (`corrected_labels/` and `corrected_labels/dataset/`); harmless
only if the two copies are identical. Confirmed 2026-12-13: MD5 identical for all five pairs, so the relabel is valid.

## 20. Final run: corrected CIC labels, 10 seeds (`results/fixed3_corrected/`, Kaggle "xfixed4", 2026-12-14)
Same fixed2 population with corrected CIC labels (CIC test 202,766 flows, 30.4% attacks); lgbm + kernel, 10 seeds;
RF at W=5/10 (5 seeds); CIC->IoT interact (3 seeds). All paper numbers: `results/fixed3_corrected/paper_numbers.py`
(-> `paper_numbers.txt`). The original-label 10-seed run (`results/fixed2_10seeds_origlabels/`) is the sensitivity
analysis (paper section "Effect of label correction"). Headlines (large model):
* Cross mean: W1 0.691, W5 0.732, W10 0.703, flows 0.635 (kernel 0.709 / 0.705 / 0.680 / 0.606); RF W5 0.759, W10 0.728.
* Ablation (Holm over 28): os_fingerprint W10 +0.061 (10/10, p_Holm 2e-5), W5 +0.027 (10/10, 2.5e-4); port W5 +0.033
  (4.6e-4); flags W10 +0.037 (0.004); flows size +0.087 (2e-5). At W1 port/os/size removal HURTS (-0.082/-0.051/-0.049).
  Flows direction no longer significant (+0.014). RF: os W10 +0.038 (5/5), W5 +0.001; port no effect.
* Label correction: transfer FROM CIC improves (C->I W10 0.43 -> 0.72, flows 0.27 -> 0.44, W1 0.35 -> 0.53; C->S W5
  0.82 -> 0.88); transfer TO CIC unchanged. CIC->IoT W10 short-flow ROC-AUC 0.38 -> 0.90: the fwd_pkts flow-length cue
  persists (+2.8 on IoT benign short flows) but short IoT attacks are no longer pushed below benign (summed SHAP
  -0.37 -> +3.4; win_init_fwd -1.51 -> -0.58). The earlier "flow-length shortcut" explanation of the collapse is
  superseded: the collapse needed the label noise.

## 21. CSE-CIC-IDS2018 relabel with the CNS2022 rules (Liu, Engelen et al. 2022)

Tool: `python -m nids.datasets.cse2018_cns2022` (70 rules transcribed from the authors' notebook, verified one by one).
Report: `docs/research/results/cse_cns2022/relabel_report.json`. Main changes on the flows table (old -> new):

* FTP brute force Wed 14-02 (193,360 flows) -> unknown (Attempted: the server never answered).
* "DoS-SlowHTTPTest" Fri 16-02 (105,520 flows) -> unknown: the window holds only failed FTP-Patator traffic.
* DDoS-LOIC-HTTP (289,627 flows) -> unknown, ALL Attempted. Checked with `nids.research.rule_check`: every flow
  has 5 forward packets of 232 B in total with no packet above 60 B (SYN/ACK/FIN/RST only: no HTTP request was
  ever sent) and 4 backward packets with one ~1,004 B packet after a median of 22 s, consistent with the server
  timing out the idle connection. The approximation "no payload = largest packet header-only" is exact here.
* Infiltration +562,384 (internal NMAP scans from the infected host, previously unknown); botnet +44,315 (both
  directions of the C2 channel); GoldenEye 5,970 and Slowloris 3,492 flows -> Attempted.

Eligibility (`docs/research/results/eligibility/`): the fixed population keeps 40.5% (CIC), 49.5% (CSE) and 0.2%
(IoT-23) of all full flows. IoT-23 flows are almost all < 5 packets without FIN/RST. CSE DoS: 1.83M connections
give 41,690 flow records at W<=5 (98% merged on reused 5-tuples).

## 22. Model-family comparison (CIC corrected, CSE CNS2022, 3 seeds; `xdataset compare`)

Results: `docs/research/results/models_cns2022/` (`model_numbers.txt`). Each model's ablation is run with that model.
Mean cross-dataset ROC-AUC W5 / W10: RF (200 trees) 0.751 / 0.751; RF within the kernel budget (16 trees, depth 8)
0.752 / 0.733; FT-Transformer 0.732 / 0.726 (seed range 0.690-0.776 / 0.625-0.779); MLP 0.644 / 0.606; logistic
regression 0.508 / 0.551; extra-trees within the kernel budget 0.514 / 0.515. In-domain 0.98-0.999 for all at W>=5.

Removing the TCP initial-window/first-flag group (os_fingerprint) HURTS the random forest (W5 -0.079, W10 -0.092,
0/3 seeds positive) but helps the MLP (+0.046, +0.109; 3/3) and logistic regression (+0.022, +0.052; 3/3): whether
these features act as a shortcut depends on the model. Removing sizes from full flows helps RF (+0.083), MLP
(+0.117), FT-Transformer (+0.086) and the kernel RF (+0.041), like LightGBM: that shortcut is model-independent.
Removing the port at W=1 costs ~0.10 in-domain for every model. Not yet comparable with LightGBM: the LightGBM run on
the same (CNS2022) CSE labels is the main xfixed5 run.

## 23. Main run with CNS2022 CSE labels (xfixed5, LightGBM, 10 seeds)

Results: `docs/research/results/fixed5_cns2022/` (`paper_numbers.txt`, `appendix_tables.txt`). Same CIC/IoT flows as
xfixed3/4; CSE test set 288,601 -> 272,659 flows (44.6% attacks).

* Cross mean (large) W1/W5/W10/flows 0.639/0.765/0.746/0.637 (schedule labels: 0.691/0.732/0.703/0.635).
  W5 > W10 by 0.019 (p 0.014); flows worst.
* CSE->IoT 0.554 -> 0.875 (W5), 0.735 -> 0.911 (W10); CSE->CIC W10 0.678 -> 0.814. W1 CSE->IoT falls 0.833 -> 0.535.
* E6: the os_fingerprint "shortcut" reverses: W5 -0.027 (Holm 0.002, was +0.027), W10 -0.003 (was +0.061);
  port at W5 -0.018 (was +0.033). The change sits in CSE->IoT (+0.117 -> -0.248 at W5). Only full-flow size
  stays a shortcut (+0.079 / +0.087 / +0.083 across the three label versions), and it holds for RF, MLP, FTT too.
* E2: LODO below best single source 15/24 (8 significant), significantly above 5/24 (pooling helps for CIC target).
* E7: only full flows gain (drop domain-predictive +0.079, benign-quantile +0.075); early windows lose.
* Threshold transfer W5: CSE->IoT FPR 77%, CSE->CIC 39%.

Paper (`docs/research/paper/main.tex`) now reports these as the main results, with a new section on other model
families and a label-correction section comparing schedule and CNS2022 CSE labels.

## 24. E8 target-side calibration (10 seeds, lgbm + kernel, all tables)

Results: `docs/research/results/e8_calibrate/` (`e8_numbers.txt`). Note: in this run's CSVs the column `n` holds the
test-set size (the requested calibration size was overwritten); `e8_numbers.py` recovers it from the fixed row order
(checked: n_used <= recovered size everywhere; source rows reproduce E1 exactly). Fixed in the code (`n_adapt`).

* Recalibration on target benign: W5 large FPR 22.7% (max 95%) -> 1.1% (max 2.6%) with 1,000 flows; 100 flows not
  enough (max 9%). Recall at 1% FPR only ~0.20 (source threshold 0.45 came with 23% FPR).
* Contamination: 1% attacks in the calibration capture harmless (recall 0.20 -> 0.18), 5% drops recall to 0.07.
* Benign augmentation (retrain with target benign, threshold on target benign): W5 ROC-AUC 0.765 -> 0.886 (1k) ->
  0.934 (10k), recall 0.46 at 1.3% FPR; flows +0.227; all 10/10 seeds, Holm-significant. Kernel model gains with 1k
  but loses with 10k at W1/W5.

## 25. Naturally eligible population (E9, reviewer critique 1)

Run: `natural_results.zip` (Kaggle CPU; `calibrate --in-domain --n-cal 1000 --n-aug 10000`, lgbm + kernel, seeds
1337, 7, 42, 123, 2026; the contamination setting was not run). Inputs: `prepare` without `--population`, so
every table holds all flows eligible at that window (IoT-23: all flows at W1 and in full flows). Archived in
`results/natural/`; `natural_numbers.py` compares with the fixed-population E1/E8 rows of the same seeds.

- Holds: in-domain 0.98-1.00; cross-dataset 0.63-0.70; source-threshold FPR 22-33%; recalibration on 1k benign flows
  gives 1.2-1.4% FPR at 8-33% recall; augmenting with 10k benign flows gives 0.81-0.92 (+0.18 to +0.24).
- Changes: lgbm cross means W1/W5/W10/flows go from 0.639/0.772/0.750/0.638 to 0.629/0.682/0.692/0.702, so
  "W5 best, flows worst" is specific to the fixed population. Pairs move by up to 0.57 (S>I flows 0.80 -> 0.24,
  C>I W1 0.52 -> 0.16, C>I W5 0.89 -> 0.51, I>S flows 0.40 -> 0.79). Spearman of pair ranks fixed vs natural:
  0.60 / 0.43 / 0.94 / 0.14.
- Kernel model, full flows: augmentation does not help on the natural population (0.561 -> 0.560).
- Paper: new section "Naturally eligible population" (`tab:natural`), E9; abstract, contributions, discussion,
  threats and conclusion are qualified accordingly.
