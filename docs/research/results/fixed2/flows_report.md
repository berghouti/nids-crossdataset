# Cross-dataset results (flows)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 203479.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.971 ± 0.011 | 0.817 ± 0.089 | 0.272 ± 0.071 |
| cse_cic_ids2018 | 0.512 ± 0.139 | 0.998 ± 0.001 | 0.800 ± 0.078 |
| iot_23 | 0.524 ± 0.033 | 0.660 ± 0.024 | 0.999 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.948 ± 0.007 | 0.850 ± 0.043 | 0.846 ± 0.011 |
| cse_cic_ids2018 | 0.395 ± 0.106 | 0.999 ± 0.000 | 0.955 ± 0.017 |
| iot_23 | 0.401 ± 0.041 | 0.724 ± 0.013 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.893 ± 0.001 | 0.301 ± 0.139 | 0.022 ± 0.005 |
| cse_cic_ids2018 | 0.404 ± 0.054 | 0.998 ± 0.001 | 0.765 ± 0.086 |
| iot_23 | 0.207 ± 0.015 | 0.285 ± 0.006 | 0.993 ± 0.001 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.026 ± 0.001 | 0.006 ± 0.004 | 0.007 ± 0.000 |
| cse_cic_ids2018 | 0.381 ± 0.072 | 0.011 ± 0.001 | 0.148 ± 0.026 |
| iot_23 | 0.120 ± 0.020 | 0.040 ± 0.009 | 0.007 ± 0.001 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.537 | 0.199 | 0.235 | nan | 0.198 | 0.411 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.092 | 0.001 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.441 | 0.003 | 0.996 | 0.540 | 0.000 | 0.430 |
| cse_cic_ids2018 → iot_23 | nan | 0.822 | nan | 0.718 | 0.559 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.188 | 0.991 | 0.217 | 0.000 | 0.035 |
| iot_23 → cse_cic_ids2018 | 0.002 | 0.043 | 1.000 | nan | 0.000 | 0.112 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.000 | 0.879 ± 0.046 | 0.256 ± 0.025 |
| cse_cic_ids2018 | 0.638 ± 0.059 | 1.000 ± 0.000 | 0.784 ± 0.032 |
| iot_23 | 0.553 ± 0.020 | 0.519 ± 0.051 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.969 ± 0.003 | 0.899 ± 0.026 | 0.825 ± 0.005 |
| cse_cic_ids2018 | 0.434 ± 0.100 | 1.000 ± 0.000 | 0.947 ± 0.008 |
| iot_23 | 0.436 ± 0.037 | 0.643 ± 0.025 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.888 ± 0.001 | 0.303 ± 0.069 | 0.015 ± 0.003 |
| cse_cic_ids2018 | 0.709 ± 0.007 | 0.999 ± 0.000 | 0.946 ± 0.019 |
| iot_23 | 0.039 ± 0.011 | 0.276 ± 0.003 | 0.996 ± 0.000 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.026 ± 0.000 | 0.001 ± 0.000 | 0.003 ± 0.001 |
| cse_cic_ids2018 | 0.544 ± 0.060 | 0.010 ± 0.001 | 0.506 ± 0.072 |
| iot_23 | 0.013 ± 0.006 | 0.002 ± 0.001 | 0.009 ± 0.001 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.541 | 0.199 | 0.368 | nan | 0.005 | 0.015 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.050 | 0.000 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.999 | 1.000 | 0.528 | 0.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.981 | nan | 0.906 | 0.865 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.004 | 0.990 | 0.017 | 0.000 | 0.013 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.013 | 1.000 | nan | 0.000 | 0.042 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.055 | 0.399 | 0.653 | 0.210 | 0.549 | nan | 0.438 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.080 | 0.014 | nan | 0.009 | nan | 0.145 | nan | 0.466 | 0.081 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.073 | 0.004 | 0.074 | 0.004 | 0.061 | 0.101 | 0.011 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.054 | 0.113 | nan | 0.008 | nan | 0.434 | nan | 0.114 | 0.004 |
| kernel: iot_23 → cic_ids2017 | 0.116 | 0.065 | 0.945 | 0.185 | 0.027 | 0.166 | 0.175 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.048 | 0.023 | 0.989 | 0.051 | 0.028 | nan | 0.116 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.005 | 0.294 | 0.624 | 0.198 | 0.539 | nan | 0.172 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.011 | 0.006 | nan | 0.000 | nan | 0.083 | nan | 0.325 | 0.004 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.030 | 0.000 | 0.530 | 0.000 | 0.012 | 0.117 | 0.008 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.022 | 0.149 | nan | 0.000 | nan | 0.433 | nan | 0.173 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.027 | 0.023 | 0.982 | 0.033 | 0.002 | 0.065 | 0.104 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.007 | 0.002 | 0.995 | 0.028 | 0.001 | nan | 0.094 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.630 ± 0.059 | 0.734 ± 0.013 |
| cse_cic_ids2018 | 0.889 ± 0.044 | 0.809 ± 0.017 |
| iot_23 | 0.472 ± 0.133 | 0.202 ± 0.034 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| dir_changes | 1 | 1 | 2 |
| rst_cnt | 2 | 33 | 12 |
| dir_runs | 3 | 5 | 5 |
| resp_port | 4 | 4 | 3 |
| fwd_len_max | 5 | 27 | 19 |
| fwd_iat_min_us | 6 | 17 | 20 |
| win_init_bwd | 7 | 3 | 24 |
| fwd_len_min | 8 | 6 | 26 |
| fwd_len_std | 9 | 20 | 37 |
| win_init_fwd | 10 | 2 | 4 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.668 | 0.508 |
| cse_cic_ids2018 | 0.668 | 1.000 | 0.378 |
| iot_23 | 0.508 | 0.378 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.995 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.897 | 0.333 |
| iat_mean_us | attack | 0.885 | 0.333 |
| len_std | attack | 0.883 | 0.333 |
| fwd_bytes | attack | 0.865 | 0.333 |
| fwd_len_max | benign | 0.849 | 0.333 |
| len_max | attack | 0.848 | 0.333 |
| iat_max_us | attack | 0.844 | 0.333 |
| win_init_fwd | attack | 0.842 | 0.333 |
| len_max | benign | 0.836 | 0.333 |
| bwd_len_max | benign | 0.830 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -size | 0.003 | -0.003 | 0.092 | -0.000 | 0.022 | 0.000 |
| -direction | 0.021 | -0.000 | 0.039 | -0.000 | 0.011 | 0.000 |
| -port | 0.029 | -0.006 | 0.027 | -0.001 | 0.016 | 0.000 |
| -os_fingerprint | 0.011 | -0.001 | 0.014 | -0.000 | 0.015 | 0.000 |
| -proto | -0.002 | 0.000 | 0.002 | 0.000 | 0.008 | 0.000 |
| -volume | 0.010 | -0.001 | -0.002 | -0.000 | 0.010 | 0.000 |
| -timing | -0.019 | -0.009 | -0.009 | -0.002 | 0.019 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.716 | 0.605 | 0.671 | 0.697 |
| drop_domain_predictive | 0.766 | 0.605 | 0.765 | 0.697 |
| importance_weighting | 0.610 | 0.605 | 0.711 | 0.697 |
