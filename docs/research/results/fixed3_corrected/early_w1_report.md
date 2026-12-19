# Cross-dataset results (early_w1)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.904 ± 0.000 | 0.797 ± 0.014 | 0.653 ± 0.069 |
| cse_cic_ids2018 | 0.508 ± 0.025 | 0.997 ± 0.000 | 0.797 ± 0.025 |
| iot_23 | 0.694 ± 0.063 | 0.803 ± 0.026 | 0.985 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.783 ± 0.001 | 0.809 ± 0.005 | 0.910 ± 0.022 |
| cse_cic_ids2018 | 0.315 ± 0.020 | 0.994 ± 0.000 | 0.966 ± 0.005 |
| iot_23 | 0.516 ± 0.033 | 0.871 ± 0.012 | 0.997 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.334 ± 0.005 | 0.114 ± 0.000 | 0.182 ± 0.077 |
| cse_cic_ids2018 | 0.023 ± 0.045 | 0.941 ± 0.000 | 0.196 ± 0.126 |
| iot_23 | 0.099 ± 0.034 | 0.000 ± 0.000 | 0.806 ± 0.000 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.019 ± 0.002 | 0.003 ± 0.000 | 0.209 ± 0.099 |
| cse_cic_ids2018 | 0.028 ± 0.054 | 0.000 ± 0.000 | 0.005 ± 0.009 |
| iot_23 | 0.004 ± 0.001 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.417 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.109 | nan | 0.428 | 0.868 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.199 | 0.000 | 0.000 | 0.004 | 0.000 | 0.200 |
| cse_cic_ids2018 → iot_23 | nan | 0.269 | nan | 0.000 | 0.001 | nan |
| iot_23 → cic_ids2017 | 0.003 | 0.006 | 0.000 | 0.159 | 0.005 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.905 ± 0.000 | 0.779 ± 0.002 | 0.529 ± 0.150 |
| cse_cic_ids2018 | 0.613 ± 0.042 | 0.997 ± 0.000 | 0.833 ± 0.012 |
| iot_23 | 0.556 ± 0.019 | 0.832 ± 0.025 | 0.985 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.783 ± 0.000 | 0.801 ± 0.002 | 0.887 ± 0.030 |
| cse_cic_ids2018 | 0.373 ± 0.014 | 0.995 ± 0.000 | 0.974 ± 0.002 |
| iot_23 | 0.358 ± 0.028 | 0.892 ± 0.009 | 0.997 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.337 ± 0.005 | 0.114 ± 0.000 | 0.213 ± 0.067 |
| cse_cic_ids2018 | 0.001 ± 0.002 | 0.942 ± 0.000 | 0.133 ± 0.140 |
| iot_23 | 0.042 ± 0.019 | 0.000 ± 0.000 | 0.807 ± 0.000 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.019 ± 0.001 | 0.001 ± 0.000 | 0.152 ± 0.003 |
| cse_cic_ids2018 | 0.002 ± 0.001 | 0.000 ± 0.000 | 0.003 ± 0.001 |
| iot_23 | 0.005 ± 0.001 | 0.000 ± 0.000 | 0.007 ± 0.000 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.417 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.033 | nan | 0.847 | 0.991 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.000 | 0.000 | 0.000 | 0.002 | 0.000 | 0.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.182 | nan | 0.000 | 0.000 | nan |
| iot_23 → cic_ids2017 | 0.004 | 0.007 | 0.000 | 0.065 | 0.005 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.000 | nan | 0.000 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.120 | 0.703 | 0.551 | 0.080 | 0.675 | nan | 0.324 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.702 | 0.967 | nan | 0.887 | nan | 0.856 | nan | 0.631 | 0.695 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.022 | 0.052 | 0.004 | 0.004 | 0.130 | 0.007 | 0.131 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.012 | 0.004 | nan | 0.293 | nan | 0.004 | nan | 0.004 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.067 | 0.047 | 0.264 | 0.017 | 0.179 | 0.228 | 0.176 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.028 | 0.179 | 0.264 | 0.015 | 0.212 | nan | 0.044 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.063 | 0.199 | 0.540 | 0.012 | 0.674 | nan | 0.058 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.577 | 0.991 | nan | 0.596 | nan | 0.924 | nan | 0.650 | 0.428 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.004 | 0.002 | 0.000 | 0.000 | 0.013 | 0.002 | 0.013 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.003 | 0.000 | nan | 0.160 | nan | 0.000 | nan | 0.000 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.026 | 0.004 | 0.254 | 0.007 | 0.034 | 0.075 | 0.030 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.001 | 0.011 | 0.205 | 0.000 | 0.095 | nan | 0.001 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.561 ± 0.025 | 0.556 ± 0.010 |
| cse_cic_ids2018 | 0.528 ± 0.021 | 0.607 ± 0.077 |
| iot_23 | 0.324 ± 0.051 | 0.708 ± 0.015 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| resp_port | 1 | 1 | 3 |
| fwd_bytes | 2 | 4 | 2 |
| win_init_fwd | 3 | 2 | 4 |
| len_first | 4 | 5 | 7 |
| syn_cnt | 5 | 8 | 9 |
| len_max | 6 | 6 | 12 |
| len_min | 7 | 13 | 14 |
| flags_first | 8 | 3 | 5 |
| ack_cnt | 9 | 10 | 8 |
| bwd_bytes | 10 | 17 | 1 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.759 | 0.712 |
| cse_cic_ids2018 | 0.759 | 1.000 | 0.497 |
| iot_23 | 0.712 | 0.497 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.941 | 0.333 |
| attack | 0.996 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| win_init_fwd | attack | 0.843 | 0.333 |
| resp_port | benign | 0.816 | 0.333 |
| resp_port | attack | 0.804 | 0.333 |
| fwd_bytes | benign | 0.749 | 0.333 |
| len_max | benign | 0.749 | 0.333 |
| len_min | benign | 0.749 | 0.333 |
| len_first | benign | 0.749 | 0.333 |
| flags_first | attack | 0.726 | 0.333 |
| win_init_fwd | benign | 0.711 | 0.333 |
| fwd_bytes | attack | 0.695 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -volume | 0.001 | 0.000 | 0.004 | 0.000 | 0.021 | 0.000 |
| -timing | -0.000 | 0.000 | -0.000 | 0.000 | 0.000 | 0.000 |
| -proto | -0.001 | 0.000 | -0.001 | 0.000 | 0.017 | 0.000 |
| -flags | -0.005 | -0.000 | -0.037 | -0.000 | 0.035 | 0.000 |
| -size | -0.026 | -0.000 | -0.049 | -0.000 | 0.035 | 0.000 |
| -os_fingerprint | 0.006 | -0.012 | -0.051 | -0.008 | 0.028 | 0.000 |
| -port | -0.040 | -0.144 | -0.082 | -0.101 | 0.031 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.605 | 0.691 | 0.612 | 0.714 |
| drop_domain_predictive | 0.679 | 0.691 | 0.686 | 0.714 |
| importance_weighting | 0.639 | 0.691 | 0.699 | 0.714 |
