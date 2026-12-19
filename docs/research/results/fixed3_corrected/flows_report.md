# Cross-dataset results (flows)

Thresholds chosen on the training domain at FPR 1.00%; mean ± sd over seeds. **ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model equals the test set's attack share, shown here:

|  | test_flows | attack_share |
|---|---|---|
| cic_ids2017 | 202766.0 | 0.304 |
| cse_cic_ids2018 | 288601.0 | 0.477 |
| iot_23 | 58239.0 | 0.883 |

## E1 kernel - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.997 ± 0.001 | 0.804 ± 0.037 | 0.401 ± 0.191 |
| cse_cic_ids2018 | 0.486 ± 0.101 | 0.998 ± 0.001 | 0.789 ± 0.063 |
| iot_23 | 0.524 ± 0.024 | 0.632 ± 0.056 | 0.999 ± 0.000 |

## E1 kernel - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.991 ± 0.004 | 0.844 ± 0.028 | 0.890 ± 0.040 |
| cse_cic_ids2018 | 0.361 ± 0.080 | 0.999 ± 0.000 | 0.955 ± 0.012 |
| iot_23 | 0.406 ± 0.029 | 0.706 ± 0.032 | 1.000 ± 0.000 |

## E1 kernel - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.986 ± 0.001 | 0.434 ± 0.162 | 0.023 ± 0.009 |
| cse_cic_ids2018 | 0.403 ± 0.047 | 0.997 ± 0.001 | 0.790 ± 0.078 |
| iot_23 | 0.193 ± 0.033 | 0.286 ± 0.011 | 0.993 ± 0.001 |

## E1 kernel - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.020 ± 0.000 | 0.057 ± 0.017 | 0.008 ± 0.007 |
| cse_cic_ids2018 | 0.372 ± 0.052 | 0.011 ± 0.001 | 0.160 ± 0.027 |
| iot_23 | 0.109 ± 0.020 | 0.039 ± 0.012 | 0.007 ± 0.002 |

## E1 kernel - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.551 | 0.106 | 0.600 | nan | 0.507 | 0.297 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.103 | 0.001 | nan |
| cse_cic_ids2018 → cic_ids2017 | 0.450 | 0.003 | 0.993 | 0.537 | 0.081 | 0.950 |
| cse_cic_ids2018 → iot_23 | nan | 0.867 | nan | 0.706 | 0.545 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.159 | 0.991 | 0.203 | 0.001 | 0.352 |
| iot_23 → cse_cic_ids2018 | 0.002 | 0.047 | 0.999 | nan | 0.000 | 0.084 |

## E1 lgbm - roc_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.998 ± 0.000 | 0.891 ± 0.020 | 0.437 ± 0.102 |
| cse_cic_ids2018 | 0.619 ± 0.046 | 1.000 ± 0.000 | 0.783 ± 0.025 |
| iot_23 | 0.551 ± 0.019 | 0.530 ± 0.038 | 1.000 ± 0.000 |

## E1 lgbm - pr_auc (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.994 ± 0.000 | 0.911 ± 0.013 | 0.864 ± 0.027 |
| cse_cic_ids2018 | 0.417 ± 0.080 | 1.000 ± 0.000 | 0.945 ± 0.006 |
| iot_23 | 0.443 ± 0.037 | 0.647 ± 0.018 | 1.000 ± 0.000 |

## E1 lgbm - recall (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.989 ± 0.001 | 0.320 ± 0.067 | 0.021 ± 0.005 |
| cse_cic_ids2018 | 0.705 ± 0.011 | 0.999 ± 0.000 | 0.950 ± 0.014 |
| iot_23 | 0.043 ± 0.018 | 0.276 ± 0.003 | 0.996 ± 0.001 |

## E1 lgbm - fpr (rows = train, columns = test)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 0.020 ± 0.001 | 0.001 ± 0.000 | 0.004 ± 0.001 |
| cse_cic_ids2018 | 0.556 ± 0.046 | 0.010 ± 0.001 | 0.480 ± 0.055 |
| iot_23 | 0.012 ± 0.005 | 0.002 ± 0.001 | 0.009 ± 0.002 |

## E1 lgbm - cross-dataset recall per attack family (empty = family absent in test)

|  | dos | ddos | bruteforce | portscan | botnet_c2 | web_attack |
|---|---|---|---|---|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.541 | 0.199 | 0.055 | nan | 0.574 | 0.011 |
| cic_ids2017 → iot_23 | nan | 0.000 | nan | 0.090 | 0.018 | nan |
| cse_cic_ids2018 → cic_ids2017 | 1.000 | 0.978 | 1.000 | 0.527 | 0.999 | 1.000 |
| cse_cic_ids2018 → iot_23 | nan | 0.986 | nan | 0.909 | 0.911 | nan |
| iot_23 → cic_ids2017 | 0.000 | 0.013 | 0.990 | 0.019 | 0.000 | 0.248 |
| iot_23 → cse_cic_ids2018 | 0.000 | 0.012 | 1.000 | nan | 0.000 | 0.021 |

## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign = inversion)

