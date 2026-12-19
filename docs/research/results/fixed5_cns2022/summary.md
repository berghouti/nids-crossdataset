# Cross-dataset summary (95% t-intervals over seeds)

## Overview

|  | cross ROC-AUC | in-domain ROC-AUC | seeds |
|---|---|---|---|
| early_w1 / kernel | 0.660 ± 0.012 | 0.963 ± 0.000 | 10 |
| early_w1 / lgbm | 0.639 ± 0.027 | 0.963 ± 0.000 | 10 |
| early_w5 / kernel | 0.744 ± 0.013 | 0.999 ± 0.000 | 10 |
| early_w5 / lgbm | 0.765 ± 0.008 | 0.999 ± 0.000 | 10 |
| early_w10 / kernel | 0.739 ± 0.019 | 0.999 ± 0.000 | 10 |
| early_w10 / lgbm | 0.746 ± 0.014 | 0.999 ± 0.000 | 10 |
| flows / kernel | 0.599 ± 0.032 | 0.999 ± 0.000 | 10 |
| flows / lgbm | 0.637 ± 0.014 | 0.999 ± 0.000 | 10 |

## Cross-dataset ROC-AUC per pair - kernel

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.746 ± 0.014 | 0.653 ± 0.049 | 0.631 ± 0.017 | 0.518 ± 0.033 | 0.694 ± 0.045 | 0.716 ± 0.042 |
| early_w5 | 0.734 ± 0.020 | 0.834 ± 0.026 | 0.852 ± 0.015 | 0.861 ± 0.013 | 0.798 ± 0.060 | 0.384 ± 0.037 |
| early_w10 | 0.748 ± 0.016 | 0.773 ± 0.086 | 0.753 ± 0.057 | 0.917 ± 0.008 | 0.667 ± 0.051 | 0.578 ± 0.029 |
| flows | 0.784 ± 0.027 | 0.401 ± 0.137 | 0.723 ± 0.006 | 0.639 ± 0.096 | 0.524 ± 0.017 | 0.520 ± 0.044 |

## Cross-dataset ROC-AUC per pair - lgbm

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.709 ± 0.001 | 0.529 ± 0.107 | 0.756 ± 0.026 | 0.535 ± 0.067 | 0.556 ± 0.013 | 0.750 ± 0.036 |
| early_w5 | 0.826 ± 0.012 | 0.893 ± 0.009 | 0.862 ± 0.004 | 0.875 ± 0.013 | 0.725 ± 0.034 | 0.412 ± 0.023 |
| early_w10 | 0.855 ± 0.012 | 0.723 ± 0.072 | 0.814 ± 0.013 | 0.911 ± 0.009 | 0.617 ± 0.036 | 0.557 ± 0.013 |
| flows | 0.855 ± 0.018 | 0.437 ± 0.073 | 0.770 ± 0.011 | 0.798 ± 0.011 | 0.551 ± 0.014 | 0.410 ± 0.031 |

## E6 ablation - early_w1 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.013 ± 0.032 | -0.011 ± 0.000 | 6/10 | 0.391 |
| -volume | 0.012 ± 0.023 | 0.000 ± 0.000 | 7/10 | 0.247 |
| -proto | 0.004 ± 0.017 | 0.000 ± 0.000 | 6/10 | 0.609 |
| -timing | -0.000 ± 0.000 | 0.000 ± 0.000 | 4/10 | 0.436 |
| -size | -0.025 ± 0.028 | -0.000 ± 0.000 | 2/10 | 0.0702 |
| -port | -0.027 ± 0.028 | -0.108 ± 0.000 | 4/10 | 0.0573 |
| -flags | -0.042 ± 0.026 | -0.000 ± 0.000 | 0/10 | 0.00541 |

Per pair, removing os_fingerprint (early_w1):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.208 ± 0.001 |
| cic_ids2017 → iot_23 | -0.282 ± 0.109 |
| cse_cic_ids2018 → cic_ids2017 | -0.009 ± 0.029 |
| cse_cic_ids2018 → iot_23 | -0.109 ± 0.079 |
| iot_23 → cic_ids2017 | 0.074 ± 0.025 |
| iot_23 → cse_cic_ids2018 | 0.193 ± 0.029 |

## E7 domain adaptation - early_w1 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.111 ± 0.027 | 0/10 | -0.298 | +0.305 |
| drop_domain_predictive | 0.048 ± 0.036 | 8/10 | -0.236 | +0.416 |
| importance_weighting | -0.027 ± 0.031 | 3/10 | -0.228 | +0.208 |

