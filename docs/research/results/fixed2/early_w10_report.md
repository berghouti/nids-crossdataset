# Cross-dataset results (early_w10)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 203479.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.986 ± 0.002 | 0.842 ± 0.033 | 0.434 ± 0.093 |
| cse_cic_ids2018 | 0.567 ± 0.017 | 0.999 ± 0.000 | 0.738 ± 0.015 |
| iot_23 | 0.686 ± 0.025 | 0.564 ± 0.052 | 0.999 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.946 ± 0.010 | 0.885 ± 0.014 | 0.890 ± 0.020 |
| cse_cic_ids2018 | 0.366 ± 0.012 | 0.999 ± 0.000 | 0.940 ± 0.010 |
| iot_23 | 0.503 ± 0.047 | 0.612 ± 0.062 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.882 ± 0.001 | 0.283 ± 0.112 | 0.030 ± 0.008 |
| cse_cic_ids2018 | 0.143 ± 0.017 | 0.999 ± 0.001 | 0.871 ± 0.015 |
| iot_23 | 0.543 ± 0.142 | 0.426 ± 0.106 | 0.990 ± 0.003 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.023 ± 0.001 | 0.001 ± 0.002 | 0.280 ± 0.201 |
| cse_cic_ids2018 | 0.350 ± 0.041 | 0.007 ± 0.003 | 0.236 ± 0.010 |
| iot_23 | 0.167 ± 0.051 | 0.157 ± 0.076 | 0.009 ± 0.001 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.448 | 0.207 | 0.380 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.018 | 0.072 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.143 | 0.340 | 0.744 | 0.024 | 0.000 | 0.985 |
| cse_cic_ids2018 → iot_23 | nan | 0.996 | nan | 0.653 | 0.350 | nan |
| iot_23 → cic_ids2017 | 0.113 | 0.043 | 0.995 | 0.810 | 0.285 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.156 | 0.018 | 0.970 | nan | 0.636 | 0.018 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.985 ± 0.001 | 0.836 ± 0.024 | 0.429 ± 0.047 |
| cse_cic_ids2018 | 0.680 ± 0.010 | 1.000 ± 0.000 | 0.734 ± 0.008 |
| iot_23 | 0.624 ± 0.048 | 0.574 ± 0.009 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.934 ± 0.002 | 0.873 ± 0.011 | 0.818 ± 0.012 |
| cse_cic_ids2018 | 0.429 ± 0.014 | 1.000 ± 0.000 | 0.933 ± 0.002 |
| iot_23 | 0.418 ± 0.037 | 0.665 ± 0.008 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.883 ± 0.001 | 0.113 ± 0.000 | 0.002 ± 0.002 |
| cse_cic_ids2018 | 0.675 ± 0.030 | 1.000 ± 0.000 | 0.965 ± 0.007 |
| iot_23 | 0.051 ± 0.013 | 0.330 ± 0.079 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.025 ± 0.001 | 0.000 ± 0.000 | 0.012 ± 0.027 |
| cse_cic_ids2018 | 0.454 ± 0.048 | 0.010 ± 0.001 | 0.480 ± 0.033 |
| iot_23 | 0.024 ± 0.011 | 0.094 ± 0.031 | 0.009 ± 0.001 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.416 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.000 | 0.000 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.793 | 0.999 | 1.000 | 0.507 | 0.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 1.000 | nan | 0.972 | 0.832 | nan |
| iot_23 → cic_ids2017 | 0.007 | 0.000 | 0.972 | 0.038 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.030 | 0.989 | nan | 0.289 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.033 | 0.312 | 0.759 | 0.204 | 0.535 | nan | 0.004 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.417 | 0.101 | nan | 0.462 | nan | 0.054 | nan | 0.538 | 0.450 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.090 | 0.004 | 0.015 | 0.230 | 0.028 | 0.025 | 0.456 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.165 | 0.182 | nan | 0.018 | nan | 0.569 | nan | 0.234 | 0.004 |
| kernel: iot_23 → cic_ids2017 | 0.183 | 0.289 | 0.856 | 0.094 | 0.098 | 0.559 | 0.048 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.183 | 0.481 | 0.779 | 0.033 | 0.151 | nan | 0.044 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.002 | 0.015 | 0.371 | 0.005 | 0.439 | nan | 0.000 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.140 | 0.007 | nan | 0.007 | nan | 0.014 | nan | 0.207 | 0.061 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.025 | 0.000 | 0.004 | 0.001 | 0.009 | 0.014 | 0.006 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.009 | 0.171 | nan | 0.000 | nan | 0.511 | nan | 0.215 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.061 | 0.004 | 0.938 | 0.006 | 0.066 | 0.151 | 0.015 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.193 | 0.566 | 0.967 | 0.059 | 0.027 | nan | 0.117 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.667 ± 0.011 | 0.710 ± 0.009 |
| cse_cic_ids2018 | 0.776 ± 0.068 | 0.711 ± 0.031 |
| iot_23 | 0.536 ± 0.237 | 0.254 ± 0.058 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| fwd_pkts | 1 | 8 | 4 |
| fwd_bytes | 2 | 12 | 12 |
| bwd_bytes | 3 | 11 | 9 |
| len_max | 4 | 7 | 11 |
| resp_port | 5 | 4 | 5 |
| win_init_bwd | 6 | 3 | 14 |
| duration_us | 7 | 5 | 8 |
| ack_cnt | 8 | 1 | 13 |
| win_init_fwd | 9 | 2 | 3 |
| iat_max_us | 10 | 14 | 10 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.546 | 0.353 |
| cse_cic_ids2018 | 0.546 | 1.000 | 0.531 |
| iot_23 | 0.353 | 0.531 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.991 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| iat_max_us | attack | 0.885 | 0.333 |
| duration_us | attack | 0.884 | 0.333 |
| fwd_bytes | attack | 0.856 | 0.333 |
| len_max | attack | 0.847 | 0.333 |
| win_init_fwd | attack | 0.843 | 0.333 |
| len_max | benign | 0.834 | 0.333 |
| bwd_bytes | benign | 0.829 | 0.333 |
| iat_min_us | attack | 0.827 | 0.333 |
| fwd_bytes | benign | 0.823 | 0.333 |
| win_init_bwd | benign | 0.820 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -os_fingerprint | 0.056 | -0.002 | 0.092 | -0.001 | 0.007 | 0.000 |
| -flags | 0.022 | 0.000 | 0.042 | 0.000 | 0.015 | 0.000 |
| -port | -0.005 | -0.000 | 0.020 | -0.000 | 0.019 | 0.000 |
| -size | -0.017 | 0.009 | 0.017 | -0.001 | 0.012 | 0.000 |
| -volume | 0.007 | 0.000 | 0.007 | 0.000 | 0.015 | 0.000 |
| -proto | -0.001 | 0.000 | -0.001 | 0.000 | 0.010 | 0.000 |
| -timing | -0.054 | -0.002 | -0.078 | -0.001 | 0.021 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.702 | 0.646 | 0.663 | 0.689 |
| drop_domain_predictive | 0.710 | 0.646 | 0.681 | 0.689 |
| importance_weighting | 0.614 | 0.646 | 0.695 | 0.689 |
