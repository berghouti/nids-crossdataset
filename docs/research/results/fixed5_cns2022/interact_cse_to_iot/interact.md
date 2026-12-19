# Transfer mechanism cse_cic_ids2018 -> iot_23 (model-based, TreeSHAP)

Mean ± sd over seeds. SHAP values are in log-odds; positive pushes a flow towards 'attack'.

## Target ROC-AUC and mean score by flow length (packets inside the longest window)

|  | ('n', 'early_w10') | ('n', 'early_w5') | ('attack_share', 'early_w10') | ('attack_share', 'early_w5') | ('roc_auc', 'early_w10') | ('roc_auc', 'early_w5') | ('score_benign', 'early_w10') | ('score_benign', 'early_w5') | ('score_attack', 'early_w10') | ('score_attack', 'early_w5') |
|---|---|---|---|---|---|---|---|---|---|---|
| 5-9 | 2675 | 2675 | 0.833 | 0.833 | 0.517 ± 0.057 | 0.320 ± 0.023 | 0.001 ± 0.001 | 0.041 ± 0.021 | 0.000 ± 0.000 | 0.141 ± 0.027 |
| <5 | 46204 | 46204 | 0.878 | 0.878 | 0.953 ± 0.004 | 0.952 ± 0.003 | 0.000 ± 0.000 | 0.002 ± 0.000 | 0.003 ± 0.001 | 0.023 ± 0.003 |
| >=10 | 9360 | 9360 | 0.924 | 0.924 | 0.732 ± 0.023 | 0.739 ± 0.036 | 0.003 ± 0.001 | 0.041 ± 0.008 | 0.001 ± 0.000 | 0.476 ± 0.068 |
| all | 58239 | 58239 | 0.883 | 0.883 | 0.911 ± 0.016 | 0.882 ± 0.008 | 0.001 ± 0.000 | 0.008 ± 0.002 | 0.003 ± 0.001 | 0.104 ± 0.014 |

## Features pushing TARGET BENIGN flows towards 'attack' (false-alarm drivers)

|  | early_w10 | early_w5 |
|---|---|---|
| duration_us | -0.972 | -3.917 |
| win_init_bwd | -3.136 | -1.391 |
| bwd_bytes | -0.880 | -1.748 |
| resp_port | 0.389 | 1.603 |
| win_init_fwd | -1.579 | 0.706 |
| fwd_bytes | -1.327 | -0.496 |
| iat_max_us | -0.434 | -1.102 |
| flags_first | -0.970 | -0.740 |
| iat_min_us | -0.699 | -0.957 |
| len_first | -0.481 | -0.390 |

## Same, by flow length (target benign, mean over seeds)

|  | early_w10 | early_w5 |
|---|---|---|
| ('bwd_bytes', '5-9') | -0.347 | -1.389 |
| ('bwd_bytes', '<5') | -0.995 | -1.872 |
| ('bwd_bytes', '>=10') | -0.316 | -1.007 |
| ('bwd_bytes', 'all') | -0.880 | -1.748 |
| ('duration_us', '5-9') | -1.117 | -4.186 |
| ('duration_us', '<5') | -0.898 | -3.847 |
| ('duration_us', '>=10') | -1.457 | -4.295 |
| ('duration_us', 'all') | -0.972 | -3.917 |
| ('fwd_bytes', '5-9') | -1.723 | -0.728 |
| ('fwd_bytes', '<5') | -1.310 | -0.510 |
| ('fwd_bytes', '>=10') | -1.213 | -0.246 |
| ('fwd_bytes', 'all') | -1.327 | -0.496 |
| ('resp_port', '5-9') | 0.075 | 0.775 |
| ('resp_port', '<5') | 0.493 | 1.895 |
| ('resp_port', '>=10') | -0.228 | -0.158 |
| ('resp_port', 'all') | 0.389 | 1.603 |
| ('win_init_bwd', '5-9') | -2.975 | -1.606 |
| ('win_init_bwd', '<5') | -3.247 | -1.376 |
| ('win_init_bwd', '>=10') | -2.375 | -1.383 |
| ('win_init_bwd', 'all') | -3.136 | -1.391 |
| ('win_init_fwd', '5-9') | -1.698 | 3.942 |
| ('win_init_fwd', '<5') | -1.671 | 0.368 |
| ('win_init_fwd', '>=10') | -0.791 | 1.342 |
| ('win_init_fwd', 'all') | -1.579 | 0.706 |

