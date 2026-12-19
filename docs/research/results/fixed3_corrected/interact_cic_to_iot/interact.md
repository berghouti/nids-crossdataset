# Transfer mechanism cic_ids2017 -> iot_23 (model-based, TreeSHAP)

Mean ± sd over seeds. SHAP values are in log-odds; positive pushes a flow towards 'attack'.

## Target ROC-AUC and mean score by flow length (packets inside the longest window)

|  | ('n', 'early_w10') | ('n', 'early_w5') | ('attack_share', 'early_w10') | ('attack_share', 'early_w5') | ('roc_auc', 'early_w10') | ('roc_auc', 'early_w5') | ('score_benign', 'early_w10') | ('score_benign', 'early_w5') | ('score_attack', 'early_w10') | ('score_attack', 'early_w5') |
|---|---|---|---|---|---|---|---|---|---|---|
| 5-9 | 2675 | 2675 | 0.833 | 0.833 | 0.621 ± 0.010 | 0.703 ± 0.012 | 0.038 ± 0.004 | 0.074 ± 0.003 | 0.085 ± 0.017 | 0.193 ± 0.029 |
| <5 | 46204 | 46204 | 0.878 | 0.878 | 0.902 ± 0.032 | 0.928 ± 0.014 | 0.049 ± 0.009 | 0.022 ± 0.010 | 0.230 ± 0.044 | 0.285 ± 0.043 |
| >=10 | 9360 | 9360 | 0.924 | 0.924 | 0.593 ± 0.103 | 0.762 ± 0.004 | 0.014 ± 0.002 | 0.063 ± 0.003 | 0.099 ± 0.002 | 0.281 ± 0.016 |
| all | 58239 | 58239 | 0.883 | 0.883 | 0.804 ± 0.021 | 0.887 ± 0.019 | 0.045 ± 0.008 | 0.029 ± 0.009 | 0.202 ± 0.034 | 0.280 ± 0.031 |

## Features pushing TARGET BENIGN flows towards 'attack' (false-alarm drivers)

|  | early_w10 | early_w5 |
|---|---|---|
| iat_min_us | -2.573 | -0.823 |
| resp_port | 1.445 | 2.429 |
| fwd_pkts | 2.195 | 0.069 |
| duration_us | -0.501 | -1.862 |
| fwd_bytes | 0.791 | 0.762 |
| psh_cnt | -0.220 | -0.540 |
| len_max | 0.253 | 0.379 |
| iat_max_us | -0.350 | -0.359 |
| bwd_bytes | -0.352 | 0.010 |
| win_init_fwd | -0.331 | -0.234 |

## Same, by flow length (target benign, mean over seeds)

|  | early_w10 | early_w5 |
|---|---|---|
| ('duration_us', '5-9') | -0.438 | -1.215 |
| ('duration_us', '<5') | -0.569 | -2.007 |
| ('duration_us', '>=10') | -0.009 | -1.136 |
| ('duration_us', 'all') | -0.501 | -1.862 |
| ('fwd_bytes', '5-9') | -0.891 | -0.222 |
| ('fwd_bytes', '<5') | 1.107 | 0.942 |
| ('fwd_bytes', '>=10') | -0.640 | -0.037 |
| ('fwd_bytes', 'all') | 0.791 | 0.762 |
| ('fwd_pkts', '5-9') | 0.275 | 0.313 |
| ('fwd_pkts', '<5') | 2.808 | 0.025 |
| ('fwd_pkts', '>=10') | -1.399 | 0.264 |
| ('fwd_pkts', 'all') | 2.195 | 0.069 |
| ('iat_min_us', '5-9') | -0.344 | -0.273 |
| ('iat_min_us', '<5') | -3.063 | -0.936 |
| ('iat_min_us', '>=10') | -0.127 | -0.283 |
| ('iat_min_us', 'all') | -2.573 | -0.823 |
| ('psh_cnt', '5-9') | -0.221 | -0.076 |
| ('psh_cnt', '<5') | -0.245 | -0.686 |
| ('psh_cnt', '>=10') | -0.025 | 0.315 |
| ('psh_cnt', 'all') | -0.220 | -0.540 |
| ('resp_port', '5-9') | 1.623 | 1.874 |
| ('resp_port', '<5') | 1.386 | 2.705 |
| ('resp_port', '>=10') | 1.800 | 0.624 |
| ('resp_port', 'all') | 1.445 | 2.429 |

