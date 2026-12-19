# Cross-dataset summary (95% t-intervals over seeds)

## Overview

|  | cross ROC-AUC | in-domain ROC-AUC | seeds |
|---|---|---|---|
| early_w1 / kernel | 0.709 ± 0.012 | 0.962 ± 0.000 | 10 |
| early_w1 / lgbm | 0.691 ± 0.021 | 0.962 ± 0.000 | 10 |
| early_w5 / kernel | 0.705 ± 0.021 | 0.999 ± 0.000 | 10 |
| early_w5 / lgbm | 0.732 ± 0.007 | 0.999 ± 0.000 | 10 |
| early_w10 / kernel | 0.680 ± 0.025 | 0.998 ± 0.000 | 10 |
| early_w10 / lgbm | 0.703 ± 0.015 | 0.999 ± 0.000 | 10 |
| flows / kernel | 0.606 ± 0.031 | 0.998 ± 0.000 | 10 |
| flows / lgbm | 0.635 ± 0.011 | 0.999 ± 0.000 | 10 |

## Cross-dataset ROC-AUC per pair - kernel

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.797 ± 0.010 | 0.653 ± 0.049 | 0.508 ± 0.018 | 0.797 ± 0.018 | 0.694 ± 0.045 | 0.803 ± 0.018 |
| early_w5 | 0.802 ± 0.018 | 0.834 ± 0.026 | 0.727 ± 0.026 | 0.636 ± 0.072 | 0.798 ± 0.060 | 0.435 ± 0.033 |
| early_w10 | 0.804 ± 0.015 | 0.773 ± 0.086 | 0.522 ± 0.066 | 0.737 ± 0.007 | 0.667 ± 0.051 | 0.580 ± 0.030 |
| flows | 0.804 ± 0.026 | 0.401 ± 0.137 | 0.486 ± 0.072 | 0.789 ± 0.045 | 0.524 ± 0.017 | 0.632 ± 0.040 |

## Cross-dataset ROC-AUC per pair - lgbm

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.779 ± 0.002 | 0.529 ± 0.107 | 0.613 ± 0.030 | 0.833 ± 0.009 | 0.556 ± 0.013 | 0.832 ± 0.018 |
| early_w5 | 0.880 ± 0.008 | 0.893 ± 0.009 | 0.875 ± 0.007 | 0.554 ± 0.028 | 0.725 ± 0.034 | 0.463 ± 0.026 |
| early_w10 | 0.881 ± 0.009 | 0.723 ± 0.072 | 0.678 ± 0.013 | 0.735 ± 0.005 | 0.617 ± 0.036 | 0.580 ± 0.014 |
| flows | 0.891 ± 0.014 | 0.437 ± 0.073 | 0.619 ± 0.033 | 0.783 ± 0.018 | 0.551 ± 0.014 | 0.530 ± 0.027 |

## E6 ablation - early_w1 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -volume | 0.004 ± 0.015 | 0.000 ± 0.000 | 4/10 | 0.596 |
| -timing | -0.000 ± 0.000 | 0.000 ± 0.000 | 4/10 | 0.379 |
| -proto | -0.001 ± 0.012 | 0.000 ± 0.000 | 5/10 | 0.902 |
| -flags | -0.037 ± 0.025 | -0.000 ± 0.000 | 1/10 | 0.00876 |
| -size | -0.049 ± 0.025 | -0.000 ± 0.000 | 1/10 | 0.00178 |
| -os_fingerprint | -0.051 ± 0.020 | -0.008 ± 0.000 | 0/10 | 0.000287 |
| -port | -0.082 ± 0.022 | -0.101 ± 0.000 | 0/10 | 1.53e-05 |

Per pair, removing os_fingerprint (early_w1):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.124 ± 0.002 |
| cic_ids2017 → iot_23 | -0.282 ± 0.109 |
| cse_cic_ids2018 → cic_ids2017 | -0.062 ± 0.036 |
| cse_cic_ids2018 → iot_23 | -0.281 ± 0.057 |
| iot_23 → cic_ids2017 | 0.074 ± 0.025 |
| iot_23 → cse_cic_ids2018 | 0.121 ± 0.015 |

## E7 domain adaptation - early_w1 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.086 ± 0.026 | 0/10 | -0.301 | +0.305 |
| drop_domain_predictive | -0.012 ± 0.023 | 5/10 | -0.224 | +0.416 |
| importance_weighting | -0.052 ± 0.022 | 0/10 | -0.227 | +0.019 |

