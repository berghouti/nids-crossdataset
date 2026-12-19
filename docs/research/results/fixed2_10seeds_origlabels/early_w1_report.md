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
| cic_ids2017 | 0.903 ± 0.000 | 0.787 ± 0.050 | 0.245 ± 0.017 |
| cse_cic_ids2018 | 0.509 ± 0.025 | 0.997 ± 0.000 | 0.797 ± 0.025 |
| iot_23 | 0.700 ± 0.063 | 0.803 ± 0.026 | 0.985 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.782 ± 0.001 | 0.819 ± 0.037 | 0.847 ± 0.012 |
| cse_cic_ids2018 | 0.316 ± 0.020 | 0.994 ± 0.000 | 0.966 ± 0.005 |
| iot_23 | 0.529 ± 0.032 | 0.871 ± 0.012 | 0.997 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.331 ± 0.005 | 0.102 ± 0.035 | 0.125 ± 0.070 |
| cse_cic_ids2018 | 0.024 ± 0.048 | 0.941 ± 0.000 | 0.196 ± 0.126 |
| iot_23 | 0.099 ± 0.034 | 0.000 ± 0.000 | 0.806 ± 0.000 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.015 ± 0.001 | 0.003 ± 0.000 | 0.192 ± 0.065 |
| cse_cic_ids2018 | 0.028 ± 0.054 | 0.000 ± 0.000 | 0.005 ± 0.009 |
| iot_23 | 0.001 ± 0.000 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.372 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.009 | nan | 0.504 | 0.885 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.199 | 0.000 | 0.000 | 0.004 | 0.000 | 0.200 |
| cse_cic_ids2018 → iot_23 | nan | 0.269 | nan | 0.000 | 0.001 | nan |
| iot_23 → cic_ids2017 | 0.003 | 0.010 | 0.000 | 0.159 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.904 ± 0.000 | 0.775 ± 0.009 | 0.351 ± 0.039 |
| cse_cic_ids2018 | 0.614 ± 0.042 | 0.997 ± 0.000 | 0.833 ± 0.012 |
| iot_23 | 0.562 ± 0.019 | 0.832 ± 0.025 | 0.985 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.784 ± 0.000 | 0.798 ± 0.009 | 0.854 ± 0.006 |
| cse_cic_ids2018 | 0.375 ± 0.014 | 0.995 ± 0.000 | 0.974 ± 0.002 |
| iot_23 | 0.367 ± 0.029 | 0.892 ± 0.009 | 0.997 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.336 ± 0.002 | 0.102 ± 0.035 | 0.204 ± 0.012 |
| cse_cic_ids2018 | 0.001 ± 0.002 | 0.942 ± 0.000 | 0.133 ± 0.140 |
| iot_23 | 0.043 ± 0.019 | 0.000 ± 0.000 | 0.807 ± 0.000 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.016 ± 0.001 | 0.001 ± 0.000 | 0.152 ± 0.007 |
| cse_cic_ids2018 | 0.002 ± 0.001 | 0.000 ± 0.000 | 0.003 ± 0.001 |
| iot_23 | 0.002 ± 0.001 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.376 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.005 | nan | 0.917 | 0.991 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.000 | 0.000 | 0.000 | 0.002 | 0.000 | 0.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.182 | nan | 0.000 | 0.000 | nan |
| iot_23 → cic_ids2017 | 0.004 | 0.011 | 0.000 | 0.065 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.111 | 0.799 | 0.510 | 0.078 | 0.645 | nan | 0.326 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.520 | 0.966 | nan | 0.020 | nan | 0.857 | nan | 0.620 | 0.203 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.022 | 0.052 | 0.004 | 0.004 | 0.130 | 0.007 | 0.131 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.012 | 0.004 | nan | 0.293 | nan | 0.004 | nan | 0.004 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.065 | 0.044 | 0.264 | 0.020 | 0.179 | 0.228 | 0.176 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.028 | 0.179 | 0.264 | 0.015 | 0.212 | nan | 0.044 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.057 | 0.230 | 0.493 | 0.007 | 0.655 | nan | 0.036 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.385 | 0.990 | nan | 0.032 | nan | 0.924 | nan | 0.644 | 0.145 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.004 | 0.002 | 0.000 | 0.000 | 0.013 | 0.002 | 0.013 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.003 | 0.000 | nan | 0.160 | nan | 0.000 | nan | 0.000 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.024 | 0.000 | 0.254 | 0.010 | 0.034 | 0.075 | 0.030 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.001 | 0.011 | 0.205 | 0.000 | 0.095 | nan | 0.001 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.565 ± 0.025 | 0.558 ± 0.010 |
| cse_cic_ids2018 | 0.479 ± 0.028 | 0.632 ± 0.039 |
| iot_23 | 0.430 ± 0.096 | 0.706 ± 0.050 |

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
| -port | -0.021 | -0.142 | 0.035 | -0.099 | 0.018 | 0.000 |
| -volume | 0.001 | 0.000 | 0.006 | 0.000 | 0.011 | 0.000 |
| -timing | -0.000 | 0.000 | -0.000 | 0.000 | 0.000 | 0.000 |
| -proto | -0.001 | 0.000 | -0.004 | 0.000 | 0.016 | 0.000 |
| -flags | 0.000 | -0.000 | -0.007 | -0.000 | 0.017 | 0.000 |
| -os_fingerprint | 0.014 | -0.012 | -0.015 | -0.008 | 0.011 | 0.000 |
| -size | -0.022 | -0.000 | -0.025 | -0.000 | 0.021 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.606 | 0.661 | 0.614 | 0.710 |
| drop_domain_predictive | 0.666 | 0.661 | 0.681 | 0.710 |
| importance_weighting | 0.611 | 0.661 | 0.695 | 0.710 |