|  | benign | botnet_c2 | bruteforce | ddos | dos | portscan | web_attack | exploit | malware_other |
|---|---|---|---|---|---|---|---|---|---|
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.071 | 0.588 | 0.748 | 0.161 | 0.559 | nan | 0.337 | nan | nan |
| kernel: cic_ids2017 → iot_23 | 0.038 | 0.026 | nan | 0.013 | nan | 0.151 | nan | 0.188 | 0.029 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.084 | 0.068 | 0.054 | 0.004 | 0.037 | 0.099 | 0.033 | nan | nan |
| kernel: cse_cic_ids2018 → iot_23 | 0.063 | 0.143 | nan | 0.008 | nan | 0.473 | nan | 0.147 | 0.004 |
| kernel: iot_23 → cic_ids2017 | 0.112 | 0.030 | 0.939 | 0.184 | 0.028 | 0.164 | 0.278 | nan | nan |
| kernel: iot_23 → cse_cic_ids2018 | 0.051 | 0.026 | 0.981 | 0.054 | 0.027 | nan | 0.129 | nan | nan |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.002 | 0.645 | 0.285 | 0.195 | 0.541 | nan | 0.070 | nan | nan |
| lgbm: cic_ids2017 → iot_23 | 0.008 | 0.044 | nan | 0.001 | nan | 0.103 | nan | 0.194 | 0.001 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.031 | 0.050 | 0.456 | 0.000 | 0.011 | 0.113 | 0.154 | nan | nan |
| lgbm: cse_cic_ids2018 → iot_23 | 0.026 | 0.157 | nan | 0.000 | nan | 0.467 | nan | 0.182 | 0.000 |
| lgbm: iot_23 → cic_ids2017 | 0.028 | 0.002 | 0.982 | 0.049 | 0.002 | 0.069 | 0.215 | nan | nan |
| lgbm: iot_23 → cse_cic_ids2018 | 0.007 | 0.002 | 0.995 | 0.029 | 0.001 | nan | 0.102 | nan | nan |

## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)

|  | kernel | lgbm |
|---|---|---|
| cic_ids2017 | 0.637 ± 0.043 | 0.731 ± 0.013 |
| cse_cic_ids2018 | 0.866 ± 0.073 | 0.839 ± 0.019 |
| iot_23 | 0.705 ± 0.180 | 0.535 ± 0.177 |

## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| dir_changes | 1 | 1 | 2 |
| rst_cnt | 2 | 33 | 12 |
| fwd_len_max | 3 | 27 | 19 |
| resp_port | 4 | 4 | 3 |
| dir_runs | 5 | 5 | 5 |
| win_init_fwd | 6 | 2 | 4 |
| bwd_len_std | 7 | 31 | 49 |
| len_std | 8 | 22 | 25 |
| fwd_iat_min_us | 9 | 17 | 20 |
| fwd_bytes | 10 | 34 | 7 |

Spearman rank agreement of importances between datasets:

|  | cic_ids2017 | cse_cic_ids2018 | iot_23 |
|---|---|---|---|
| cic_ids2017 | 1.000 | 0.636 | 0.564 |
| cse_cic_ids2018 | 0.636 | 1.000 | 0.378 |
| iot_23 | 0.564 | 0.378 | 1.000 |

## E4 dataset identifiability (balanced accuracy of predicting the dataset)

|  | dataset_balanced_acc | chance |
|---|---|---|
| benign | 0.995 | 0.333 |
| attack | 1.000 | 0.333 |

Most dataset-revealing single features:

|  | class | dataset_balanced_acc | chance |
|---|---|---|---|
| duration_us | attack | 0.900 | 0.333 |
| iat_mean_us | attack | 0.886 | 0.333 |
| len_std | attack | 0.884 | 0.333 |
| fwd_bytes | attack | 0.865 | 0.333 |
| len_max | attack | 0.851 | 0.333 |
| fwd_len_max | benign | 0.849 | 0.333 |
| iat_max_us | attack | 0.848 | 0.333 |
| win_init_fwd | attack | 0.842 | 0.333 |
| len_max | benign | 0.836 | 0.333 |
| bwd_len_max | benign | 0.830 | 0.333 |

## E6 ablation (lgbm): change vs the full model when a feature group is removed

Shortcut signature: in-domain change ~0, cross-dataset change > 0.

|  | d_pr_auc_cross | d_pr_auc_in_domain | d_roc_auc_cross | d_roc_auc_in_domain | sd_roc_cross | sd_roc_in_domain |
|---|---|---|---|---|---|---|
| -size | -0.001 | 0.000 | 0.087 | 0.000 | 0.023 | 0.000 |
| -direction | 0.023 | -0.000 | 0.014 | -0.000 | 0.023 | 0.000 |
| -port | 0.026 | -0.000 | 0.010 | -0.000 | 0.019 | 0.000 |
| -proto | -0.000 | -0.000 | 0.003 | -0.000 | 0.014 | 0.000 |
| -volume | 0.010 | 0.000 | -0.003 | 0.000 | 0.017 | 0.000 |
| -os_fingerprint | 0.008 | -0.001 | -0.005 | -0.000 | 0.020 | 0.000 |
| -timing | -0.026 | -0.002 | -0.041 | -0.001 | 0.016 | 0.000 |

## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)

|  | roc_auc | roc_auc_none | pr_auc | pr_auc_none |
|---|---|---|---|---|
| benign_quantile_norm | 0.697 | 0.635 | 0.657 | 0.705 |
| drop_domain_predictive | 0.765 | 0.635 | 0.769 | 0.705 |
| importance_weighting | 0.641 | 0.635 | 0.717 | 0.705 |