## Feature contributions per set (all lengths, mean over seeds)

|  | ('source_attack', 'early_w10') | ('source_attack', 'early_w5') | ('source_benign', 'early_w10') | ('source_benign', 'early_w5') | ('target_attack', 'early_w10') | ('target_attack', 'early_w5') | ('target_benign', 'early_w10') | ('target_benign', 'early_w5') |
|---|---|---|---|---|---|---|---|---|
| duration_us | 0.487 | 5.988 | -0.313 | -2.161 | 0.064 | 1.376 | -0.501 | -1.862 |
| fwd_pkts | 4.059 | 0.126 | -1.023 | -0.123 | 2.994 | 0.262 | 2.195 | 0.069 |
| iat_min_us | 0.253 | 0.206 | -0.139 | -0.121 | -1.058 | -0.710 | -2.573 | -0.823 |
| resp_port | 1.139 | 0.784 | -0.296 | -0.221 | 1.329 | 1.487 | 1.445 | 2.429 |
| bwd_bytes | 1.835 | 0.166 | -0.607 | -0.015 | -0.085 | 0.270 | -0.352 | 0.010 |
| fwd_bytes | 1.449 | 1.508 | -1.376 | -1.234 | 1.378 | 1.763 | 0.791 | 0.762 |
| len_max | 1.698 | 1.474 | -0.315 | -0.386 | -0.127 | 0.117 | 0.253 | 0.379 |
| iat_max_us | 0.698 | 1.540 | -0.366 | -0.661 | 0.100 | 0.374 | -0.350 | -0.359 |
| win_init_bwd | 0.347 | 0.393 | -0.244 | -0.237 | -1.311 | -1.272 | -0.120 | -0.175 |
| flags_first | 0.015 | 0.012 | -0.017 | -0.014 | -0.757 | -0.477 | 0.001 | -0.002 |

## Top feature-pair interactions, target_benign (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('fwd_pkts', 'iat_min_us') | -2.057 | 0.018 |
| ('duration_us', 'iat_min_us') | -0.015 | 1.161 |
| ('duration_us', 'resp_port') | 0.047 | 0.746 |
| ('fwd_pkts', 'resp_port') | -0.675 | -0.131 |
| ('fwd_bytes', 'resp_port') | -0.011 | -0.589 |
| ('fwd_bytes', 'psh_cnt') | -0.034 | -0.585 |
| ('fwd_bytes', 'iat_min_us') | -0.579 | -0.073 |
| ('iat_min_us', 'len_max') | 0.505 | 0.234 |
| ('bwd_bytes', 'fwd_pkts') | -0.322 | 0.001 |
| ('ack_cnt', 'resp_port') | -0.295 | 0.027 |

## Top feature-pair interactions, target_attack (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('duration_us', 'len_max') | -0.250 | -1.114 |
| ('fwd_bytes', 'psh_cnt') | 0.024 | 1.027 |
| ('duration_us', 'psh_cnt') | -0.014 | -0.938 |
| ('duration_us', 'resp_port') | -0.088 | -0.649 |
| ('fwd_bytes', 'resp_port') | 0.071 | -0.635 |
| ('flags_first', 'len_max') | 0.310 | 0.574 |
| ('fin_cnt', 'len_max') | -0.015 | 0.532 |
| ('len_max', 'win_init_bwd') | 0.485 | -0.072 |
| ('fwd_bytes', 'iat_min_us') | 0.347 | 0.474 |
| ('iat_min_us', 'win_init_bwd') | 0.279 | 0.429 |