## E6 ablation - early_w5 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -port | 0.033 ± 0.009 | -0.000 ± 0.000 | 10/10 | 2.11e-05 |
| -os_fingerprint | 0.027 ± 0.007 | -0.000 ± 0.000 | 10/10 | 1.04e-05 |
| -volume | 0.004 ± 0.008 | 0.000 ± 0.000 | 6/10 | 0.296 |
| -proto | 0.001 ± 0.007 | 0.000 ± 0.000 | 5/10 | 0.67 |
| -flags | -0.008 ± 0.010 | -0.000 ± 0.000 | 4/10 | 0.128 |
| -size | -0.043 ± 0.014 | 0.000 ± 0.000 | 0/10 | 8.54e-05 |
| -timing | -0.082 ± 0.011 | -0.003 ± 0.000 | 0/10 | 3.62e-08 |

Per pair, removing os_fingerprint (early_w5):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | -0.000 ± 0.009 |
| cic_ids2017 → iot_23 | 0.037 ± 0.008 |
| cse_cic_ids2018 → cic_ids2017 | -0.005 ± 0.009 |
| cse_cic_ids2018 → iot_23 | 0.117 ± 0.030 |
| iot_23 → cic_ids2017 | 0.044 ± 0.029 |
| iot_23 → cse_cic_ids2018 | -0.030 ± 0.022 |

## E7 domain adaptation - early_w5 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.108 ± 0.015 | 0/10 | -0.305 | +0.243 |
| drop_domain_predictive | -0.009 ± 0.008 | 2/10 | -0.256 | +0.320 |
| importance_weighting | -0.009 ± 0.008 | 3/10 | -0.037 | +0.030 |

## E6 ablation - early_w10 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.061 ± 0.012 | -0.001 ± 0.000 | 10/10 | 7.81e-07 |
| -flags | 0.037 ± 0.014 | -0.000 ± 0.000 | 10/10 | 0.000191 |
| -port | 0.017 ± 0.019 | -0.000 ± 0.000 | 7/10 | 0.063 |
| -proto | 0.000 ± 0.012 | -0.000 ± 0.000 | 5/10 | 0.948 |
| -size | -0.006 ± 0.016 | -0.002 ± 0.000 | 3/10 | 0.4 |
| -volume | -0.010 ± 0.012 | -0.000 ± 0.000 | 3/10 | 0.0912 |
| -timing | -0.120 ± 0.019 | -0.001 ± 0.000 | 0/10 | 1.68e-07 |

Per pair, removing os_fingerprint (early_w10):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | -0.010 ± 0.008 |
| cic_ids2017 → iot_23 | 0.062 ± 0.078 |
| cse_cic_ids2018 → cic_ids2017 | 0.035 ± 0.018 |
| cse_cic_ids2018 → iot_23 | 0.144 ± 0.010 |
| iot_23 → cic_ids2017 | 0.099 ± 0.029 |
| iot_23 → cse_cic_ids2018 | 0.039 ± 0.022 |

## E7 domain adaptation - early_w10 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.011 ± 0.017 | 7/10 | -0.319 | +0.171 |
| drop_domain_predictive | 0.022 ± 0.016 | 9/10 | -0.171 | +0.192 |
| importance_weighting | 0.001 ± 0.008 | 6/10 | -0.044 | +0.030 |

## E6 ablation - flows (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -size | 0.087 ± 0.017 | 0.000 ± 0.000 | 10/10 | 7.91e-07 |
| -direction | 0.014 ± 0.017 | -0.000 ± 0.000 | 8/10 | 0.082 |
| -port | 0.010 ± 0.013 | -0.000 ± 0.000 | 7/10 | 0.117 |
| -proto | 0.003 ± 0.010 | -0.000 ± 0.000 | 4/10 | 0.494 |
| -volume | -0.003 ± 0.012 | 0.000 ± 0.000 | 5/10 | 0.582 |
| -os_fingerprint | -0.005 ± 0.014 | -0.000 ± 0.000 | 5/10 | 0.42 |
| -timing | -0.041 ± 0.012 | -0.001 ± 0.000 | 0/10 | 2.35e-05 |

Per pair, removing os_fingerprint (flows):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.039 ± 0.008 |
| cic_ids2017 → iot_23 | -0.090 ± 0.056 |
| cse_cic_ids2018 → cic_ids2017 | -0.011 ± 0.015 |
| cse_cic_ids2018 → iot_23 | -0.036 ± 0.035 |
| iot_23 → cic_ids2017 | 0.031 ± 0.014 |
| iot_23 → cse_cic_ids2018 | 0.036 ± 0.026 |

