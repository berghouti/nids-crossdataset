# Cross-dataset results (flows)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 272659.0 | 0.446 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.997 ± 0.001 | 0.784 ± 0.038 | 0.401 ± 0.191 |
| cse_cic_ids2018 | 0.723 ± 0.008 | 1.000 ± 0.000 | 0.639 ± 0.134 |
| iot_23 | 0.524 ± 0.024 | 0.520 ± 0.062 | 0.999 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.004 | 0.806 ± 0.030 | 0.890 ± 0.040 |
| cse_cic_ids2018 | 0.546 ± 0.042 | 1.000 ± 0.000 | 0.925 ± 0.033 |
| iot_23 | 0.406 ± 0.029 | 0.607 ± 0.037 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.986 ± 0.001 | 0.395 ± 0.177 | 0.023 ± 0.009 |
| cse_cic_ids2018 | 0.904 ± 0.103 | 1.000 ± 0.000 | 0.870 ± 0.052 |
| iot_23 | 0.193 ± 0.033 | 0.202 ± 0.002 | 0.993 ± 0.001 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.020 ± 0.000 | 0.057 ± 0.017 | 0.008 ± 0.007 |
| cse_cic_ids2018 | 0.466 ± 0.062 | 0.011 ± 0.001 | 0.779 ± 0.039 |
| iot_23 | 0.109 ± 0.020 | 0.039 ± 0.012 | 0.007 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.439 | 0.009 | 0.600 | nan | 0.506 | 0.254 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.103 | 0.001 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.616 | 0.999 | 0.889 | 0.914 | 0.707 | 0.562 |
| cse_cic_ids2018 → iot_23 | nan | 0.996 | nan | 0.491 | 0.491 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.159 | 0.991 | 0.203 | 0.001 | 0.352 |
| iot_23 → cse_cic_ids2018 | 0.004 | 0.001 | 0.999 | nan | 0.000 | 0.075 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.998 ± 0.000 | 0.855 ± 0.025 | 0.437 ± 0.102 |
| cse_cic_ids2018 | 0.770 ± 0.015 | 1.000 ± 0.000 | 0.798 ± 0.016 |
| iot_23 | 0.551 ± 0.019 | 0.410 ± 0.043 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.994 ± 0.000 | 0.873 ± 0.016 | 0.864 ± 0.027 |
| cse_cic_ids2018 | 0.591 ± 0.038 | 1.000 ± 0.000 | 0.924 ± 0.009 |
| iot_23 | 0.443 ± 0.037 | 0.532 ± 0.022 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.989 ± 0.001 | 0.315 ± 0.112 | 0.021 ± 0.005 |
| cse_cic_ids2018 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.979 ± 0.013 |
| iot_23 | 0.043 ± 0.018 | 0.198 ± 0.000 | 0.996 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.020 ± 0.001 | 0.001 ± 0.000 | 0.004 ± 0.001 |
| cse_cic_ids2018 | 0.632 ± 0.023 | 0.011 ± 0.000 | 0.778 ± 0.061 |
| iot_23 | 0.012 ± 0.005 | 0.002 ± 0.001 | 0.009 ± 0.002 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.466 | 0.000 | 0.053 | nan | 0.585 | 0.011 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.090 | 0.018 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.993 | nan | 0.936 | 0.972 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.013 | 0.990 | 0.019 | 0.000 | 0.248 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 1.000 | nan | 0.000 | 0.018 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | infiltration | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.071 | 0.589 | 0.748 | 0.030 | 0.437 | nan | 0.297 | 0.758 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.038 | 0.026 | nan | 0.013 | nan | 0.151 | nan | nan | 0.188 | 0.029 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.302 | 0.208 | 0.239 | 0.796 | 0.224 | 0.508 | 0.109 | nan | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.077 | 0.086 | nan | 0.122 | nan | 0.068 | nan | nan | 0.139 | 0.054 |
| kernel: iot_23 → cic_ids2017 | 0.112 | 0.030 | 0.939 | 0.184 | 0.028 | 0.164 | 0.278 | nan | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.051 | 0.025 | 0.981 | 0.007 | 0.034 | nan | 0.112 | 0.049 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.002 | 0.651 | 0.285 | 0.000 | 0.448 | nan | 0.066 | 0.774 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.008 | 0.044 | nan | 0.001 | nan | 0.103 | nan | nan | 0.194 | 0.001 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.205 | 0.006 | 0.014 | 0.766 | 0.044 | 0.501 | 0.041 | nan | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.013 | 0.006 | nan | 0.007 | nan | 0.006 | nan | nan | 0.007 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.028 | 0.002 | 0.982 | 0.049 | 0.002 | 0.069 | 0.215 | nan | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.007 | 0.002 | 0.995 | 0.000 | 0.002 | nan | 0.090 | 0.032 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.839 ± 0.025 | 0.802 ± 0.017 |
| cse_cic_ids2018 | 0.855 ± 0.073 | 0.799 ± 0.023 |
| iot_23 | 0.664 ± 0.194 | 0.834 ± 0.060 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| dir_changes | 1 | 12 | 2 |
| rst_cnt | 2 | 10 | 12 |
| fwd_len_max | 3 | 11 | 19 |
| resp_port | 4 | 9 | 3 |
| dir_runs | 5 | 30 | 5 |
| win_init_fwd | 6 | 4 | 4 |
| bwd_len_std | 7 | 31 | 49 |
| len_std | 8 | 18 | 25 |
| fwd_iat_min_us | 9 | 20 | 20 |
| fwd_bytes | 10 | 22 | 7 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.485 | 0.564 |
| cse_cic_ids2018 | 0.485 | 1.000 | 0.338 |
| iot_23 | 0.564 | 0.338 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.995 | 0.333 |
| attack | 0.998 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| bwd_bytes | attack | 0.945 | 0.333 |
| len_std | attack | 0.941 | 0.333 |
| ack_cnt | attack | 0.920 | 0.333 |
| fwd_bytes | attack | 0.919 | 0.333 |
| duration_us | attack | 0.918 | 0.333 |
| iat_mean_us | attack | 0.917 | 0.333 |
| fwd_pkts | attack | 0.916 | 0.333 |
| len_max | attack | 0.911 | 0.333 |
| dir_changes | attack | 0.900 | 0.333 |
| dir_runs | attack | 0.900 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -size | -0.014 | 0.000 | 0.083 | 0.000 | 0.021 | 0.000 |
| -os_fingerprint | 0.018 | -0.001 | 0.014 | -0.000 | 0.017 | 0.000 |
| -volume | 0.018 | 0.000 | 0.012 | 0.000 | 0.015 | 0.000 |
| -proto | 0.006 | -0.000 | 0.007 | -0.000 | 0.014 | 0.000 |
| -port | 0.006 | -0.000 | 0.002 | -0.000 | 0.018 | 0.000 |
| -direction | 0.006 | -0.000 | -0.000 | -0.000 | 0.023 | 0.000 |
| -timing | 0.002 | -0.002 | -0.021 | -0.001 | 0.021 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.712 | 0.637 | 0.683 | 0.705 |
| drop_domain_predictive | 0.716 | 0.637 | 0.708 | 0.705 |
| importance_weighting | 0.624 | 0.637 | 0.703 | 0.705 |
