# Cross-dataset results (early_w10)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.996 ± 0.000 | 0.804 ± 0.021 | 0.773 ± 0.120 |
| cse_cic_ids2018 | 0.522 ± 0.092 | 0.999 ± 0.001 | 0.737 ± 0.010 |
| iot_23 | 0.667 ± 0.072 | 0.580 ± 0.042 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.001 | 0.876 ± 0.013 | 0.962 ± 0.027 |
| cse_cic_ids2018 | 0.352 ± 0.035 | 0.999 ± 0.000 | 0.940 ± 0.008 |
| iot_23 | 0.489 ± 0.044 | 0.628 ± 0.051 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.962 ± 0.002 | 0.543 ± 0.078 | 0.309 ± 0.316 |
| cse_cic_ids2018 | 0.134 ± 0.017 | 0.999 ± 0.000 | 0.873 ± 0.016 |
| iot_23 | 0.550 ± 0.131 | 0.445 ± 0.078 | 0.991 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.021 ± 0.001 | 0.009 ± 0.014 | 0.076 ± 0.129 |
| cse_cic_ids2018 | 0.348 ± 0.045 | 0.006 ± 0.003 | 0.236 ± 0.010 |
| iot_23 | 0.161 ± 0.040 | 0.151 ± 0.054 | 0.009 ± 0.001 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.427 | 0.184 | 1.000 | nan | 0.578 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.380 | nan | 0.035 | 0.013 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.125 | 0.334 | 0.699 | 0.024 | 0.164 | 0.627 |
| cse_cic_ids2018 → iot_23 | nan | 0.997 | nan | 0.664 | 0.326 | nan |
| iot_23 → cic_ids2017 | 0.114 | 0.039 | 0.996 | 0.816 | 0.925 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.173 | 0.014 | 0.968 | nan | 0.724 | 0.015 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.997 ± 0.000 | 0.881 ± 0.012 | 0.723 ± 0.101 |
| cse_cic_ids2018 | 0.678 ± 0.018 | 1.000 ± 0.000 | 0.735 ± 0.007 |
| iot_23 | 0.617 ± 0.050 | 0.580 ± 0.019 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.992 ± 0.000 | 0.882 ± 0.008 | 0.946 ± 0.029 |
| cse_cic_ids2018 | 0.428 ± 0.028 | 1.000 ± 0.000 | 0.934 ± 0.003 |
| iot_23 | 0.415 ± 0.026 | 0.674 ± 0.015 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.970 ± 0.005 | 0.133 ± 0.027 | 0.015 ± 0.002 |
| cse_cic_ids2018 | 0.681 ± 0.022 | 1.000 ± 0.000 | 0.961 ± 0.007 |
| iot_23 | 0.054 ± 0.018 | 0.341 ± 0.078 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.021 ± 0.001 | 0.001 ± 0.000 | 0.003 ± 0.000 |
| cse_cic_ids2018 | 0.470 ± 0.048 | 0.010 ± 0.001 | 0.480 ± 0.071 |
| iot_23 | 0.024 ± 0.009 | 0.080 ± 0.025 | 0.009 ± 0.002 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.420 | 0.000 | 0.068 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.009 | 0.000 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.823 | 0.999 | 1.000 | 0.507 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 1.000 | nan | 0.956 | 0.805 | nan |
| iot_23 → cic_ids2017 | 0.014 | 0.000 | 0.982 | 0.040 | 0.049 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.015 | 0.989 | nan | 0.372 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.045 | 0.767 | 0.919 | 0.225 | 0.512 | nan | 0.004 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.319 | 0.078 | nan | 0.682 | nan | 0.114 | nan | 0.619 | 0.300 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.094 | 0.005 | 0.012 | 0.231 | 0.024 | 0.025 | 0.153 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.168 | 0.181 | nan | 0.019 | nan | 0.570 | nan | 0.235 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.178 | 0.853 | 0.856 | 0.087 | 0.097 | 0.544 | 0.034 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.177 | 0.469 | 0.769 | 0.031 | 0.166 | nan | 0.040 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.014 | 0.087 | 0.499 | 0.025 | 0.445 | nan | 0.000 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.053 | 0.007 | nan | 0.153 | nan | 0.030 | nan | 0.322 | 0.045 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.025 | 0.000 | 0.004 | 0.001 | 0.007 | 0.013 | 0.065 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.009 | 0.171 | nan | 0.000 | nan | 0.507 | nan | 0.214 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.063 | 0.352 | 0.937 | 0.006 | 0.068 | 0.151 | 0.053 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.166 | 0.557 | 0.963 | 0.047 | 0.028 | nan | 0.086 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.666 ± 0.022 | 0.698 ± 0.021 |
| cse_cic_ids2018 | 0.858 ± 0.054 | 0.752 ± 0.026 |
| iot_23 | 0.243 ± 0.090 | 0.372 ± 0.048 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| fwd_pkts | 1 | 8 | 4 |
| fwd_bytes | 2 | 12 | 12 |
| bwd_bytes | 3 | 11 | 9 |
| len_max | 4 | 7 | 11 |
| resp_port | 5 | 4 | 5 |
| duration_us | 6 | 5 | 8 |
| win_init_bwd | 7 | 3 | 14 |
| iat_max_us | 8 | 14 | 10 |
| ack_cnt | 9 | 1 | 13 |
| win_init_fwd | 10 | 2 | 3 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.576 | 0.391 |
| cse_cic_ids2018 | 0.576 | 1.000 | 0.531 |
| iot_23 | 0.391 | 0.531 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.991 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.886 | 0.333 |
| iat_max_us | attack | 0.886 | 0.333 |
| fwd_bytes | attack | 0.855 | 0.333 |
| len_max | attack | 0.849 | 0.333 |
| win_init_fwd | attack | 0.843 | 0.333 |
| len_max | benign | 0.831 | 0.333 |
| bwd_bytes | benign | 0.828 | 0.333 |
| iat_min_us | attack | 0.826 | 0.333 |
| fwd_bytes | benign | 0.823 | 0.333 |
| win_init_bwd | benign | 0.817 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -os_fingerprint | 0.041 | -0.004 | 0.061 | -0.001 | 0.016 | 0.000 |
| -flags | 0.018 | -0.000 | 0.037 | -0.000 | 0.019 | 0.000 |
| -port | -0.016 | -0.000 | 0.017 | -0.000 | 0.026 | 0.000 |
| -proto | -0.002 | -0.000 | 0.000 | -0.000 | 0.017 | 0.000 |
| -size | -0.028 | -0.003 | -0.006 | -0.002 | 0.023 | 0.000 |
| -volume | 0.003 | -0.000 | -0.010 | -0.000 | 0.016 | 0.000 |
| -timing | -0.066 | -0.002 | -0.120 | -0.001 | 0.026 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.714 | 0.703 | 0.659 | 0.713 |
| drop_domain_predictive | 0.725 | 0.703 | 0.687 | 0.713 |
| importance_weighting | 0.704 | 0.703 | 0.726 | 0.713 |
