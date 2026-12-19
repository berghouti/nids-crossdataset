# R4 label variants

Built on the PC (2026-12-19) with the fixed `nids.datasets.cse2018_cns2022 --variant` (schedule labels from
`D:\cse2018\cse2018\features\cse_cic_ids2018`, CNS2022 labels from `D:\cse2018\features_cns2022\cse_cic_ids2018`).

`variant_report_*.json` (current) agree with `../cse_cns2022/relabel_report.json`:
- `add_new` (flows table): unknown→infiltration 562,384, unknown→botnet_c2 44,315, benign→infiltration 8,238.
- `drop_attempted` (flows table): attack→unknown 598,629 (DDoS-LOIC-HTTP 289,657, FTP brute force 193,360,
  DoS 115,201, botnet 262, web 149) and attack→benign 1,440.
Neither variant contains the 8,064 unknown→benign changes of CNS2022, so B + C does not reproduce D exactly.

`superseded_first_build/`: reports of the first build, made with a bug (add_new missed unknown→attack). Not used.
Kaggle results (`r4_labelvar.zip`, 2026-12-19): `{drop_attempted,add_new}_{table}.csv`, LightGBM large, seeds 1337, 7,
42, 123, 2026, E1/E2 and E6 (os_fingerprint, size). `r4_numbers.py` compares them with A = `../fixed3_corrected` and
D = `../fixed5_cns2022` on the same five seeds -> `r4_numbers.txt`. CIC/IoT pairs are identical under all four policies
(check of identical inputs). The CSE test sets differ by policy (unknown flows are excluded; add_new hits the
300,000-row test cap and is a deterministic sample).
