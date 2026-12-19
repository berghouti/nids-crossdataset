# Transfer mechanism cse_cic_ids2018 -> iot_23 (model-based, TreeSHAP)

Mean ± sd over seeds. SHAP values are in log-odds; positive pushes a flow towards 'attack'.

## Target ROC-AUC and mean score by flow length (packets inside the longest window)

|  | ('n', 'early_w10') | ('n', 'early_w5') | ('attack_share', 'early_w10') | ('attack_share', 'early_w5') | ('roc_auc', 'early_w10') | ('roc_auc', 'early_w5') | ('score_benign', 'early_w10') | ('score_benign', 'early_w5') | ('score_attack', 'early_w10') | ('score_attack', 'early_w5') |
|---|---|---|---|---|---|---|---|---|---|---|
| 5-9 | 2675 | 2675 | 0.833 | 0.833 | 0.451 ± 0.065 | 0.358 ± 0.010 | 0.098 ± 0.018 | 0.164 ± 0.029 | 0.221 ± 0.005 | 0.174 ± 0.015 |
| <5 | 46204 | 46204 | 0.878 | 0.878 | 0.750 ± 0.038 | 0.586 ± 0.026 | 0.005 ± 0.002 | 0.016 ± 0.009 | 0.006 ± 0.000 | 0.001 ± 0.000 |
| >=10 | 9360 | 9360 | 0.924 | 0.924 | 0.758 ± 0.044 | 0.708 ± 0.007 | 0.010 ± 0.001 | 0.051 ± 0.003 | 0.537 ± 0.009 | 0.414 ± 0.039 |
| all | 58239 | 58239 | 0.883 | 0.883 | 0.707 ± 0.021 | 0.582 ± 0.032 | 0.012 ± 0.002 | 0.030 ± 0.006 | 0.105 ± 0.002 | 0.078 ± 0.007 |

## Features pushing TARGET BENIGN flows towards 'attack' (false-alarm drivers)

|  | early_w10 | early_w5 |
|---|---|---|
| duration_us | -1.352 | -4.779 |
| iat_min_us | -2.460 | -2.054 |
| len_max | -2.192 | -0.123 |
| win_init_bwd | -1.686 | -0.720 |
| resp_port | -0.914 | 1.416 |
| fwd_bytes | -0.088 | -1.380 |
| flags_first | -0.872 | -1.194 |
| iat_max_us | -0.472 | -1.023 |
| ack_cnt | 0.998 | -0.047 |
| win_init_fwd | -0.949 | 0.280 |

## Same, by flow length (target benign, mean over seeds)

|  | early_w10 | early_w5 |
|---|---|---|
| ('duration_us', '5-9') | -2.107 | -5.846 |
| ('duration_us', '<5') | -1.239 | -4.701 |
| ('duration_us', '>=10') | -1.768 | -4.729 |
| ('duration_us', 'all') | -1.352 | -4.779 |
| ('fwd_bytes', '5-9') | -0.653 | -0.742 |
| ('fwd_bytes', '<5') | 0.034 | -1.590 |
| ('fwd_bytes', '>=10') | -0.686 | -0.140 |
| ('fwd_bytes', 'all') | -0.088 | -1.380 |
| ('iat_min_us', '5-9') | -3.186 | -2.055 |
| ('iat_min_us', '<5') | -2.593 | -2.076 |
| ('iat_min_us', '>=10') | -0.965 | -1.885 |
| ('iat_min_us', 'all') | -2.460 | -2.054 |
| ('len_max', '5-9') | -0.856 | -0.049 |
| ('len_max', '<5') | -2.541 | -0.124 |
| ('len_max', '>=10') | -0.297 | -0.163 |
| ('len_max', 'all') | -2.192 | -0.123 |
| ('resp_port', '5-9') | -1.653 | 0.960 |
| ('resp_port', '<5') | -0.527 | 1.964 |
| ('resp_port', '>=10') | -3.474 | -2.567 |
| ('resp_port', 'all') | -0.914 | 1.416 |
| ('win_init_bwd', '5-9') | -1.639 | -0.537 |
| ('win_init_bwd', '<5') | -1.718 | -0.766 |
| ('win_init_bwd', '>=10') | -1.470 | -0.481 |
| ('win_init_bwd', 'all') | -1.686 | -0.720 |