## Feature contributions per set (all lengths, mean over seeds)

|  | ('source_attack', 'early_w10') | ('source_attack', 'early_w5') | ('source_benign', 'early_w10') | ('source_benign', 'early_w5') | ('target_attack', 'early_w10') | ('target_attack', 'early_w5') | ('target_benign', 'early_w10') | ('target_benign', 'early_w5') |
|---|---|---|---|---|---|---|---|---|
| win_init_bwd | 9.269 | 2.937 | -4.731 | -3.450 | -3.266 | -2.852 | -3.136 | -1.391 |
| win_init_fwd | 2.060 | 4.634 | -1.709 | -1.225 | -0.435 | 0.866 | -1.579 | 0.706 |
| duration_us | 1.263 | 3.636 | -1.191 | -4.300 | 1.721 | 1.711 | -0.972 | -3.917 |
| bwd_bytes | 0.948 | -0.295 | -1.038 | -0.471 | -1.564 | -3.342 | -0.880 | -1.748 |
| resp_port | 0.498 | 2.030 | -0.569 | -0.797 | 0.694 | 1.087 | 0.389 | 1.603 |
| len_max | 0.557 | 0.895 | -1.590 | -0.881 | 0.040 | 0.998 | -0.200 | -0.468 |
| fwd_bytes | 0.628 | 0.858 | -0.805 | -0.810 | -1.521 | -0.403 | -1.327 | -0.496 |
| iat_max_us | 0.276 | 0.827 | -0.325 | -0.766 | 0.022 | -0.105 | -0.434 | -1.102 |
| flags_first | 0.194 | 0.282 | -0.135 | -0.312 | -0.349 | -0.001 | -0.970 | -0.740 |
| iat_min_us | -0.045 | 0.395 | -0.424 | -0.325 | -0.261 | 0.097 | -0.699 | -0.957 |

## Top feature-pair interactions, target_benign (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('bwd_bytes', 'duration_us') | 0.394 | 1.895 |
| ('bwd_bytes', 'win_init_bwd') | 1.416 | 1.861 |
| ('duration_us', 'win_init_bwd') | 0.324 | 1.769 |
| ('resp_port', 'win_init_fwd') | -0.025 | -1.400 |
| ('len_max', 'win_init_fwd') | 0.026 | -1.315 |
| ('win_init_bwd', 'win_init_fwd') | -0.979 | -1.185 |
| ('duration_us', 'win_init_fwd') | -0.275 | 1.113 |
| ('iat_min_us', 'win_init_fwd') | -0.242 | -1.079 |
| ('fwd_bytes', 'win_init_bwd') | -0.968 | -0.339 |
| ('len_max', 'win_init_bwd') | 0.907 | 0.298 |

## Top feature-pair interactions, target_attack (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('bwd_bytes', 'win_init_bwd') | 1.811 | 4.357 |
| ('len_max', 'win_init_bwd') | 0.902 | 2.949 |
| ('duration_us', 'fwd_bytes') | -2.002 | -0.631 |
| ('fwd_bytes', 'win_init_bwd') | 1.859 | 1.893 |
| ('resp_port', 'win_init_fwd') | -0.289 | -1.607 |
| ('bwd_bytes', 'duration_us') | -0.538 | -1.545 |
| ('duration_us', 'resp_port') | -0.075 | -1.103 |
| ('ack_cnt', 'win_init_bwd') | 1.095 | -0.111 |
| ('duration_us', 'win_init_bwd') | 0.994 | -0.926 |
| ('bwd_pkts', 'win_init_bwd') | 0.815 | 0.057 |