## E6 ablation - early_w5 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -volume | 0.006 ± 0.008 | 0.000 ± 0.000 | 5/10 | 0.138 |
| -proto | -0.002 ± 0.006 | 0.000 ± 0.000 | 4/10 | 0.487 |
| -flags | -0.017 ± 0.010 | -0.000 ± 0.000 | 1/10 | 0.00334 |
| -port | -0.018 ± 0.008 | -0.000 ± 0.000 | 0/10 | 0.000732 |
| -os_fingerprint | -0.027 ± 0.009 | -0.000 ± 0.000 | 0/10 | 8.69e-05 |
| -size | -0.082 ± 0.015 | 0.000 ± 0.000 | 0/10 | 7.16e-07 |
| -timing | -0.113 ± 0.011 | -0.003 ± 0.000 | 0/10 | 1.65e-09 |

Per pair, removing os_fingerprint (early_w5):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | -0.003 ± 0.013 |
| cic_ids2017 → iot_23 | 0.037 ± 0.008 |
| cse_cic_ids2018 → cic_ids2017 | 0.037 ± 0.005 |
| cse_cic_ids2018 → iot_23 | -0.248 ± 0.045 |
| iot_23 → cic_ids2017 | 0.044 ± 0.029 |
| iot_23 → cse_cic_ids2018 | -0.030 ± 0.019 |

## E7 domain adaptation - early_w5 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.126 ± 0.022 | 0/10 | -0.271 | -0.021 |
| drop_domain_predictive | -0.063 ± 0.009 | 0/10 | -0.256 | +0.027 |
| importance_weighting | -0.007 ± 0.006 | 2/10 | -0.046 | +0.030 |

## E6 ablation - early_w10 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -flags | 0.011 ± 0.012 | -0.000 ± 0.000 | 7/10 | 0.0633 |
| -proto | 0.002 ± 0.013 | -0.000 ± 0.000 | 5/10 | 0.754 |
| -os_fingerprint | -0.003 ± 0.015 | -0.001 ± 0.000 | 4/10 | 0.632 |
| -size | -0.010 ± 0.016 | -0.002 ± 0.000 | 2/10 | 0.215 |
| -volume | -0.014 ± 0.013 | -0.000 ± 0.000 | 3/10 | 0.0398 |
| -port | -0.022 ± 0.019 | -0.000 ± 0.000 | 2/10 | 0.0281 |
| -timing | -0.142 ± 0.017 | -0.001 ± 0.000 | 0/10 | 1.77e-08 |

Per pair, removing os_fingerprint (early_w10):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | -0.018 ± 0.012 |
| cic_ids2017 → iot_23 | 0.062 ± 0.078 |
| cse_cic_ids2018 → cic_ids2017 | 0.014 ± 0.017 |
| cse_cic_ids2018 → iot_23 | -0.240 ± 0.051 |
| iot_23 → cic_ids2017 | 0.099 ± 0.029 |
| iot_23 → cse_cic_ids2018 | 0.064 ± 0.021 |

## E7 domain adaptation - early_w10 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.032 ± 0.017 | 1/10 | -0.283 | +0.191 |
| drop_domain_predictive | -0.047 ± 0.017 | 0/10 | -0.182 | +0.159 |
| importance_weighting | -0.011 ± 0.006 | 0/10 | -0.077 | +0.012 |

## E6 ablation - flows (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -size | 0.083 ± 0.015 | 0.000 ± 0.000 | 10/10 | 5.26e-07 |
| -os_fingerprint | 0.014 ± 0.012 | -0.000 ± 0.000 | 7/10 | 0.0226 |
| -volume | 0.012 ± 0.010 | 0.000 ± 0.000 | 7/10 | 0.0331 |
| -proto | 0.007 ± 0.010 | -0.000 ± 0.000 | 6/10 | 0.16 |
| -port | 0.002 ± 0.013 | -0.000 ± 0.000 | 5/10 | 0.772 |
| -direction | -0.000 ± 0.017 | -0.000 ± 0.000 | 5/10 | 0.952 |
| -timing | -0.021 ± 0.015 | -0.001 ± 0.000 | 2/10 | 0.0111 |

Per pair, removing os_fingerprint (flows):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.059 ± 0.011 |
| cic_ids2017 → iot_23 | -0.090 ± 0.056 |
| cse_cic_ids2018 → cic_ids2017 | 0.013 ± 0.010 |
| cse_cic_ids2018 → iot_23 | -0.023 ± 0.012 |
| iot_23 → cic_ids2017 | 0.031 ± 0.014 |
| iot_23 → cse_cic_ids2018 | 0.097 ± 0.024 |

