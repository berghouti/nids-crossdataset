# Cross-dataset results (flows)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 203479.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.977 ± 0.010 | 0.823 ± 0.078 | 0.251 ± 0.075 |
| cse_cic_ids2018 | 0.486 ± 0.101 | 0.998 ± 0.001 | 0.789 ± 0.063 |
| iot_23 | 0.525 ± 0.024 | 0.632 ± 0.056 | 0.999 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.952 ± 0.006 | 0.854 ± 0.037 | 0.838 ± 0.015 |
| cse_cic_ids2018 | 0.361 ± 0.080 | 0.999 ± 0.000 | 0.955 ± 0.012 |
| iot_23 | 0.405 ± 0.029 | 0.706 ± 0.032 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.893 ± 0.002 | 0.313 ± 0.161 | 0.023 ± 0.004 |
| cse_cic_ids2018 | 0.402 ± 0.050 | 0.997 ± 0.001 | 0.790 ± 0.078 |
| iot_23 | 0.190 ± 0.033 | 0.286 ± 0.011 | 0.993 ± 0.001 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.026 ± 0.001 | 0.018 ± 0.018 | 0.007 ± 0.001 |
| cse_cic_ids2018 | 0.370 ± 0.052 | 0.011 ± 0.001 | 0.160 ± 0.027 |
| iot_23 | 0.110 ± 0.019 | 0.039 ± 0.012 | 0.007 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.530 | 0.199 | 0.217 | nan | 0.306 | 0.439 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.094 | 0.001 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.450 | 0.003 | 0.993 | 0.537 | 0.000 | 0.335 |
| cse_cic_ids2018 → iot_23 | nan | 0.867 | nan | 0.706 | 0.545 | nan |
| iot_23 → cic_ids2017 | 0.001 | 0.156 | 0.991 | 0.203 | 0.000 | 0.031 |
| iot_23 → cse_cic_ids2018 | 0.002 | 0.047 | 0.999 | nan | 0.000 | 0.084 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.000 | 0.873 ± 0.034 | 0.274 ± 0.052 |
| cse_cic_ids2018 | 0.618 ± 0.046 | 1.000 ± 0.000 | 0.783 ± 0.025 |
| iot_23 | 0.554 ± 0.019 | 0.530 ± 0.038 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.968 ± 0.002 | 0.895 ± 0.019 | 0.826 ± 0.013 |
| cse_cic_ids2018 | 0.416 ± 0.080 | 1.000 ± 0.000 | 0.945 ± 0.006 |
| iot_23 | 0.445 ± 0.037 | 0.647 ± 0.018 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.888 ± 0.001 | 0.285 ± 0.079 | 0.012 ± 0.004 |
| cse_cic_ids2018 | 0.702 ± 0.010 | 0.999 ± 0.000 | 0.950 ± 0.014 |
| iot_23 | 0.042 ± 0.018 | 0.276 ± 0.003 | 0.996 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.026 ± 0.001 | 0.001 ± 0.000 | 0.003 ± 0.001 |
| cse_cic_ids2018 | 0.558 ± 0.045 | 0.010 ± 0.001 | 0.480 ± 0.055 |
| iot_23 | 0.012 ± 0.005 | 0.002 ± 0.001 | 0.009 ± 0.002 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.528 | 0.199 | 0.314 | nan | 0.005 | 0.024 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.039 | 0.000 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.999 | 0.979 | 1.000 | 0.527 | 0.000 | 0.992 |
| cse_cic_ids2018 → iot_23 | nan | 0.986 | nan | 0.909 | 0.911 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.012 | 0.990 | 0.019 | 0.000 | 0.014 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.012 | 1.000 | nan | 0.000 | 0.021 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.059 | 0.541 | 0.651 | 0.209 | 0.547 | nan | 0.426 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.082 | 0.012 | nan | 0.008 | nan | 0.145 | nan | 0.447 | 0.081 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.083 | 0.004 | 0.054 | 0.004 | 0.038 | 0.099 | 0.008 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.063 | 0.143 | nan | 0.008 | nan | 0.473 | nan | 0.147 | 0.004 |
| kernel: iot_23 → cic_ids2017 | 0.113 | 0.091 | 0.939 | 0.183 | 0.028 | 0.164 | 0.167 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.051 | 0.026 | 0.981 | 0.054 | 0.027 | nan | 0.129 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.004 | 0.294 | 0.575 | 0.198 | 0.534 | nan | 0.161 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.013 | 0.007 | nan | 0.000 | nan | 0.079 | nan | 0.289 | 0.004 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.031 | 0.000 | 0.456 | 0.000 | 0.011 | 0.113 | 0.007 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.026 | 0.157 | nan | 0.000 | nan | 0.467 | nan | 0.182 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.028 | 0.025 | 0.982 | 0.048 | 0.002 | 0.069 | 0.110 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.007 | 0.002 | 0.995 | 0.029 | 0.001 | nan | 0.102 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.637 ± 0.043 | 0.731 ± 0.013 |
| cse_cic_ids2018 | 0.876 ± 0.074 | 0.807 ± 0.012 |
| iot_23 | 0.466 ± 0.143 | 0.207 ± 0.025 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| dir_changes | 1 | 1 | 2 |
| rst_cnt | 2 | 33 | 12 |
| dir_runs | 3 | 5 | 5 |
| resp_port | 4 | 4 | 3 |
| fwd_len_max | 5 | 27 | 19 |
| fwd_iat_min_us | 6 | 17 | 20 |
| win_init_bwd | 7 | 3 | 24 |
| fwd_len_min | 8 | 6 | 26 |
| fwd_len_std | 9 | 20 | 37 |
| win_init_fwd | 10 | 2 | 4 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.668 | 0.508 |
| cse_cic_ids2018 | 0.668 | 1.000 | 0.378 |
| iot_23 | 0.508 | 0.378 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.995 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.897 | 0.333 |
| iat_mean_us | attack | 0.885 | 0.333 |
| len_std | attack | 0.883 | 0.333 |
| fwd_bytes | attack | 0.865 | 0.333 |
| fwd_len_max | benign | 0.849 | 0.333 |
| len_max | attack | 0.848 | 0.333 |
| iat_max_us | attack | 0.844 | 0.333 |
| win_init_fwd | attack | 0.842 | 0.333 |
| len_max | benign | 0.836 | 0.333 |
| bwd_len_max | benign | 0.830 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -size | -0.002 | -0.003 | 0.079 | -0.000 | 0.024 | 0.000 |
| -direction | 0.027 | -0.000 | 0.042 | -0.000 | 0.018 | 0.000 |
| -port | 0.028 | -0.006 | 0.019 | -0.001 | 0.015 | 0.000 |
| -os_fingerprint | 0.012 | -0.001 | 0.013 | -0.000 | 0.017 | 0.000 |
| -proto | -0.001 | 0.000 | 0.004 | -0.000 | 0.010 | 0.000 |
| -volume | 0.011 | -0.001 | -0.001 | -0.000 | 0.010 | 0.000 |
| -timing | -0.020 | -0.009 | -0.014 | -0.002 | 0.017 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.717 | 0.605 | 0.672 | 0.696 |
| drop_domain_predictive | 0.762 | 0.605 | 0.763 | 0.696 |
| importance_weighting | 0.608 | 0.605 | 0.706 | 0.696 |
