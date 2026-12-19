# Cross-dataset summary (95% t-intervals over seeds)

## Overview

|  | cross ROC-AUC | in-domain ROC-AUC | seeds |
|---|---|---|---|
| early_w1 / kernel | 0.640 ± 0.014 | 0.962 ± 0.000 | 10 |
| early_w1 / lgbm | 0.661 ± 0.009 | 0.962 ± 0.000 | 10 |
| early_w5 / kernel | 0.707 ± 0.021 | 0.996 ± 0.000 | 10 |
| early_w5 / lgbm | 0.723 ± 0.006 | 0.996 ± 0.000 | 10 |
| early_w10 / kernel | 0.632 ± 0.013 | 0.995 ± 0.000 | 10 |
| early_w10 / lgbm | 0.645 ± 0.009 | 0.995 ± 0.000 | 10 |
| flows / kernel | 0.584 ± 0.022 | 0.992 ± 0.002 | 10 |
| flows / lgbm | 0.605 ± 0.009 | 0.997 ± 0.000 | 10 |

## Cross-dataset ROC-AUC per pair - kernel

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.787 ± 0.036 | 0.245 ± 0.012 | 0.509 ± 0.018 | 0.797 ± 0.018 | 0.700 ± 0.045 | 0.803 ± 0.018 |
| early_w5 | 0.782 ± 0.018 | 0.863 ± 0.019 | 0.732 ± 0.025 | 0.636 ± 0.072 | 0.796 ± 0.060 | 0.435 ± 0.033 |
| early_w10 | 0.832 ± 0.029 | 0.456 ± 0.072 | 0.524 ± 0.065 | 0.737 ± 0.007 | 0.664 ± 0.051 | 0.580 ± 0.030 |
| flows | 0.823 ± 0.056 | 0.251 ± 0.053 | 0.486 ± 0.072 | 0.789 ± 0.045 | 0.525 ± 0.017 | 0.632 ± 0.040 |

## Cross-dataset ROC-AUC per pair - lgbm

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.775 ± 0.006 | 0.351 ± 0.028 | 0.614 ± 0.030 | 0.833 ± 0.009 | 0.562 ± 0.013 | 0.832 ± 0.018 |
| early_w5 | 0.817 ± 0.008 | 0.908 ± 0.005 | 0.873 ± 0.007 | 0.554 ± 0.028 | 0.726 ± 0.034 | 0.463 ± 0.026 |
| early_w10 | 0.829 ± 0.014 | 0.432 ± 0.024 | 0.676 ± 0.013 | 0.735 ± 0.005 | 0.618 ± 0.035 | 0.580 ± 0.014 |
| flows | 0.873 ± 0.024 | 0.274 ± 0.037 | 0.618 ± 0.033 | 0.783 ± 0.018 | 0.554 ± 0.014 | 0.530 ± 0.027 |

## E6 ablation - early_w1 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -port | 0.035 ± 0.013 | -0.099 ± 0.000 | 10/10 | 0.000159 |
| -volume | 0.006 ± 0.008 | 0.000 ± 0.000 | 6/10 | 0.124 |
| -timing | -0.000 ± 0.000 | 0.000 ± 0.000 | 4/10 | 0.321 |
| -proto | -0.004 ± 0.011 | 0.000 ± 0.000 | 6/10 | 0.425 |
| -flags | -0.007 ± 0.012 | -0.000 ± 0.000 | 4/10 | 0.21 |
| -os_fingerprint | -0.015 ± 0.008 | -0.008 ± 0.000 | 2/10 | 0.00209 |
| -size | -0.025 ± 0.015 | -0.000 ± 0.000 | 1/10 | 0.00472 |

Per pair, removing os_fingerprint (early_w1):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.130 ± 0.006 |
| cic_ids2017 → iot_23 | -0.071 ± 0.036 |
| cse_cic_ids2018 → cic_ids2017 | -0.062 ± 0.036 |
| cse_cic_ids2018 → iot_23 | -0.281 ± 0.057 |
| iot_23 → cic_ids2017 | 0.074 ± 0.024 |
| iot_23 → cse_cic_ids2018 | 0.121 ± 0.015 |

## E7 domain adaptation - early_w1 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.055 ± 0.019 | 0/10 | -0.295 | +0.486 |
| drop_domain_predictive | 0.004 ± 0.019 | 6/10 | -0.230 | +0.533 |
| importance_weighting | -0.051 ± 0.014 | 0/10 | -0.191 | +0.031 |