## E7 domain adaptation - flows (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.075 ± 0.016 | 10/10 | -0.441 | +0.439 |
| drop_domain_predictive | 0.079 ± 0.020 | 10/10 | -0.046 | +0.394 |
| importance_weighting | -0.013 ± 0.012 | 3/10 | -0.072 | +0.028 |

## early_w5 minus early_w10 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | 0.002 ± 0.000 | 3.41e-09 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.014 ± 0.030 | 0.319 | 10 |
| kernel: cic_ids2017 → iot_23 | 0.061 ± 0.094 | 0.176 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.100 ± 0.066 | 0.00771 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.0516 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | -0.056 ± 0.017 | 3.35e-05 | 10 |
| kernel: iot_23 → cic_ids2017 | 0.131 ± 0.023 | 4.07e-07 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | -0.194 ± 0.023 | 1.39e-08 | 10 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 2.14e-05 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | 0.000 ± 0.000 | 1.31e-10 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.028 ± 0.015 | 0.0024 | 10 |
| lgbm: cic_ids2017 → iot_23 | 0.170 ± 0.076 | 0.000712 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.049 ± 0.012 | 6.28e-06 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.0427 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.036 ± 0.010 | 1.7e-05 | 10 |
| lgbm: iot_23 → cic_ids2017 | 0.108 ± 0.035 | 6.14e-05 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | -0.145 ± 0.025 | 3.7e-07 | 10 |
| lgbm: iot_23 → iot_23 | 0.000 ± 0.000 | 1.09e-05 | 10 |
| kernel: mean of cross pairs | 0.005 ± 0.014 |  | 10 |
| lgbm: mean of cross pairs | 0.019 ± 0.014 |  | 10 |

## early_w1 minus early_w5 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.094 ± 0.000 | 1.1e-24 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.012 ± 0.026 | 0.311 | 10 |
| kernel: cic_ids2017 → iot_23 | -0.181 ± 0.051 | 2.05e-05 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | -0.221 ± 0.020 | 1.01e-09 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | -0.001 ± 0.000 | 1.06e-10 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | -0.342 ± 0.040 | 1.26e-08 | 10 |
| kernel: iot_23 → cic_ids2017 | -0.104 ± 0.032 | 4.21e-05 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | 0.332 ± 0.051 | 1.42e-07 | 10 |
| kernel: iot_23 → iot_23 | -0.015 ± 0.000 | 4.01e-21 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.093 ± 0.000 | 5.28e-25 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.117 ± 0.012 | 2.82e-09 | 10 |
| lgbm: cic_ids2017 → iot_23 | -0.363 ± 0.104 | 2.5e-05 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | -0.106 ± 0.027 | 1.1e-05 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | -0.001 ± 0.000 | 1.73e-21 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.340 ± 0.063 | 7.02e-07 | 10 |
| lgbm: iot_23 → cic_ids2017 | -0.169 ± 0.036 | 2.13e-06 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.338 ± 0.039 | 1.2e-08 | 10 |
| lgbm: iot_23 → iot_23 | -0.014 ± 0.000 | 2.84e-23 | 10 |
| kernel: mean of cross pairs | -0.084 ± 0.012 |  | 10 |
| lgbm: mean of cross pairs | -0.126 ± 0.031 |  | 10 |

## early_w10 minus flows (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.001 ± 0.001 | 0.0219 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.036 ± 0.027 | 0.0158 | 10 |
| kernel: cic_ids2017 → iot_23 | 0.372 ± 0.175 | 0.000975 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.029 ± 0.060 | 0.304 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.568 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | 0.277 ± 0.091 | 6.89e-05 | 10 |
| kernel: iot_23 → cic_ids2017 | 0.143 ± 0.053 | 0.000188 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | 0.058 ± 0.049 | 0.0261 | 10 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 0.589 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.000 ± 0.000 | 2.11e-08 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.000 ± 0.026 | 0.995 | 10 |
| lgbm: cic_ids2017 → iot_23 | 0.286 ± 0.123 | 0.000524 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.044 ± 0.018 | 0.000469 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | -0.000 ± 0.000 | 1.17e-05 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | 0.113 ± 0.014 | 2.1e-08 | 10 |
| lgbm: iot_23 → cic_ids2017 | 0.066 ± 0.037 | 0.00304 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.146 ± 0.034 | 4.86e-06 | 10 |
| lgbm: iot_23 → iot_23 | -0.000 ± 0.000 | 2.11e-09 | 10 |
| kernel: mean of cross pairs | 0.141 ± 0.044 |  | 10 |
| lgbm: mean of cross pairs | 0.109 ± 0.025 |  | 10 |
