# Cross-dataset results (early_w1)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 203479.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.903 ± 0.000 | 0.808 ± 0.052 | 0.242 ± 0.012 |
| cse_cic_ids2018 | 0.520 ± 0.029 | 0.997 ± 0.000 | 0.814 ± 0.013 |
| iot_23 | 0.726 ± 0.025 | 0.812 ± 0.023 | 0.985 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.781 ± 0.001 | 0.833 ± 0.026 | 0.842 ± 0.012 |
| cse_cic_ids2018 | 0.326 ± 0.022 | 0.994 ± 0.000 | 0.970 ± 0.003 |
| iot_23 | 0.539 ± 0.018 | 0.877 ± 0.010 | 0.997 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.332 ± 0.004 | 0.112 ± 0.001 | 0.099 ± 0.056 |
| cse_cic_ids2018 | 0.001 ± 0.002 | 0.941 ± 0.000 | 0.259 ± 0.080 |
| iot_23 | 0.112 ± 0.008 | 0.000 ± 0.000 | 0.806 ± 0.000 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.016 ± 0.001 | 0.003 ± 0.000 | 0.180 ± 0.070 |
| cse_cic_ids2018 | 0.002 ± 0.001 | 0.000 ± 0.000 | 0.001 ± 0.001 |
| iot_23 | 0.001 ± 0.000 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.412 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.009 | nan | 0.377 | 0.850 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.000 | 0.000 | 0.000 | 0.001 | 0.000 | 0.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.355 | nan | 0.000 | 0.000 | nan |
| iot_23 → cic_ids2017 | 0.004 | 0.011 | 0.000 | 0.179 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.903 ± 0.000 | 0.777 ± 0.002 | 0.376 ± 0.025 |
| cse_cic_ids2018 | 0.616 ± 0.052 | 0.997 ± 0.000 | 0.825 ± 0.012 |
| iot_23 | 0.562 ± 0.011 | 0.844 ± 0.013 | 0.985 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.784 ± 0.000 | 0.800 ± 0.002 | 0.858 ± 0.005 |
| cse_cic_ids2018 | 0.374 ± 0.018 | 0.995 ± 0.000 | 0.973 ± 0.001 |
| iot_23 | 0.361 ± 0.020 | 0.896 ± 0.008 | 0.997 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.335 ± 0.001 | 0.114 ± 0.000 | 0.209 ± 0.000 |
| cse_cic_ids2018 | 0.000 ± 0.000 | 0.942 ± 0.000 | 0.160 ± 0.146 |
| iot_23 | 0.041 ± 0.019 | 0.000 ± 0.000 | 0.807 ± 0.000 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.016 ± 0.000 | 0.001 ± 0.001 | 0.155 ± 0.001 |
| cse_cic_ids2018 | 0.001 ± 0.000 | 0.000 ± 0.000 | 0.004 ± 0.000 |
| iot_23 | 0.002 ± 0.001 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.417 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.006 | nan | 0.938 | 0.991 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.219 | nan | 0.000 | 0.000 | nan |
| iot_23 → cic_ids2017 | 0.004 | 0.011 | 0.000 | 0.063 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.108 | 0.799 | 0.533 | 0.077 | 0.678 | nan | 0.312 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.525 | 0.963 | nan | 0.020 | nan | 0.855 | nan | 0.613 | 0.223 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.006 | 0.058 | 0.004 | 0.004 | 0.004 | 0.006 | 0.004 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.011 | 0.004 | nan | 0.324 | nan | 0.004 | nan | 0.004 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.065 | 0.042 | 0.264 | 0.020 | 0.193 | 0.245 | 0.190 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.029 | 0.197 | 0.264 | 0.016 | 0.219 | nan | 0.050 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.057 | 0.209 | 0.531 | 0.007 | 0.677 | nan | 0.034 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.397 | 0.990 | nan | 0.038 | nan | 0.927 | nan | 0.643 | 0.168 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.002 | 0.002 | 0.000 | 0.000 | 0.001 | 0.001 | 0.001 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.003 | 0.000 | nan | 0.171 | nan | 0.000 | nan | 0.000 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.023 | 0.000 | 0.254 | 0.011 | 0.034 | 0.072 | 0.030 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.001 | 0.013 | 0.221 | 0.000 | 0.103 | nan | 0.002 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.561 ± 0.026 | 0.555 ± 0.012 |
| cse_cic_ids2018 | 0.478 ± 0.027 | 0.625 ± 0.047 |
| iot_23 | 0.427 ± 0.105 | 0.714 ± 0.061 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| resp_port | 1 | 1 | 3 |
| fwd_bytes | 2 | 4 | 2 |
| win_init_fwd | 3 | 2 | 4 |
| len_first | 4 | 5 | 7 |
| len_max | 5 | 6 | 12 |
| syn_cnt | 6 | 8 | 9 |
| flags_first | 7 | 3 | 5 |
| win_init_bwd | 8 | 17 | 16 |
| ack_cnt | 9 | 10 | 8 |
| len_min | 10 | 13 | 14 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.797 | 0.665 |
| cse_cic_ids2018 | 0.797 | 1.000 | 0.497 |
| iot_23 | 0.665 | 0.497 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.942 | 0.333 |
| attack | 0.997 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| win_init_fwd | attack | 0.842 | 0.333 |
| resp_port | benign | 0.817 | 0.333 |
| resp_port | attack | 0.806 | 0.333 |
| fwd_bytes | benign | 0.750 | 0.333 |
| len_max | benign | 0.750 | 0.333 |
| len_min | benign | 0.750 | 0.333 |
| len_first | benign | 0.750 | 0.333 |
| flags_first | attack | 0.726 | 0.333 |
| win_init_fwd | benign | 0.712 | 0.333 |
| fwd_bytes | attack | 0.697 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -port | -0.019 | -0.142 | 0.028 | -0.099 | 0.013 | 0.000 |
| -volume | 0.000 | 0.000 | 0.000 | 0.000 | 0.009 | 0.000 |
| -timing | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| -proto | -0.002 | 0.000 | -0.009 | 0.000 | 0.020 | 0.000 |
| -flags | -0.003 | -0.000 | -0.015 | 0.000 | 0.019 | 0.000 |
| -os_fingerprint | 0.017 | -0.012 | -0.018 | -0.008 | 0.012 | 0.000 |
| -size | -0.019 | -0.000 | -0.025 | -0.000 | 0.010 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.598 | 0.667 | 0.605 | 0.710 |
| drop_domain_predictive | 0.669 | 0.667 | 0.684 | 0.710 |
| importance_weighting | 0.613 | 0.667 | 0.697 | 0.710 |
