# Cross-dataset results (early_w5)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.998 ± 0.000 | 0.802 ± 0.025 | 0.834 ± 0.036 |
| cse_cic_ids2018 | 0.727 ± 0.037 | 1.000 ± 0.000 | 0.636 ± 0.101 |
| iot_23 | 0.798 ± 0.085 | 0.435 ± 0.047 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.996 ± 0.000 | 0.826 ± 0.036 | 0.971 ± 0.005 |
| cse_cic_ids2018 | 0.601 ± 0.061 | 1.000 ± 0.000 | 0.915 ± 0.015 |
| iot_23 | 0.568 ± 0.051 | 0.507 ± 0.070 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.988 ± 0.002 | 0.710 ± 0.063 | 0.263 ± 0.268 |
| cse_cic_ids2018 | 0.713 ± 0.023 | 1.000 ± 0.000 | 0.771 ± 0.310 |
| iot_23 | 0.439 ± 0.173 | 0.201 ± 0.071 | 0.991 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.020 ± 0.001 | 0.175 ± 0.062 | 0.044 ± 0.007 |
| cse_cic_ids2018 | 0.257 ± 0.055 | 0.007 ± 0.002 | 0.429 ± 0.056 |
| iot_23 | 0.111 ± 0.038 | 0.197 ± 0.191 | 0.009 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.821 | 0.197 | 1.000 | nan | 0.886 | 0.670 |
| cic_ids2017 → iot_23 | nan | 0.270 | nan | 0.193 | 0.098 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.149 | 1.000 | 0.889 | 0.633 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.791 | nan | 0.873 | 0.721 | nan |
| iot_23 → cic_ids2017 | 0.001 | 0.243 | 0.964 | 0.573 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.239 | 0.041 | 0.451 | nan | 0.008 | 0.004 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.998 ± 0.000 | 0.880 ± 0.011 | 0.893 ± 0.012 |
| cse_cic_ids2018 | 0.875 ± 0.010 | 1.000 ± 0.000 | 0.554 ± 0.039 |
| iot_23 | 0.725 ± 0.048 | 0.463 ± 0.037 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.994 ± 0.000 | 0.910 ± 0.008 | 0.980 ± 0.002 |
| cse_cic_ids2018 | 0.700 ± 0.023 | 1.000 ± 0.000 | 0.889 ± 0.008 |
| iot_23 | 0.484 ± 0.037 | 0.468 ± 0.051 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.001 | 0.722 ± 0.005 | 0.047 ± 0.007 |
| cse_cic_ids2018 | 0.933 ± 0.009 | 1.000 ± 0.000 | 0.980 ± 0.005 |
| iot_23 | 0.034 ± 0.038 | 0.064 ± 0.084 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.021 ± 0.001 | 0.049 ± 0.001 | 0.009 ± 0.001 |
| cse_cic_ids2018 | 0.323 ± 0.042 | 0.009 ± 0.000 | 0.642 ± 0.075 |
| iot_23 | 0.022 ± 0.006 | 0.123 ± 0.125 | 0.009 ± 0.001 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.803 | 0.207 | 1.000 | nan | 0.966 | 0.052 |
| cic_ids2017 → iot_23 | nan | 0.001 | nan | 0.117 | 0.002 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.978 | 1.000 | 0.899 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.999 | nan | 0.985 | 0.900 | nan |
| iot_23 → cic_ids2017 | 0.002 | 0.000 | 0.294 | 0.042 | 0.001 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.002 | 0.040 | 0.192 | nan | 0.003 | 0.006 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.311 | 0.871 | 0.993 | 0.314 | 0.828 | nan | 0.728 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.104 | 0.173 | nan | 0.632 | nan | 0.222 | nan | 0.680 | 0.005 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.031 | 0.220 | 0.868 | 0.008 | 0.849 | 0.149 | 0.432 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.197 | 0.120 | nan | 0.008 | nan | 0.286 | nan | 0.061 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.115 | 0.078 | 0.640 | 0.207 | 0.015 | 0.454 | 0.013 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.207 | 0.051 | 0.404 | 0.045 | 0.188 | nan | 0.013 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.066 | 0.929 | 0.995 | 0.208 | 0.820 | nan | 0.387 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.021 | 0.015 | nan | 0.198 | nan | 0.147 | nan | 0.626 | 0.002 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.014 | 0.015 | 0.906 | 0.000 | 0.893 | 0.063 | 0.414 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.051 | 0.105 | nan | 0.000 | nan | 0.436 | nan | 0.111 | 0.001 |
| lgbm: iot_23 → cic_ids2017 | 0.048 | 0.041 | 0.629 | 0.013 | 0.005 | 0.167 | 0.004 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.218 | 0.094 | 0.447 | 0.060 | 0.052 | nan | 0.029 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.666 ± 0.029 | 0.813 ± 0.008 |
| cse_cic_ids2018 | 0.779 ± 0.042 | 0.805 ± 0.012 |
| iot_23 | 0.876 ± 0.017 | 0.698 ± 0.040 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| duration_us | 1 | 1 | 8 |
| fwd_bytes | 2 | 8 | 12 |
| iat_max_us | 3 | 7 | 11 |
| resp_port | 4 | 3 | 4 |
| len_max | 5 | 10 | 7 |
| win_init_bwd | 6 | 4 | 14 |
| win_init_fwd | 7 | 2 | 3 |
| syn_cnt | 8 | 14 | 9 |
| psh_cnt | 9 | 12 | 16 |
| len_first | 10 | 6 | 6 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.770 | 0.344 |
| cse_cic_ids2018 | 0.770 | 1.000 | 0.651 |
| iot_23 | 0.344 | 0.651 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.988 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.886 | 0.333 |
| iat_max_us | attack | 0.876 | 0.333 |
| iat_min_us | attack | 0.861 | 0.333 |
| fwd_bytes | attack | 0.849 | 0.333 |
| win_init_fwd | attack | 0.843 | 0.333 |
| fwd_bytes | benign | 0.843 | 0.333 |
| len_max | benign | 0.822 | 0.333 |
| win_init_bwd | benign | 0.818 | 0.333 |
| resp_port | benign | 0.818 | 0.333 |
| resp_port | attack | 0.803 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -port | 0.030 | -0.000 | 0.033 | -0.000 | 0.013 | 0.000 |
| -os_fingerprint | 0.009 | -0.002 | 0.027 | -0.000 | 0.010 | 0.000 |
| -volume | 0.011 | 0.000 | 0.004 | 0.000 | 0.012 | 0.000 |
| -proto | 0.000 | 0.000 | 0.001 | 0.000 | 0.010 | 0.000 |
| -flags | 0.009 | -0.000 | -0.008 | -0.000 | 0.014 | 0.000 |
| -size | -0.022 | 0.001 | -0.043 | 0.000 | 0.020 | 0.000 |
| -timing | -0.012 | -0.005 | -0.082 | -0.003 | 0.015 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.624 | 0.732 | 0.594 | 0.739 |
| drop_domain_predictive | 0.723 | 0.732 | 0.712 | 0.739 |
| importance_weighting | 0.722 | 0.732 | 0.738 | 0.739 |