## E6 ablation - early_w5 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.032 ± 0.008 | -0.000 ± 0.000 | 10/10 | 5.51e-06 |
| -port | 0.026 ± 0.011 | -0.001 ± 0.000 | 10/10 | 0.00037 |
| -volume | 0.002 ± 0.009 | -0.000 ± 0.000 | 5/10 | 0.591 |
| -proto | 0.001 ± 0.007 | 0.000 ± 0.000 | 5/10 | 0.784 |
| -flags | -0.017 ± 0.011 | 0.000 ± 0.000 | 1/10 | 0.00588 |
| -size | -0.057 ± 0.012 | 0.000 ± 0.000 | 0/10 | 2e-06 |
| -timing | -0.097 ± 0.012 | -0.003 ± 0.000 | 0/10 | 2.41e-08 |

Per pair, removing os_fingerprint (early_w5):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.054 ± 0.009 |
| cic_ids2017 → iot_23 | 0.023 ± 0.004 |
| cse_cic_ids2018 → cic_ids2017 | -0.008 ± 0.009 |
| cse_cic_ids2018 → iot_23 | 0.117 ± 0.030 |
| iot_23 → cic_ids2017 | 0.039 ± 0.028 |
| iot_23 → cse_cic_ids2018 | -0.030 ± 0.022 |

## E7 domain adaptation - early_w5 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.128 ± 0.012 | 0/10 | -0.318 | +0.243 |
| drop_domain_predictive | -0.006 ± 0.008 | 3/10 | -0.252 | +0.320 |
| importance_weighting | -0.016 ± 0.009 | 1/10 | -0.048 | +0.009 |

## E6 ablation - early_w10 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.088 ± 0.007 | -0.001 ± 0.000 | 10/10 | 3.5e-10 |
| -flags | 0.042 ± 0.009 | 0.000 ± 0.000 | 10/10 | 2.06e-06 |
| -port | 0.025 ± 0.017 | -0.001 ± 0.000 | 9/10 | 0.00865 |
| -size | 0.019 ± 0.009 | -0.001 ± 0.000 | 10/10 | 0.000808 |
| -volume | 0.008 ± 0.009 | 0.000 ± 0.000 | 9/10 | 0.0757 |
| -proto | -0.002 ± 0.007 | 0.000 ± 0.000 | 4/10 | 0.5 |
| -timing | -0.072 ± 0.014 | -0.001 ± 0.000 | 0/10 | 7.38e-07 |

Per pair, removing os_fingerprint (early_w10):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.046 ± 0.018 |
| cic_ids2017 → iot_23 | 0.173 ± 0.025 |
| cse_cic_ids2018 → cic_ids2017 | 0.031 ± 0.018 |
| cse_cic_ids2018 → iot_23 | 0.144 ± 0.010 |
| iot_23 → cic_ids2017 | 0.097 ± 0.029 |
| iot_23 → cse_cic_ids2018 | 0.039 ± 0.022 |

## E7 domain adaptation - early_w10 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.057 ± 0.017 | 10/10 | -0.263 | +0.393 |
| drop_domain_predictive | 0.068 ± 0.009 | 10/10 | -0.171 | +0.388 |
| importance_weighting | -0.023 ± 0.012 | 1/10 | -0.071 | +0.009 |

## E6 ablation - flows (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -size | 0.079 ± 0.017 | -0.000 ± 0.000 | 10/10 | 2.72e-06 |
| -direction | 0.042 ± 0.013 | -0.000 ± 0.000 | 10/10 | 3.98e-05 |
| -port | 0.019 ± 0.011 | -0.001 ± 0.000 | 9/10 | 0.00416 |
| -os_fingerprint | 0.013 ± 0.012 | -0.000 ± 0.000 | 8/10 | 0.0333 |
| -proto | 0.004 ± 0.007 | -0.000 ± 0.000 | 6/10 | 0.272 |
| -volume | -0.001 ± 0.007 | -0.000 ± 0.000 | 5/10 | 0.872 |
| -timing | -0.014 ± 0.012 | -0.002 ± 0.000 | 3/10 | 0.0319 |

Per pair, removing os_fingerprint (flows):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.052 ± 0.018 |
| cic_ids2017 → iot_23 | 0.012 ± 0.061 |
| cse_cic_ids2018 → cic_ids2017 | -0.013 ± 0.015 |
| cse_cic_ids2018 → iot_23 | -0.036 ± 0.035 |
| iot_23 → cic_ids2017 | 0.029 ± 0.014 |
| iot_23 → cse_cic_ids2018 | 0.036 ± 0.026 |

## E7 domain adaptation - flows (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.112 ± 0.018 | 10/10 | -0.289 | +0.592 |
| drop_domain_predictive | 0.157 ± 0.011 | 10/10 | -0.046 | +0.573 |
| importance_weighting | 0.003 ± 0.011 | 7/10 | -0.030 | +0.045 |

