# Cross-dataset results (early_w1)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 272659.0 | 0.446 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.904 ± 0.000 | 0.746 ± 0.020 | 0.653 ± 0.069 |
| cse_cic_ids2018 | 0.631 ± 0.024 | 0.999 ± 0.000 | 0.518 ± 0.046 |
| iot_23 | 0.694 ± 0.063 | 0.716 ± 0.059 | 0.985 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.783 ± 0.001 | 0.761 ± 0.011 | 0.910 ± 0.022 |
| cse_cic_ids2018 | 0.434 ± 0.019 | 0.999 ± 0.000 | 0.912 ± 0.016 |
| iot_23 | 0.516 ± 0.033 | 0.808 ± 0.036 | 0.997 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.334 ± 0.005 | 0.014 ± 0.002 | 0.182 ± 0.077 |
| cse_cic_ids2018 | 0.321 ± 0.033 | 0.996 ± 0.000 | 0.031 ± 0.098 |
| iot_23 | 0.099 ± 0.034 | 0.000 ± 0.000 | 0.806 ± 0.000 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.019 ± 0.002 | 0.003 ± 0.000 | 0.209 ± 0.099 |
| cse_cic_ids2018 | 0.119 ± 0.039 | 0.001 ± 0.000 | 0.035 ± 0.007 |
| iot_23 | 0.004 ± 0.001 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.109 | nan | 0.428 | 0.868 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.100 | 0.000 | 0.000 | 0.505 | 0.995 | 0.100 |
| cse_cic_ids2018 → iot_23 | nan | 0.042 | nan | 0.000 | 0.001 | nan |
| iot_23 → cic_ids2017 | 0.003 | 0.006 | 0.000 | 0.159 | 0.005 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.905 ± 0.000 | 0.709 ± 0.001 | 0.529 ± 0.150 |
| cse_cic_ids2018 | 0.756 ± 0.036 | 0.999 ± 0.000 | 0.535 ± 0.093 |
| iot_23 | 0.556 ± 0.019 | 0.750 ± 0.051 | 0.985 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.783 ± 0.000 | 0.737 ± 0.002 | 0.887 ± 0.030 |
| cse_cic_ids2018 | 0.514 ± 0.017 | 0.999 ± 0.000 | 0.897 ± 0.019 |
| iot_23 | 0.358 ± 0.028 | 0.830 ± 0.025 | 0.997 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.337 ± 0.005 | 0.014 ± 0.002 | 0.213 ± 0.067 |
| cse_cic_ids2018 | 0.319 ± 0.033 | 0.996 ± 0.000 | 0.007 ± 0.019 |
| iot_23 | 0.042 ± 0.019 | 0.000 ± 0.000 | 0.807 ± 0.000 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.019 ± 0.001 | 0.001 ± 0.000 | 0.152 ± 0.003 |
| cse_cic_ids2018 | 0.105 ± 0.038 | 0.000 ± 0.000 | 0.025 ± 0.006 |
| iot_23 | 0.005 ± 0.001 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.033 | nan | 0.847 | 0.991 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.100 | 0.000 | 0.000 | 0.502 | 0.895 | 0.100 |
| cse_cic_ids2018 → iot_23 | nan | 0.009 | nan | 0.000 | 0.001 | nan |
| iot_23 → cic_ids2017 | 0.004 | 0.007 | 0.000 | 0.065 | 0.005 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | infiltration | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.120 | 0.703 | 0.551 | 0.016 | 0.503 | nan | 0.324 | 0.774 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.702 | 0.967 | nan | 0.887 | nan | 0.856 | nan | nan | 0.631 | 0.695 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.098 | 0.990 | 0.005 | 0.004 | 0.007 | 0.504 | 0.007 | nan | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.009 | 0.004 | nan | 0.005 | nan | 0.005 | nan | nan | 0.005 | 0.004 |
| kernel: iot_23 → cic_ids2017 | 0.067 | 0.047 | 0.264 | 0.017 | 0.179 | 0.228 | 0.176 | nan | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.028 | 0.179 | 0.264 | 0.007 | 0.176 | nan | 0.044 | 0.103 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.063 | 0.199 | 0.540 | 0.000 | 0.495 | nan | 0.058 | 0.769 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.577 | 0.991 | nan | 0.596 | nan | 0.924 | nan | nan | 0.650 | 0.428 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.090 | 0.155 | 0.000 | 0.000 | 0.007 | 0.500 | 0.007 | nan | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.003 | 0.000 | nan | 0.000 | nan | 0.000 | nan | nan | 0.000 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.026 | 0.004 | 0.254 | 0.007 | 0.034 | 0.075 | 0.030 | nan | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.001 | 0.011 | 0.205 | 0.000 | 0.018 | nan | 0.001 | 0.010 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.666 ± 0.025 | 0.663 ± 0.007 |
| cse_cic_ids2018 | 0.596 ± 0.025 | 0.614 ± 0.038 |
| iot_23 | 0.439 ± 0.091 | 0.533 ± 0.101 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| resp_port | 1 | 1 | 3 |
| fwd_bytes | 2 | 4 | 2 |
| win_init_fwd | 3 | 2 | 4 |
| len_first | 4 | 5 | 7 |
| syn_cnt | 5 | 7 | 9 |
| len_max | 6 | 6 | 12 |
| len_min | 7 | 11 | 14 |
| flags_first | 8 | 3 | 5 |
| ack_cnt | 9 | 9 | 8 |
| bwd_bytes | 10 | 18 | 1 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.853 | 0.712 |
| cse_cic_ids2018 | 0.853 | 1.000 | 0.586 |
| iot_23 | 0.712 | 0.586 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.940 | 0.333 |
| attack | 0.962 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| resp_port | benign | 0.814 | 0.333 |
| win_init_fwd | attack | 0.802 | 0.333 |
| flags_first | attack | 0.778 | 0.333 |
| fwd_bytes | benign | 0.749 | 0.333 |
| len_max | benign | 0.749 | 0.333 |
| len_min | benign | 0.749 | 0.333 |
| len_first | benign | 0.749 | 0.333 |
| win_init_fwd | benign | 0.712 | 0.333 |
| len_max | attack | 0.709 | 0.333 |
| len_min | attack | 0.709 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -os_fingerprint | 0.035 | -0.018 | 0.013 | -0.011 | 0.045 | 0.000 |
| -volume | 0.001 | 0.000 | 0.012 | 0.000 | 0.032 | 0.000 |
| -proto | 0.000 | 0.000 | 0.004 | 0.000 | 0.024 | 0.000 |
| -timing | -0.000 | 0.000 | -0.000 | 0.000 | 0.000 | 0.000 |
| -size | -0.030 | -0.000 | -0.025 | -0.000 | 0.039 | 0.000 |
| -port | -0.042 | -0.156 | -0.027 | -0.108 | 0.039 | 0.000 |
| -flags | -0.006 | -0.000 | -0.042 | -0.000 | 0.037 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.529 | 0.639 | 0.599 | 0.704 |
| drop_domain_predictive | 0.688 | 0.639 | 0.669 | 0.704 |
| importance_weighting | 0.612 | 0.639 | 0.681 | 0.704 |
