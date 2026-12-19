# Cross-dataset results (early_w10)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 272659.0 | 0.446 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.996 ± 0.000 | 0.748 ± 0.023 | 0.773 ± 0.120 |
| cse_cic_ids2018 | 0.753 ± 0.080 | 1.000 ± 0.000 | 0.917 ± 0.011 |
| iot_23 | 0.667 ± 0.072 | 0.578 ± 0.040 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.001 | 0.834 ± 0.017 | 0.962 ± 0.027 |
| cse_cic_ids2018 | 0.581 ± 0.061 | 1.000 ± 0.000 | 0.988 ± 0.001 |
| iot_23 | 0.489 ± 0.044 | 0.606 ± 0.047 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.962 ± 0.002 | 0.464 ± 0.139 | 0.309 ± 0.316 |
| cse_cic_ids2018 | 0.737 ± 0.117 | 1.000 ± 0.000 | 0.898 ± 0.008 |
| iot_23 | 0.550 ± 0.131 | 0.487 ± 0.122 | 0.991 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.021 ± 0.001 | 0.009 ± 0.014 | 0.076 ± 0.129 |
| cse_cic_ids2018 | 0.324 ± 0.043 | 0.010 ± 0.000 | 0.287 ± 0.047 |
| iot_23 | 0.161 ± 0.040 | 0.151 ± 0.054 | 0.009 ± 0.001 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.022 | 0.000 | 1.000 | nan | 0.587 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.380 | nan | 0.035 | 0.013 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.982 | 1.000 | 0.410 | 0.600 | 0.796 | 0.825 |
| cse_cic_ids2018 → iot_23 | nan | 0.990 | nan | 0.730 | 0.504 | nan |
| iot_23 → cic_ids2017 | 0.114 | 0.039 | 0.996 | 0.816 | 0.925 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.025 | 0.000 | 0.968 | nan | 0.724 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.997 ± 0.000 | 0.855 ± 0.017 | 0.723 ± 0.101 |
| cse_cic_ids2018 | 0.814 ± 0.018 | 1.000 ± 0.000 | 0.911 ± 0.012 |
| iot_23 | 0.617 ± 0.050 | 0.557 ± 0.018 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.992 ± 0.000 | 0.840 ± 0.009 | 0.946 ± 0.029 |
| cse_cic_ids2018 | 0.630 ± 0.019 | 1.000 ± 0.000 | 0.985 ± 0.002 |
| iot_23 | 0.415 ± 0.026 | 0.633 ± 0.019 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.970 ± 0.005 | 0.101 ± 0.024 | 0.015 ± 0.002 |
| cse_cic_ids2018 | 0.999 ± 0.000 | 1.000 ± 0.000 | 0.921 ± 0.013 |
| iot_23 | 0.054 ± 0.018 | 0.305 ± 0.129 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.021 ± 0.001 | 0.001 ± 0.000 | 0.003 ± 0.000 |
| cse_cic_ids2018 | 0.445 ± 0.041 | 0.011 ± 0.000 | 0.389 ± 0.099 |
| iot_23 | 0.024 ± 0.009 | 0.080 ± 0.025 | 0.009 ± 0.002 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.000 | 0.000 | 0.069 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.009 | 0.000 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 | 0.883 |
| cse_cic_ids2018 → iot_23 | nan | 0.990 | nan | 0.804 | 0.840 | nan |
| iot_23 → cic_ids2017 | 0.014 | 0.000 | 0.982 | 0.040 | 0.049 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.001 | 0.000 | 0.988 | nan | 0.371 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | infiltration | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.045 | 0.780 | 0.919 | 0.050 | 0.227 | nan | 0.004 | 0.786 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.319 | 0.078 | nan | 0.687 | nan | 0.114 | nan | nan | 0.619 | 0.300 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.227 | 0.118 | 0.165 | 0.609 | 0.871 | 0.504 | 0.607 | nan | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.016 | 0.012 | nan | 0.564 | nan | 0.030 | nan | nan | 0.071 | 0.010 |
| kernel: iot_23 → cic_ids2017 | 0.178 | 0.853 | 0.856 | 0.087 | 0.097 | 0.544 | 0.034 | nan | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.177 | 0.469 | 0.768 | 0.015 | 0.054 | nan | 0.026 | 0.436 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.014 | 0.089 | 0.500 | 0.001 | 0.044 | nan | 0.000 | 0.747 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.053 | 0.007 | nan | 0.153 | nan | 0.030 | nan | nan | 0.322 | 0.045 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.152 | 0.057 | 0.377 | 0.218 | 0.240 | 0.502 | 0.213 | nan | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.001 | 0.000 | nan | 0.002 | nan | 0.000 | nan | nan | 0.016 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.063 | 0.352 | 0.937 | 0.006 | 0.068 | 0.151 | 0.053 | nan | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.166 | 0.555 | 0.963 | 0.002 | 0.027 | nan | 0.074 | 0.088 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.799 ± 0.013 | 0.846 ± 0.014 |
| cse_cic_ids2018 | 0.867 ± 0.056 | 0.717 ± 0.033 |
| iot_23 | 0.347 ± 0.304 | 0.869 ± 0.059 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| fwd_pkts | 1 | 15 | 4 |
| fwd_bytes | 2 | 7 | 12 |
| bwd_bytes | 3 | 4 | 9 |
| len_max | 4 | 5 | 11 |
| resp_port | 5 | 6 | 5 |
| duration_us | 6 | 3 | 8 |
| win_init_bwd | 7 | 1 | 14 |
| iat_max_us | 8 | 8 | 10 |
| ack_cnt | 9 | 13 | 13 |
| win_init_fwd | 10 | 2 | 3 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.620 | 0.391 |
| cse_cic_ids2018 | 0.620 | 1.000 | 0.304 |
| iot_23 | 0.391 | 0.304 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.991 | 0.333 |
| attack | 0.998 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| fwd_bytes | attack | 0.926 | 0.333 |
| len_max | attack | 0.909 | 0.333 |
| iat_max_us | attack | 0.897 | 0.333 |
| duration_us | attack | 0.886 | 0.333 |
| len_max | benign | 0.834 | 0.333 |
| win_init_bwd | attack | 0.832 | 0.333 |
| bwd_bytes | benign | 0.826 | 0.333 |
| fwd_bytes | benign | 0.824 | 0.333 |
| win_init_bwd | benign | 0.817 | 0.333 |
| resp_port | benign | 0.815 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -flags | 0.003 | -0.000 | 0.011 | -0.000 | 0.017 | 0.000 |
| -proto | -0.002 | -0.000 | 0.002 | -0.000 | 0.019 | 0.000 |
| -os_fingerprint | 0.024 | -0.004 | -0.003 | -0.001 | 0.020 | 0.000 |
| -size | -0.055 | -0.003 | -0.010 | -0.002 | 0.023 | 0.000 |
| -volume | 0.002 | -0.000 | -0.014 | -0.000 | 0.018 | 0.000 |
| -port | -0.038 | -0.000 | -0.022 | -0.000 | 0.026 | 0.000 |
| -timing | -0.072 | -0.002 | -0.142 | -0.001 | 0.024 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.714 | 0.746 | 0.645 | 0.742 |
| drop_domain_predictive | 0.699 | 0.746 | 0.655 | 0.742 |
| importance_weighting | 0.735 | 0.746 | 0.740 | 0.742 |