## early_w5 minus early_w10 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | 0.004 ± 0.001 | 1.93e-05 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.049 ± 0.034 | 0.00977 | 10 |
| kernel: cic_ids2017 → iot_23 | 0.407 ± 0.076 | 7.24e-07 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.208 ± 0.058 | 1.83e-05 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.001 ± 0.000 | 0.0018 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | -0.101 ± 0.072 | 0.0113 | 10 |
| kernel: iot_23 → cic_ids2017 | 0.132 ± 0.023 | 3.96e-07 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | -0.145 ± 0.031 | 2.41e-06 | 10 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 2.14e-05 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | 0.004 ± 0.000 | 5.38e-09 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.012 ± 0.013 | 0.0744 | 10 |
| lgbm: cic_ids2017 → iot_23 | 0.476 ± 0.025 | 9.28e-12 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.197 ± 0.011 | 2.25e-11 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.000152 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.182 ± 0.029 | 1.79e-07 | 10 |
| lgbm: iot_23 → cic_ids2017 | 0.109 ± 0.034 | 4.74e-05 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | -0.117 ± 0.025 | 2.45e-06 | 10 |
| lgbm: iot_23 → iot_23 | 0.000 ± 0.000 | 1.09e-05 | 10 |
| kernel: mean of cross pairs | 0.075 ± 0.021 |  | 10 |
| lgbm: mean of cross pairs | 0.078 ± 0.009 |  | 10 |

## early_w1 minus early_w5 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.086 ± 0.000 | 1.27e-20 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.005 ± 0.046 | 0.815 | 10 |
| kernel: cic_ids2017 → iot_23 | -0.618 ± 0.018 | 6.06e-14 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | -0.223 ± 0.016 | 2.04e-10 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | -0.003 ± 0.000 | 3.19e-08 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | 0.161 ± 0.079 | 0.00126 | 10 |
| kernel: iot_23 → cic_ids2017 | -0.096 ± 0.032 | 7.31e-05 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | 0.368 ± 0.035 | 2.01e-09 | 10 |
| kernel: iot_23 → iot_23 | -0.015 ± 0.000 | 4.01e-21 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.086 ± 0.000 | 3.77e-22 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.041 ± 0.009 | 1.75e-06 | 10 |
| lgbm: cic_ids2017 → iot_23 | -0.557 ± 0.026 | 3.25e-12 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | -0.259 ± 0.028 | 5.82e-09 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | -0.003 ± 0.000 | 1.14e-33 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | 0.280 ± 0.029 | 4.82e-09 | 10 |
| lgbm: iot_23 → cic_ids2017 | -0.164 ± 0.035 | 2.27e-06 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.369 ± 0.031 | 6.86e-10 | 10 |
| lgbm: iot_23 → iot_23 | -0.014 ± 0.000 | 2.84e-23 | 10 |
| kernel: mean of cross pairs | -0.067 ± 0.024 |  | 10 |
| lgbm: mean of cross pairs | -0.062 ± 0.008 |  | 10 |

## early_w10 minus flows (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | 0.008 ± 0.008 | 0.0386 | 10 |
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.009 ± 0.077 | 0.797 | 10 |
| kernel: cic_ids2017 → iot_23 | 0.204 ± 0.088 | 0.000534 | 10 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.038 ± 0.095 | 0.389 | 10 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.001 ± 0.001 | 0.00159 | 10 |
| kernel: cse_cic_ids2018 → iot_23 | -0.052 ± 0.047 | 0.0324 | 10 |
| kernel: iot_23 → cic_ids2017 | 0.140 ± 0.053 | 0.0002 | 10 |
| kernel: iot_23 → cse_cic_ids2018 | -0.052 ± 0.048 | 0.0363 | 10 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 0.589 | 10 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.005 ± 0.000 | 5.48e-10 | 10 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.044 ± 0.020 | 0.000799 | 10 |
| lgbm: cic_ids2017 → iot_23 | 0.158 ± 0.036 | 3.8e-06 | 10 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.058 ± 0.030 | 0.00194 | 10 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 5.15e-05 | 10 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.047 ± 0.019 | 0.000288 | 10 |
| lgbm: iot_23 → cic_ids2017 | 0.063 ± 0.037 | 0.00374 | 10 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.051 ± 0.030 | 0.00396 | 10 |
| lgbm: iot_23 → iot_23 | -0.000 ± 0.000 | 2.11e-09 | 10 |
| kernel: mean of cross pairs | 0.048 ± 0.028 |  | 10 |
| lgbm: mean of cross pairs | 0.040 ± 0.010 |  | 10 |
