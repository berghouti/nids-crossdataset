# Cross-dataset results (early_w5)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 203479.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.990 ± 0.001 | 0.786 ± 0.034 | 0.854 ± 0.034 |
| cse_cic_ids2018 | 0.738 ± 0.026 | 1.000 ± 0.000 | 0.586 ± 0.128 |
| iot_23 | 0.821 ± 0.022 | 0.412 ± 0.047 | 1.000 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.959 ± 0.004 | 0.836 ± 0.026 | 0.974 ± 0.005 |
| cse_cic_ids2018 | 0.625 ± 0.057 | 1.000 ± 0.000 | 0.907 ± 0.018 |
| iot_23 | 0.579 ± 0.031 | 0.496 ± 0.085 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.905 ± 0.003 | 0.632 ± 0.061 | 0.056 ± 0.009 |
| cse_cic_ids2018 | 0.711 ± 0.021 | 1.000 ± 0.000 | 0.624 ± 0.402 |
| iot_23 | 0.443 ± 0.213 | 0.225 ± 0.074 | 0.990 ± 0.002 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.024 ± 0.000 | 0.057 ± 0.027 | 0.030 ± 0.008 |
| cse_cic_ids2018 | 0.264 ± 0.075 | 0.008 ± 0.002 | 0.450 ± 0.050 |
| iot_23 | 0.118 ± 0.050 | 0.225 ± 0.229 | 0.008 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.725 | 0.223 | 0.935 | nan | 0.659 | 0.086 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.170 | 0.051 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.117 | 1.000 | 0.889 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.590 | nan | 0.873 | 0.735 | nan |
| iot_23 → cic_ids2017 | 0.001 | 0.321 | 0.971 | 0.552 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.233 | 0.050 | 0.533 | nan | 0.010 | 0.000 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.989 ± 0.000 | 0.816 ± 0.013 | 0.911 ± 0.006 |
| cse_cic_ids2018 | 0.877 ± 0.009 | 1.000 ± 0.000 | 0.547 ± 0.032 |
| iot_23 | 0.760 ± 0.013 | 0.458 ± 0.045 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.960 ± 0.003 | 0.868 ± 0.008 | 0.979 ± 0.003 |
| cse_cic_ids2018 | 0.708 ± 0.018 | 1.000 ± 0.000 | 0.889 ± 0.008 |
| iot_23 | 0.508 ± 0.025 | 0.461 ± 0.043 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.900 ± 0.002 | 0.592 ± 0.020 | 0.029 ± 0.009 |
| cse_cic_ids2018 | 0.934 ± 0.004 | 1.000 ± 0.000 | 0.981 ± 0.007 |
| iot_23 | 0.023 ± 0.020 | 0.044 ± 0.045 | 0.993 ± 0.000 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.025 ± 0.001 | 0.005 ± 0.002 | 0.007 ± 0.001 |
| cse_cic_ids2018 | 0.314 ± 0.041 | 0.009 ± 0.000 | 0.611 ± 0.018 |
| iot_23 | 0.022 ± 0.006 | 0.080 ± 0.078 | 0.009 ± 0.001 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.693 | 0.207 | 0.648 | nan | 0.944 | 0.000 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.096 | 0.001 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.985 | 1.000 | 0.897 | 1.000 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.998 | nan | 0.989 | 0.901 | nan |
| iot_23 → cic_ids2017 | 0.002 | 0.000 | 0.200 | 0.028 | 0.000 | 0.000 |
| iot_23 → cse_cic_ids2018 | 0.001 | 0.048 | 0.113 | nan | 0.000 | 0.000 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.267 | 0.662 | 0.936 | 0.273 | 0.751 | nan | 0.307 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.048 | 0.150 | nan | 0.396 | nan | 0.204 | nan | 0.634 | 0.005 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.028 | 0.086 | 0.845 | 0.008 | 0.820 | 0.187 | 0.040 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.196 | 0.105 | nan | 0.008 | nan | 0.259 | nan | 0.059 | 0.005 |
| kernel: iot_23 → cic_ids2017 | 0.120 | 0.131 | 0.657 | 0.244 | 0.015 | 0.475 | 0.035 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.228 | 0.049 | 0.439 | 0.050 | 0.186 | nan | 0.012 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.054 | 0.902 | 0.767 | 0.207 | 0.706 | nan | 0.091 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.014 | 0.017 | nan | 0.025 | nan | 0.162 | nan | 0.403 | 0.001 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.013 | 0.000 | 0.899 | 0.000 | 0.893 | 0.074 | 0.032 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.039 | 0.113 | nan | 0.000 | nan | 0.457 | nan | 0.122 | 0.001 |
| lgbm: iot_23 → cic_ids2017 | 0.047 | 0.011 | 0.555 | 0.015 | 0.005 | 0.168 | 0.047 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.199 | 0.100 | 0.394 | 0.063 | 0.044 | nan | 0.025 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.672 ± 0.027 | 0.811 ± 0.008 |
| cse_cic_ids2018 | 0.742 ± 0.060 | 0.774 ± 0.008 |
| iot_23 | 0.894 ± 0.008 | 0.604 ± 0.122 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| duration_us | 1 | 1 | 8 |
| fwd_bytes | 2 | 8 | 12 |
| len_max | 3 | 10 | 7 |
| resp_port | 4 | 3 | 4 |
| iat_max_us | 5 | 7 | 11 |
| win_init_bwd | 6 | 4 | 14 |
| win_init_fwd | 7 | 2 | 3 |
| psh_cnt | 8 | 12 | 16 |
| syn_cnt | 9 | 14 | 9 |
| iat_min_us | 10 | 5 | 1 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.728 | 0.325 |
| cse_cic_ids2018 | 0.728 | 1.000 | 0.651 |
| iot_23 | 0.325 | 0.651 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.988 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.884 | 0.333 |
| iat_max_us | attack | 0.873 | 0.333 |
| iat_min_us | attack | 0.861 | 0.333 |
| fwd_bytes | attack | 0.849 | 0.333 |
| fwd_bytes | benign | 0.847 | 0.333 |
| win_init_fwd | attack | 0.843 | 0.333 |
| len_max | benign | 0.824 | 0.333 |
| win_init_bwd | benign | 0.820 | 0.333 |
| resp_port | benign | 0.819 | 0.333 |
| resp_port | attack | 0.804 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -os_fingerprint | 0.010 | 0.002 | 0.029 | 0.000 | 0.013 | 0.000 |
| -port | 0.023 | -0.007 | 0.019 | -0.001 | 0.013 | 0.000 |
| -proto | -0.002 | 0.001 | -0.002 | 0.000 | 0.008 | 0.000 |
| -volume | 0.004 | -0.002 | -0.005 | -0.000 | 0.007 | 0.000 |
| -flags | -0.000 | 0.000 | -0.023 | 0.000 | 0.018 | 0.000 |
| -size | -0.023 | 0.001 | -0.063 | 0.000 | 0.009 | 0.000 |
| -timing | -0.024 | -0.009 | -0.103 | -0.003 | 0.015 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.594 | 0.728 | 0.582 | 0.735 |
| drop_domain_predictive | 0.716 | 0.728 | 0.704 | 0.735 |
| importance_weighting | 0.710 | 0.728 | 0.730 | 0.735 |
