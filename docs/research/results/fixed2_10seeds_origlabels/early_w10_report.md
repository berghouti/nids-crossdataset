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
| cic_ids2017 | 0.986 ± 0.001 | 0.832 ± 0.041 | 0.456 ± 0.100 |
| cse_cic_ids2018 | 0.524 ± 0.091 | 0.999 ± 0.001 | 0.737 ± 0.010 |
| iot_23 | 0.664 ± 0.071 | 0.580 ± 0.042 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.945 ± 0.008 | 0.879 ± 0.019 | 0.896 ± 0.016 |
| cse_cic_ids2018 | 0.353 ± 0.035 | 0.999 ± 0.000 | 0.940 ± 0.008 |
| iot_23 | 0.487 ± 0.044 | 0.628 ± 0.051 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.882 ± 0.002 | 0.312 ± 0.121 | 0.031 ± 0.007 |
| cse_cic_ids2018 | 0.140 ± 0.016 | 0.999 ± 0.000 | 0.873 ± 0.016 |
| iot_23 | 0.545 ± 0.130 | 0.445 ± 0.078 | 0.991 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.023 ± 0.001 | 0.002 ± 0.001 | 0.248 ± 0.164 |
| cse_cic_ids2018 | 0.346 ± 0.045 | 0.006 ± 0.003 | 0.236 ± 0.010 |
| iot_23 | 0.161 ± 0.040 | 0.151 ± 0.054 | 0.009 ± 0.001 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.456 | 0.207 | 0.478 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.023 | 0.055 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.126 | 0.340 | 0.699 | 0.024 | 0.000 | 0.980 |
| cse_cic_ids2018 → iot_23 | nan | 0.997 | nan | 0.664 | 0.326 | nan |
| iot_23 → cic_ids2017 | 0.113 | 0.039 | 0.996 | 0.816 | 0.269 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.173 | 0.014 | 0.968 | nan | 0.724 | 0.015 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.985 ± 0.001 | 0.829 ± 0.020 | 0.432 ± 0.034 |
| cse_cic_ids2018 | 0.676 ± 0.018 | 1.000 ± 0.000 | 0.735 ± 0.007 |
| iot_23 | 0.618 ± 0.049 | 0.580 ± 0.019 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.935 ± 0.002 | 0.872 ± 0.010 | 0.819 ± 0.009 |
| cse_cic_ids2018 | 0.427 ± 0.028 | 1.000 ± 0.000 | 0.934 ± 0.003 |
| iot_23 | 0.414 ± 0.026 | 0.674 ± 0.015 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.884 ± 0.001 | 0.113 ± 0.000 | 0.002 ± 0.001 |
| cse_cic_ids2018 | 0.678 ± 0.022 | 1.000 ± 0.000 | 0.961 ± 0.007 |
| iot_23 | 0.053 ± 0.018 | 0.341 ± 0.078 | 0.993 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.025 ± 0.001 | 0.000 ± 0.000 | 0.006 ± 0.019 |
| cse_cic_ids2018 | 0.473 ± 0.048 | 0.010 ± 0.001 | 0.480 ± 0.071 |
| iot_23 | 0.024 ± 0.009 | 0.080 ± 0.025 | 0.009 ± 0.002 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.416 | 0.000 | 0.000 | nan | 0.000 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.000 | 0.000 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.822 | 0.999 | 1.000 | 0.507 | 0.100 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 1.000 | nan | 0.956 | 0.805 | nan |
| iot_23 → cic_ids2017 | 0.014 | 0.000 | 0.982 | 0.040 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.015 | 0.989 | nan | 0.372 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.036 | 0.356 | 0.760 | 0.203 | 0.538 | nan | 0.004 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.394 | 0.093 | nan | 0.433 | nan | 0.058 | nan | 0.591 | 0.417 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.094 | 0.004 | 0.012 | 0.235 | 0.025 | 0.025 | 0.424 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.168 | 0.181 | nan | 0.019 | nan | 0.570 | nan | 0.235 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.177 | 0.292 | 0.856 | 0.087 | 0.096 | 0.544 | 0.041 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.177 | 0.469 | 0.769 | 0.031 | 0.166 | nan | 0.040 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.002 | 0.013 | 0.403 | 0.005 | 0.440 | nan | 0.000 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.130 | 0.008 | nan | 0.006 | nan | 0.014 | nan | 0.204 | 0.048 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.025 | 0.000 | 0.004 | 0.001 | 0.007 | 0.013 | 0.005 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.009 | 0.171 | nan | 0.000 | nan | 0.507 | nan | 0.214 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.063 | 0.005 | 0.937 | 0.006 | 0.068 | 0.151 | 0.016 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.166 | 0.555 | 0.963 | 0.047 | 0.028 | nan | 0.086 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.666 ± 0.022 | 0.697 ± 0.020 |
| cse_cic_ids2018 | 0.779 ± 0.056 | 0.722 ± 0.031 |
| iot_23 | 0.559 ± 0.165 | 0.242 ± 0.043 |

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
| -os_fingerprint | 0.050 | -0.002 | 0.088 | -0.001 | 0.010 | 0.000 |
| -flags | 0.022 | 0.001 | 0.042 | 0.000 | 0.012 | 0.000 |
| -port | -0.005 | -0.000 | 0.025 | -0.001 | 0.023 | 0.000 |
| -size | -0.018 | 0.009 | 0.019 | -0.001 | 0.012 | 0.000 |
| -volume | 0.008 | 0.000 | 0.008 | 0.000 | 0.012 | 0.000 |
| -proto | -0.002 | 0.000 | -0.002 | 0.000 | 0.010 | 0.000 |
| -timing | -0.047 | -0.002 | -0.072 | -0.001 | 0.019 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.702 | 0.645 | 0.662 | 0.690 |
| drop_domain_predictive | 0.713 | 0.645 | 0.683 | 0.690 |
| importance_weighting | 0.622 | 0.645 | 0.696 | 0.690 |
