# Cross-dataset results (early_w5)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 203479.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.989 ± 0.001 | 0.782 ± 0.025 | 0.863 ± 0.027 |
| cse_cic_ids2018 | 0.732 ± 0.036 | 1.000 ± 0.000 | 0.636 ± 0.101 |
| iot_23 | 0.796 ± 0.084 | 0.435 ± 0.047 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.957 ± 0.003 | 0.830 ± 0.020 | 0.974 ± 0.004 |
| cse_cic_ids2018 | 0.604 ± 0.060 | 1.000 ± 0.000 | 0.915 ± 0.015 |
| iot_23 | 0.565 ± 0.051 | 0.507 ± 0.070 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.907 ± 0.005 | 0.598 ± 0.056 | 0.090 ± 0.112 |
| cse_cic_ids2018 | 0.720 ± 0.022 | 1.000 ± 0.000 | 0.771 ± 0.310 |
| iot_23 | 0.436 ± 0.171 | 0.201 ± 0.071 | 0.991 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.024 ± 0.001 | 0.055 ± 0.031 | 0.032 ± 0.008 |
| cse_cic_ids2018 | 0.255 ± 0.055 | 0.007 ± 0.002 | 0.429 ± 0.056 |
| iot_23 | 0.112 ± 0.040 | 0.197 ± 0.191 | 0.009 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.724 | 0.227 | 0.946 | nan | 0.448 | 0.100 |
| cic_ids2017 → iot_23 | nan | 0.046 | nan | 0.159 | 0.067 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.999 | 0.152 | 1.000 | 0.889 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.791 | nan | 0.873 | 0.721 | nan |
| iot_23 → cic_ids2017 | 0.001 | 0.243 | 0.964 | 0.574 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.239 | 0.041 | 0.451 | nan | 0.008 | 0.004 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.989 ± 0.000 | 0.817 ± 0.011 | 0.908 ± 0.007 |
| cse_cic_ids2018 | 0.873 ± 0.010 | 1.000 ± 0.000 | 0.554 ± 0.039 |
| iot_23 | 0.726 ± 0.047 | 0.463 ± 0.037 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.959 ± 0.004 | 0.869 ± 0.007 | 0.977 ± 0.003 |
| cse_cic_ids2018 | 0.698 ± 0.023 | 1.000 ± 0.000 | 0.889 ± 0.008 |
| iot_23 | 0.486 ± 0.036 | 0.468 ± 0.051 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.900 ± 0.002 | 0.600 ± 0.032 | 0.028 ± 0.008 |
| cse_cic_ids2018 | 0.933 ± 0.009 | 1.000 ± 0.000 | 0.980 ± 0.005 |
| iot_23 | 0.034 ± 0.038 | 0.064 ± 0.084 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.025 ± 0.001 | 0.009 ± 0.012 | 0.007 ± 0.001 |
| cse_cic_ids2018 | 0.327 ± 0.042 | 0.009 ± 0.000 | 0.642 ± 0.075 |
| iot_23 | 0.021 ± 0.006 | 0.123 ± 0.125 | 0.009 ± 0.001 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.693 | 0.207 | 0.685 | nan | 0.931 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.097 | 0.001 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.978 | 1.000 | 0.899 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.999 | nan | 0.985 | 0.900 | nan |
| iot_23 → cic_ids2017 | 0.002 | 0.000 | 0.294 | 0.042 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.002 | 0.040 | 0.192 | nan | 0.003 | 0.006 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.247 | 0.543 | 0.938 | 0.272 | 0.749 | nan | 0.311 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.049 | 0.150 | nan | 0.374 | nan | 0.197 | nan | 0.641 | 0.005 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.030 | 0.086 | 0.868 | 0.009 | 0.849 | 0.148 | 0.053 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.197 | 0.120 | nan | 0.008 | nan | 0.286 | nan | 0.061 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.116 | 0.125 | 0.640 | 0.206 | 0.015 | 0.455 | 0.030 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.207 | 0.051 | 0.404 | 0.045 | 0.188 | nan | 0.013 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.057 | 0.886 | 0.812 | 0.207 | 0.706 | nan | 0.090 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.015 | 0.018 | nan | 0.021 | nan | 0.156 | nan | 0.386 | 0.001 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.014 | 0.000 | 0.906 | 0.000 | 0.891 | 0.063 | 0.032 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.051 | 0.105 | nan | 0.000 | nan | 0.436 | nan | 0.111 | 0.001 |
| lgbm: iot_23 → cic_ids2017 | 0.048 | 0.011 | 0.629 | 0.013 | 0.006 | 0.168 | 0.057 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.218 | 0.094 | 0.447 | 0.060 | 0.052 | nan | 0.029 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.668 ± 0.029 | 0.810 ± 0.008 |
| cse_cic_ids2018 | 0.753 ± 0.049 | 0.772 ± 0.010 |
| iot_23 | 0.895 ± 0.011 | 0.628 ± 0.098 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| duration_us | 1 | 1 | 8 |
| fwd_bytes | 2 | 8 | 12 |
| len_max | 3 | 10 | 7 |
| resp_port | 4 | 3 | 4 |
| iat_max_us | 5 | 7 | 11 |
| win_init_bwd | 6 | 4 | 14 |
| win_init_fwd | 7 | 2 | 3 |
| psh_cnt | 8 | 12 | 16 |
| syn_cnt | 9 | 14 | 9 |
| iat_min_us | 10 | 5 | 1 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.728 | 0.325 |
| cse_cic_ids2018 | 0.728 | 1.000 | 0.651 |
| iot_23 | 0.325 | 0.651 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.988 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.884 | 0.333 |
| iat_max_us | attack | 0.873 | 0.333 |
| iat_min_us | attack | 0.861 | 0.333 |
| fwd_bytes | attack | 0.849 | 0.333 |
| fwd_bytes | benign | 0.847 | 0.333 |
| win_init_fwd | attack | 0.843 | 0.333 |
| len_max | benign | 0.824 | 0.333 |
| win_init_bwd | benign | 0.820 | 0.333 |
| resp_port | benign | 0.819 | 0.333 |
| resp_port | attack | 0.804 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -os_fingerprint | 0.011 | 0.002 | 0.032 | -0.000 | 0.011 | 0.000 |
| -port | 0.029 | -0.006 | 0.026 | -0.001 | 0.015 | 0.000 |
| -volume | 0.012 | -0.000 | 0.002 | -0.000 | 0.012 | 0.000 |
| -proto | 0.000 | 0.001 | 0.001 | 0.000 | 0.010 | 0.000 |
| -flags | 0.006 | 0.001 | -0.017 | 0.000 | 0.015 | 0.000 |
| -size | -0.018 | 0.002 | -0.057 | 0.000 | 0.017 | 0.000 |
| -timing | -0.017 | -0.009 | -0.097 | -0.003 | 0.017 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.596 | 0.723 | 0.579 | 0.731 |
| drop_domain_predictive | 0.717 | 0.723 | 0.705 | 0.731 |
| importance_weighting | 0.707 | 0.723 | 0.732 | 0.731 |