## Feature contributions per set (all lengths, mean over seeds)

|  | ('source_attack', 'early_w10') | ('source_attack', 'early_w5') | ('source_benign', 'early_w10') | ('source_benign', 'early_w5') | ('target_attack', 'early_w10') | ('target_attack', 'early_w5') | ('target_benign', 'early_w10') | ('target_benign', 'early_w5') |
|---|---|---|---|---|---|---|---|---|
| win_init_fwd | 4.427 | 5.933 | -2.801 | -2.784 | 0.072 | -0.717 | -0.949 | 0.280 |
| duration_us | -0.018 | 2.968 | -0.993 | -3.461 | 0.014 | -0.039 | -1.352 | -4.779 |
| win_init_bwd | 1.848 | 1.564 | -3.051 | -2.032 | -3.975 | -3.193 | -1.686 | -0.720 |
| len_first | 3.651 | 1.593 | -0.224 | -0.230 | -0.723 | -0.872 | -0.892 | -0.334 |
| resp_port | 1.399 | 1.837 | -2.715 | -2.999 | -1.247 | -1.491 | -0.914 | 1.416 |
| ack_cnt | 2.464 | -0.015 | -2.695 | -0.009 | -0.016 | -0.151 | 0.998 | -0.047 |
| iat_min_us | 0.319 | 0.758 | -0.443 | -1.161 | -0.630 | -0.173 | -2.460 | -2.054 |
| len_max | 0.554 | 0.191 | -0.335 | -0.291 | -1.404 | 0.066 | -2.192 | -0.123 |
| fwd_bytes | 0.057 | 0.394 | -0.293 | -0.713 | -0.408 | -1.579 | -0.088 | -1.380 |
| bwd_bytes | 0.032 | -0.069 | -0.390 | -0.090 | -0.407 | -1.563 | -0.225 | -0.423 |

## Top feature-pair interactions, target_benign (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('iat_min_us', 'win_init_fwd') | -1.845 | 0.050 |
| ('duration_us', 'iat_min_us') | -0.079 | 1.606 |
| ('ack_cnt', 'len_max') | -1.580 | -0.014 |
| ('ack_cnt', 'resp_port') | -1.538 | -0.020 |
| ('iat_min_us', 'resp_port') | -0.018 | 1.309 |
| ('duration_us', 'resp_port') | 0.383 | 1.123 |
| ('duration_us', 'len_first') | 0.195 | 1.003 |
| ('resp_port', 'win_init_fwd') | 0.975 | 0.378 |
| ('len_max', 'win_init_bwd') | 0.896 | 0.034 |
| ('iat_min_us', 'len_max') | 0.847 | 0.208 |

## Top feature-pair interactions, target_attack (mean over seeds; 2 x off-diagonal SHAP)

|  | early_w10 | early_w5 |
|---|---|---|
| ('ack_cnt', 'resp_port') | -3.485 | -0.067 |
| ('duration_us', 'resp_port') | -0.919 | -2.705 |
| ('resp_port', 'win_init_fwd') | 2.088 | 2.538 |
| ('bwd_bytes', 'win_init_bwd') | 0.385 | 2.083 |
| ('len_max', 'win_init_bwd') | 2.078 | 0.098 |
| ('fwd_bytes', 'win_init_fwd') | 0.349 | 1.695 |
| ('win_init_bwd', 'win_init_fwd') | -0.173 | -1.660 |
| ('len_first', 'resp_port') | 0.579 | 1.468 |
| ('bwd_bytes', 'win_init_fwd') | -0.245 | -1.373 |
| ('ack_cnt', 'len_max') | -1.225 | -0.041 |