## E7 domain adaptation - flows (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.062 ± 0.014 | 10/10 | -0.452 | +0.439 |
| drop_domain_predictive | 0.129 ± 0.016 | 10/10 | -0.046 | +0.394 |
| importance_weighting | 0.006 ± 0.014 | 7/10 | -0.032 | +0.062 |

## early_w5 minus early_w10 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | 0.002 ± 0.000 | 3.41e-09 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.002 ± 0.026 | 0.841 | 10 |
| kernel: cic_ids2017 → iot_23 | 0.061 ± 0.094 | 0.175 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.205 ± 0.058 | 2.28e-05 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.001 ± 0.000 | 0.0018 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | -0.101 ± 0.072 | 0.0113 | 10 |
| kernel: iot_23 → cic_ids2017 | 0.131 ± 0.023 | 4.07e-07 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | -0.145 ± 0.031 | 2.41e-06 | 10 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 2.14e-05 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | 0.000 ± 0.000 | 1.31e-10 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.002 ± 0.011 | 0.731 | 10 |
| lgbm: cic_ids2017 → iot_23 | 0.170 ± 0.076 | 0.000712 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.197 ± 0.011 | 1.94e-11 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.000152 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.182 ± 0.029 | 1.79e-07 | 10 |
| lgbm: iot_23 → cic_ids2017 | 0.108 ± 0.035 | 6.14e-05 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | -0.118 ± 0.026 | 2.52e-06 | 10 |
| lgbm: iot_23 → iot_23 | 0.000 ± 0.000 | 1.09e-05 | 10 |
| kernel: mean of cross pairs | 0.025 ± 0.021 |  | 10 |
| lgbm: mean of cross pairs | 0.029 ± 0.012 |  | 10 |

## early_w1 minus early_w5 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.094 ± 0.000 | 1.1e-24 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.005 ± 0.022 | 0.59 | 10 |
| kernel: cic_ids2017 → iot_23 | -0.181 ± 0.051 | 2.05e-05 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | -0.219 ± 0.019 | 6.97e-10 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | -0.003 ± 0.000 | 3.19e-08 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | 0.161 ± 0.079 | 0.00126 | 10 |
| kernel: iot_23 → cic_ids2017 | -0.104 ± 0.032 | 4.21e-05 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | 0.368 ± 0.035 | 2.01e-09 | 10 |
| kernel: iot_23 → iot_23 | -0.015 ± 0.000 | 4.01e-21 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.093 ± 0.000 | 5.28e-25 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.100 ± 0.008 | 3.39e-10 | 10 |
| lgbm: cic_ids2017 → iot_23 | -0.363 ± 0.104 | 2.5e-05 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | -0.262 ± 0.028 | 6.01e-09 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | -0.003 ± 0.000 | 1.14e-33 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | 0.280 ± 0.029 | 4.82e-09 | 10 |
| lgbm: iot_23 → cic_ids2017 | -0.169 ± 0.036 | 2.12e-06 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.369 ± 0.031 | 6.77e-10 | 10 |
| lgbm: iot_23 → iot_23 | -0.014 ± 0.000 | 2.84e-23 | 10 |
| kernel: mean of cross pairs | 0.003 ± 0.018 |  | 10 |
| lgbm: mean of cross pairs | -0.041 ± 0.022 |  | 10 |

## early_w10 minus flows (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.001 ± 0.001 | 0.0219 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.000 ± 0.029 | 0.985 | 10 |
| kernel: cic_ids2017 → iot_23 | 0.372 ± 0.175 | 0.000975 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.036 ± 0.096 | 0.419 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.001 ± 0.001 | 0.00159 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | -0.052 ± 0.047 | 0.0324 | 10 |
| kernel: iot_23 → cic_ids2017 | 0.143 ± 0.053 | 0.000188 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | -0.052 ± 0.048 | 0.0363 | 10 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 0.589 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.000 ± 0.000 | 2.11e-08 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.009 ± 0.019 | 0.312 | 10 |
| lgbm: cic_ids2017 → iot_23 | 0.286 ± 0.123 | 0.000524 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.059 ± 0.030 | 0.00186 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 5.15e-05 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.047 ± 0.019 | 0.000288 | 10 |
| lgbm: iot_23 → cic_ids2017 | 0.066 ± 0.037 | 0.00304 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.051 ± 0.030 | 0.00399 | 10 |
| lgbm: iot_23 → iot_23 | -0.000 ± 0.000 | 2.11e-09 | 10 |
| kernel: mean of cross pairs | 0.074 ± 0.047 |  | 10 |
| lgbm: mean of cross pairs | 0.067 ± 0.024 |  | 10 |
