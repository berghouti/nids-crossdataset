# Cross-dataset results (early_w5)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 272659.0 | 0.446 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.998 ± 0.000 | 0.734 ± 0.028 | 0.834 ± 0.036 |
| cse_cic_ids2018 | 0.852 ± 0.021 | 1.000 ± 0.000 | 0.861 ± 0.018 |
| iot_23 | 0.798 ± 0.085 | 0.384 ± 0.051 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.996 ± 0.000 | 0.734 ± 0.048 | 0.971 ± 0.005 |
| cse_cic_ids2018 | 0.634 ± 0.025 | 1.000 ± 0.000 | 0.979 ± 0.005 |
| iot_23 | 0.568 ± 0.051 | 0.459 ± 0.053 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.988 ± 0.002 | 0.627 ± 0.064 | 0.263 ± 0.268 |
| cse_cic_ids2018 | 0.910 ± 0.040 | 1.000 ± 0.000 | 0.854 ± 0.005 |
| iot_23 | 0.439 ± 0.173 | 0.145 ± 0.054 | 0.991 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.020 ± 0.001 | 0.175 ± 0.062 | 0.044 ± 0.007 |
| cse_cic_ids2018 | 0.203 ± 0.024 | 0.009 ± 0.002 | 0.362 ± 0.016 |
| iot_23 | 0.111 ± 0.038 | 0.197 ± 0.191 | 0.009 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.504 | 0.103 | 1.000 | nan | 0.902 | 0.732 |
| cic_ids2017 → iot_23 | nan | 0.270 | nan | 0.193 | 0.098 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.461 | 0.892 | 0.982 | 0.994 | 0.000 | 0.400 |
| cse_cic_ids2018 → iot_23 | nan | 0.990 | nan | 0.594 | 0.179 | nan |
| iot_23 → cic_ids2017 | 0.001 | 0.243 | 0.964 | 0.573 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.002 | 0.000 | 0.450 | nan | 0.006 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.998 ± 0.000 | 0.826 ± 0.016 | 0.893 ± 0.012 |
| cse_cic_ids2018 | 0.862 ± 0.006 | 1.000 ± 0.000 | 0.875 ± 0.018 |
| iot_23 | 0.725 ± 0.048 | 0.412 ± 0.033 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.994 ± 0.000 | 0.855 ± 0.013 | 0.980 ± 0.002 |
| cse_cic_ids2018 | 0.690 ± 0.016 | 1.000 ± 0.000 | 0.979 ± 0.005 |
| iot_23 | 0.484 ± 0.037 | 0.423 ± 0.037 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.001 | 0.615 ± 0.003 | 0.047 ± 0.007 |
| cse_cic_ids2018 | 0.997 ± 0.003 | 1.000 ± 0.000 | 0.970 ± 0.023 |
| iot_23 | 0.034 ± 0.038 | 0.047 ± 0.053 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.021 ± 0.001 | 0.049 ± 0.001 | 0.009 ± 0.001 |
| cse_cic_ids2018 | 0.394 ± 0.028 | 0.012 ± 0.001 | 0.766 ± 0.090 |
| iot_23 | 0.022 ± 0.006 | 0.123 ± 0.125 | 0.009 ± 0.001 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.502 | 0.000 | 1.000 | nan | 0.977 | 0.058 |
| cic_ids2017 → iot_23 | nan | 0.001 | nan | 0.117 | 0.002 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.991 | 1.000 | 0.999 | 0.914 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.990 | nan | 0.927 | 0.916 | nan |
| iot_23 → cic_ids2017 | 0.002 | 0.000 | 0.294 | 0.042 | 0.001 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.000 | 0.193 | nan | 0.002 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | infiltration | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.311 | 0.882 | 0.993 | 0.211 | 0.506 | nan | 0.776 | 0.753 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.104 | 0.173 | nan | 0.632 | nan | 0.222 | nan | nan | 0.680 | 0.005 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.132 | 0.003 | 0.748 | 0.694 | 0.259 | 0.528 | 0.189 | nan | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.051 | 0.050 | nan | 0.542 | nan | 0.186 | nan | nan | 0.057 | 0.024 |
| kernel: iot_23 → cic_ids2017 | 0.115 | 0.078 | 0.640 | 0.207 | 0.015 | 0.454 | 0.013 | nan | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.207 | 0.049 | 0.403 | 0.008 | 0.014 | nan | 0.010 | 0.469 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.066 | 0.940 | 0.995 | 0.004 | 0.520 | nan | 0.420 | 0.776 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.021 | 0.015 | nan | 0.198 | nan | 0.147 | nan | nan | 0.626 | 0.002 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.137 | 0.003 | 0.921 | 0.553 | 0.404 | 0.505 | 0.275 | nan | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.014 | 0.082 | nan | 0.314 | nan | 0.434 | nan | nan | 0.063 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.048 | 0.041 | 0.629 | 0.013 | 0.005 | 0.167 | 0.004 | nan | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.218 | 0.091 | 0.447 | 0.003 | 0.004 | nan | 0.009 | 0.141 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.851 ± 0.030 | 0.899 ± 0.007 |
| cse_cic_ids2018 | 0.702 ± 0.053 | 0.731 ± 0.015 |
| iot_23 | 0.801 ± 0.182 | 0.864 ± 0.034 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| duration_us | 1 | 1 | 8 |
| fwd_bytes | 2 | 5 | 12 |
| iat_max_us | 3 | 6 | 11 |
| resp_port | 4 | 4 | 4 |
| len_max | 5 | 7 | 7 |
| win_init_bwd | 6 | 2 | 14 |
| win_init_fwd | 7 | 3 | 3 |
| syn_cnt | 8 | 15 | 9 |
| psh_cnt | 9 | 11 | 16 |
| len_first | 10 | 12 | 6 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.794 | 0.344 |
| cse_cic_ids2018 | 0.794 | 1.000 | 0.480 |
| iot_23 | 0.344 | 0.480 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.989 | 0.333 |
| attack | 0.998 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| fwd_bytes | attack | 0.908 | 0.333 |
| len_max | attack | 0.884 | 0.333 |
| duration_us | attack | 0.876 | 0.333 |
| iat_max_us | attack | 0.873 | 0.333 |
| iat_min_us | attack | 0.863 | 0.333 |
| fwd_bytes | benign | 0.841 | 0.333 |
| win_init_bwd | attack | 0.832 | 0.333 |
| len_max | benign | 0.819 | 0.333 |
| win_init_bwd | benign | 0.818 | 0.333 |
| resp_port | benign | 0.815 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -volume | 0.009 | 0.000 | 0.006 | 0.000 | 0.011 | 0.000 |
| -proto | -0.001 | 0.000 | -0.002 | 0.000 | 0.009 | 0.000 |
| -flags | -0.001 | -0.000 | -0.017 | -0.000 | 0.014 | 0.000 |
| -port | 0.001 | -0.000 | -0.018 | -0.000 | 0.011 | 0.000 |
| -os_fingerprint | 0.013 | -0.002 | -0.027 | -0.000 | 0.013 | 0.000 |
| -size | -0.068 | 0.001 | -0.082 | 0.000 | 0.022 | 0.000 |
| -timing | -0.025 | -0.005 | -0.113 | -0.003 | 0.015 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.640 | 0.765 | 0.607 | 0.735 |
| drop_domain_predictive | 0.702 | 0.765 | 0.672 | 0.735 |
| importance_weighting | 0.759 | 0.765 | 0.726 | 0.735 |
