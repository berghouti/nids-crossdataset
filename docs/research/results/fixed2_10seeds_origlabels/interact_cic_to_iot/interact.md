# Transfer mechanism cic_ids2017 -> iot_23 (model-based, TreeSHAP)

Mean ± sd over seeds. SHAP values are in log-odds; positive pushes a flow towards 'attack'.

## Target ROC-AUC and mean score by flow length (packets inside the longest window)

|  | ('n', 'early_w10') | ('n', 'early_w5') | ('attack_share', 'early_w10') | ('attack_share', 'early_w5') | ('roc_auc', 'early_w10') | ('roc_auc', 'early_w5') | ('score_benign', 'early_w10') | ('score_benign', 'early_w5') | ('score_attack', 'early_w10') | ('score_attack', 'early_w5') |
|---|---|---|---|---|---|---|---|---|---|---|
| 5-9 | 2675 | 2675 | 0.833 | 0.833 | 0.656 ± 0.003 | 0.771 ± 0.011 | 0.019 ± 0.004 | 0.057 ± 0.001 | 0.036 ± 0.000 | 0.281 ± 0.030 |
| <5 | 46204 | 46204 | 0.878 | 0.878 | 0.376 ± 0.031 | 0.944 ± 0.002 | 0.136 ± 0.026 | 0.005 ± 0.001 | 0.008 ± 0.002 | 0.018 ± 0.006 |
| >=10 | 9360 | 9360 | 0.924 | 0.924 | 0.700 ± 0.068 | 0.752 ± 0.012 | 0.007 ± 0.001 | 0.060 ± 0.006 | 0.077 ± 0.015 | 0.196 ± 0.016 |
| all | 58239 | 58239 | 0.883 | 0.883 | 0.450 ± 0.025 | 0.907 ± 0.003 | 0.115 ± 0.021 | 0.014 ± 0.001 | 0.021 ± 0.001 | 0.059 ± 0.008 |

## Features pushing TARGET BENIGN flows towards 'attack' (false-alarm drivers)

|  | early_w10 | early_w5 |
|---|---|---|
| iat_min_us | -2.380 | -0.784 |
| duration_us | -0.509 | -2.080 |
| fwd_pkts | 2.044 | 0.122 |
| resp_port | 1.416 | 0.998 |
| fwd_bytes | 0.731 | 0.768 |
| win_init_fwd | -0.577 | -0.429 |
| iat_max_us | -0.299 | -0.489 |
| psh_cnt | -0.050 | -0.481 |
| len_max | -0.036 | 0.368 |
| bwd_bytes | -0.264 | -0.051 |

## Same, by flow length (target benign, mean over seeds)

|  | early_w10 | early_w5 |
|---|---|---|
| ('duration_us', '5-9') | -0.779 | -1.476 |
| ('duration_us', '<5') | -0.503 | -2.240 |
| ('duration_us', '>=10') | -0.383 | -1.200 |
| ('duration_us', 'all') | -0.509 | -2.080 |
| ('fwd_bytes', '5-9') | -0.615 | -0.085 |
| ('fwd_bytes', '<5') | 1.000 | 0.883 |
| ('fwd_bytes', '>=10') | -0.537 | 0.401 |
| ('fwd_bytes', 'all') | 0.731 | 0.768 |
| ('fwd_pkts', '5-9') | 0.110 | 0.321 |
| ('fwd_pkts', '<5') | 2.622 | 0.088 |
| ('fwd_pkts', '>=10') | -1.266 | 0.267 |
| ('fwd_pkts', 'all') | 2.044 | 0.122 |
| ('iat_min_us', '5-9') | -0.536 | -0.191 |
| ('iat_min_us', '<5') | -2.799 | -0.905 |
| ('iat_min_us', '>=10') | -0.255 | -0.210 |
| ('iat_min_us', 'all') | -2.380 | -0.784 |
| ('resp_port', '5-9') | 1.411 | 0.759 |
| ('resp_port', '<5') | 1.418 | 1.107 |
| ('resp_port', '>=10') | 1.399 | 0.295 |
| ('resp_port', 'all') | 1.416 | 0.998 |
| ('win_init_fwd', '5-9') | -0.332 | -0.091 |
| ('win_init_fwd', '<5') | -0.605 | -0.434 |
| ('win_init_fwd', '>=10') | -0.508 | -0.599 |
| ('win_init_fwd', 'all') | -0.577 | -0.429 |

## Feature contributions per set (all lengths, mean over seeds)

|  | ('source_attack', 'early_w10') | ('source_attack', 'early_w5') | ('source_benign', 'early_w10') | ('source_benign', 'early_w5') | ('target_attack', 'early_w10') | ('target_attack', 'early_w5') | ('target_benign', 'early_w10') | ('target_benign', 'early_w5') |
|---|---|---|---|---|---|---|---|---|
| duration_us | 0.620 | 5.056 | -0.357 | -1.857 | 0.075 | 1.413 | -0.509 | -2.080 |
| fwd_pkts | 3.615 | 0.118 | -0.893 | -0.113 | 2.366 | 0.222 | 2.044 | 0.122 |
| iat_min_us | 0.196 | 0.134 | -0.110 | -0.115 | -1.332 | -0.791 | -2.380 | -0.784 |
| win_init_bwd | 0.406 | 0.530 | -0.277 | -0.258 | -1.621 | -1.653 | -0.198 | -0.125 |
| bwd_bytes | 1.529 | 0.160 | -0.591 | -0.042 | -0.250 | 0.199 | -0.264 | -0.051 |
| fwd_bytes | 1.429 | 1.330 | -1.137 | -1.076 | 0.816 | 1.195 | 0.731 | 0.768 |
| resp_port | 0.964 | 0.597 | -0.206 | -0.209 | 1.141 | 0.826 | 1.416 | 0.998 |
| len_max | 1.011 | 1.188 | -0.254 | -0.539 | -0.327 | -0.092 | -0.036 | 0.368 |
| iat_max_us | 0.227 | 1.134 | -0.182 | -0.418 | -0.074 | 0.101 | -0.299 | -0.489 |
| win_init_fwd | 0.362 | 0.430 | -0.064 | -0.062 | -1.118 | -0.826 | -0.577 | -0.429 |

## Top feature-pair interactions, target_benign (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('fwd_pkts', 'iat_min_us') | -1.549 | -0.003 |
| ('duration_us', 'iat_min_us') | -0.164 | 0.903 |
| ('fwd_bytes', 'psh_cnt') | -0.002 | -0.577 |
| ('fwd_pkts', 'resp_port') | -0.541 | -0.046 |
| ('fwd_bytes', 'resp_port') | 0.034 | -0.412 |
| ('ack_cnt', 'resp_port') | -0.404 | 0.008 |
| ('fwd_bytes', 'iat_min_us') | -0.396 | -0.232 |
| ('iat_min_us', 'resp_port') | 0.376 | -0.016 |
| ('ack_cnt', 'fwd_bytes') | -0.327 | -0.100 |
| ('iat_min_us', 'len_max') | 0.282 | 0.108 |

## Top feature-pair interactions, target_attack (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('duration_us', 'len_max') | -0.138 | -0.897 |
| ('duration_us', 'psh_cnt') | -0.022 | -0.810 |
| ('fwd_bytes', 'psh_cnt') | 0.016 | 0.664 |
| ('win_init_bwd', 'win_init_fwd') | 0.534 | 0.639 |
| ('fwd_bytes', 'resp_port') | -0.053 | -0.632 |
| ('fwd_pkts', 'iat_min_us') | -0.621 | 0.068 |
| ('iat_min_us', 'win_init_bwd') | 0.305 | 0.555 |
| ('duration_us', 'win_init_fwd') | -0.186 | -0.471 |
| ('duration_us', 'fwd_bytes') | -0.040 | -0.444 |
| ('len_max', 'win_init_bwd') | 0.436 | 0.108 |
