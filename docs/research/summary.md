# Cross-dataset summary (95% t-intervals over seeds)

## Overview

|  | cross ROC-AUC | in-domain ROC-AUC | seeds |
|---|---|---|---|
| early_w1 / kernel | 0.616 ± 0.012 | 0.980 ± 0.000 | 5 |
| early_w1 / lgbm | 0.546 ± 0.018 | 0.980 ± 0.000 | 5 |
| early_w5 / kernel | 0.668 ± 0.030 | 0.997 ± 0.000 | 10 |
| early_w5 / lgbm | 0.624 ± 0.014 | 0.997 ± 0.000 | 10 |
| early_w5_noos / kernel | 0.724 ± 0.054 | 0.994 ± 0.003 | 5 |
| early_w5_noos / lgbm | 0.691 ± 0.020 | 0.997 ± 0.000 | 5 |
| early_w10 / kernel | 0.667 ± 0.013 | 0.975 ± 0.005 | 5 |
| early_w10 / lgbm | 0.681 ± 0.008 | 0.979 ± 0.000 | 5 |
| flows / kernel | 0.526 ± 0.058 | 0.993 ± 0.001 | 5 |
| flows / lgbm | 0.631 ± 0.019 | 0.994 ± 0.000 | 5 |

## Cross-dataset ROC-AUC per pair - kernel

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.846 ± 0.015 | 0.147 ± 0.010 | 0.477 ± 0.100 | 0.785 ± 0.045 | 0.768 ± 0.039 | 0.674 ± 0.047 |
| early_w5 | 0.865 ± 0.022 | 0.584 ± 0.072 | 0.783 ± 0.044 | 0.598 ± 0.090 | 0.594 ± 0.039 | 0.586 ± 0.076 |
| early_w5_noos | 0.859 ± 0.050 | 0.941 ± 0.002 | 0.757 ± 0.035 | 0.573 ± 0.050 | 0.525 ± 0.100 | 0.687 ± 0.154 |
| early_w10 | 0.772 ± 0.016 | 0.812 ± 0.029 | 0.512 ± 0.040 | 0.729 ± 0.011 | 0.593 ± 0.072 | 0.580 ± 0.067 |
| flows | 0.878 ± 0.113 | 0.215 ± 0.065 | 0.493 ± 0.213 | 0.210 ± 0.112 | 0.622 ± 0.017 | 0.739 ± 0.026 |

## Cross-dataset ROC-AUC per pair - lgbm

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.849 ± 0.017 | 0.142 ± 0.049 | 0.720 ± 0.072 | 0.079 ± 0.015 | 0.768 ± 0.023 | 0.720 ± 0.005 |
| early_w5 | 0.881 ± 0.007 | 0.504 ± 0.073 | 0.876 ± 0.009 | 0.375 ± 0.011 | 0.523 ± 0.022 | 0.585 ± 0.029 |
| early_w5_noos | 0.898 ± 0.010 | 0.936 ± 0.009 | 0.836 ± 0.011 | 0.440 ± 0.092 | 0.496 ± 0.038 | 0.541 ± 0.080 |
| early_w10 | 0.815 ± 0.035 | 0.668 ± 0.022 | 0.679 ± 0.018 | 0.739 ± 0.009 | 0.608 ± 0.031 | 0.579 ± 0.043 |
| flows | 0.901 ± 0.012 | 0.108 ± 0.006 | 0.895 ± 0.015 | 0.350 ± 0.114 | 0.758 ± 0.023 | 0.771 ± 0.044 |

## E6 ablation - early_w1 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.073 ± 0.017 | -0.004 ± 0.000 | 5/5 | 0.000302 |
| -port | 0.012 ± 0.017 | -0.053 ± 0.000 | 4/5 | 0.124 |
| -volume | 0.002 ± 0.010 | -0.000 ± 0.000 | 4/5 | 0.606 |
| -timing | 0.000 ± 0.000 | 0.000 ± 0.000 | 1/5 | 0.374 |
| -flags | -0.007 ± 0.012 | 0.000 ± 0.000 | 1/5 | 0.188 |
| -proto | -0.007 ± 0.029 | 0.000 ± 0.000 | 2/5 | 0.521 |
| -size | -0.028 ± 0.034 | -0.000 ± 0.000 | 1/5 | 0.0872 |

Per pair, removing os_fingerprint (early_w1):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.090 ± 0.019 |
| cic_ids2017 → iot_23 | 0.005 ± 0.068 |
| cse_cic_ids2018 → cic_ids2017 | 0.063 ± 0.071 |
| cse_cic_ids2018 → iot_23 | 0.092 ± 0.043 |
| iot_23 → cic_ids2017 | 0.015 ± 0.016 |
| iot_23 → cse_cic_ids2018 | 0.175 ± 0.045 |

## E7 domain adaptation - early_w1 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.197 ± 0.016 | 5/5 | -0.223 | +0.596 |
| drop_domain_predictive | 0.042 ± 0.012 | 5/5 | -0.572 | +0.482 |
| importance_weighting | 0.066 ± 0.041 | 5/5 | -0.025 | +0.207 |

## E6 ablation - early_w5 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.063 ± 0.018 | -0.000 ± 0.000 | 10/10 | 2.87e-05 |
| -port | 0.017 ± 0.018 | -0.003 ± 0.000 | 6/10 | 0.0539 |
| -size | 0.012 ± 0.017 | 0.000 ± 0.000 | 5/10 | 0.138 |
| -flags | 0.010 ± 0.012 | 0.000 ± 0.000 | 8/10 | 0.0896 |
| -proto | 0.000 ± 0.024 | -0.000 ± 0.000 | 5/10 | 0.992 |
| -volume | -0.006 ± 0.012 | -0.000 ± 0.000 | 4/10 | 0.32 |
| -timing | -0.030 ± 0.022 | -0.043 ± 0.000 | 1/10 | 0.012 |

Per pair, removing os_fingerprint (early_w5):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.017 ± 0.007 |
| cic_ids2017 → iot_23 | 0.398 ± 0.092 |
| cse_cic_ids2018 → cic_ids2017 | -0.041 ± 0.008 |
| cse_cic_ids2018 → iot_23 | 0.058 ± 0.051 |
| iot_23 → cic_ids2017 | -0.015 ± 0.029 |
| iot_23 → cse_cic_ids2018 | -0.039 ± 0.042 |

## E7 domain adaptation - early_w5 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.035 ± 0.027 | 8/10 | -0.436 | +0.504 |
| drop_domain_predictive | 0.002 ± 0.024 | 7/10 | -0.272 | +0.253 |
| importance_weighting | 0.049 ± 0.014 | 10/10 | -0.015 | +0.233 |

## E6 ablation - early_w5_noos (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -size | 0.011 ± 0.041 | 0.000 ± 0.000 | 3/5 | 0.515 |
| -proto | 0.002 ± 0.009 | -0.000 ± 0.000 | 3/5 | 0.533 |
| -volume | -0.000 ± 0.009 | -0.000 ± 0.000 | 2/5 | 0.967 |
| -flags | -0.005 ± 0.020 | -0.000 ± 0.000 | 2/5 | 0.545 |
| -port | -0.046 ± 0.012 | -0.004 ± 0.000 | 0/5 | 0.000417 |
| -timing | -0.124 ± 0.018 | -0.044 ± 0.000 | 0/5 | 4.4e-05 |

## E7 domain adaptation - early_w5_noos (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.021 ± 0.039 | 2/5 | -0.399 | +0.342 |
| drop_domain_predictive | -0.086 ± 0.014 | 0/5 | -0.260 | +0.053 |
| importance_weighting | 0.002 ± 0.007 | 3/5 | -0.061 | +0.098 |

## E6 ablation - early_w10 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.051 ± 0.015 | -0.001 ± 0.000 | 5/5 | 0.000731 |
| -port | 0.024 ± 0.012 | -0.001 ± 0.000 | 5/5 | 0.00457 |
| -flags | 0.022 ± 0.024 | 0.000 ± 0.000 | 4/5 | 0.065 |
| -size | 0.012 ± 0.043 | 0.004 ± 0.000 | 3/5 | 0.499 |
| -proto | -0.001 ± 0.007 | -0.000 ± 0.000 | 2/5 | 0.792 |
| -volume | -0.008 ± 0.020 | 0.000 ± 0.000 | 2/5 | 0.348 |
| -timing | -0.095 ± 0.015 | -0.001 ± 0.000 | 0/5 | 6.28e-05 |

Per pair, removing os_fingerprint (early_w10):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.047 ± 0.084 |
| cic_ids2017 → iot_23 | 0.172 ± 0.028 |
| cse_cic_ids2018 → cic_ids2017 | 0.037 ± 0.037 |
| cse_cic_ids2018 → iot_23 | 0.072 ± 0.013 |
| iot_23 → cic_ids2017 | -0.013 ± 0.030 |
| iot_23 → cse_cic_ids2018 | -0.010 ± 0.044 |

## E7 domain adaptation - early_w10 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.001 ± 0.029 | 3/5 | -0.291 | +0.215 |
| drop_domain_predictive | 0.053 ± 0.010 | 5/5 | -0.139 | +0.189 |
| importance_weighting | -0.041 ± 0.014 | 0/5 | -0.254 | +0.020 |

## E6 ablation - flows (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -port | 0.071 ± 0.035 | -0.003 ± 0.000 | 5/5 | 0.00502 |
| -size | 0.069 ± 0.028 | -0.000 ± 0.000 | 5/5 | 0.00229 |
| -os_fingerprint | 0.055 ± 0.056 | -0.000 ± 0.000 | 4/5 | 0.0543 |
| -volume | 0.021 ± 0.031 | -0.000 ± 0.000 | 4/5 | 0.144 |
| -direction | -0.003 ± 0.016 | 0.000 ± 0.000 | 2/5 | 0.617 |
| -proto | -0.007 ± 0.025 | -0.000 ± 0.000 | 2/5 | 0.495 |
| -timing | -0.039 ± 0.024 | -0.001 ± 0.000 | 0/5 | 0.0105 |

Per pair, removing os_fingerprint (flows):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.049 ± 0.011 |
| cic_ids2017 → iot_23 | 0.025 ± 0.047 |
| cse_cic_ids2018 → cic_ids2017 | -0.048 ± 0.026 |
| cse_cic_ids2018 → iot_23 | 0.258 ± 0.295 |
| iot_23 → cic_ids2017 | 0.022 ± 0.028 |
| iot_23 → cse_cic_ids2018 | 0.021 ± 0.024 |

## E7 domain adaptation - flows (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.091 ± 0.018 | 5/5 | -0.166 | +0.474 |
| drop_domain_predictive | -0.009 ± 0.031 | 3/5 | -0.132 | +0.108 |
| importance_weighting | -0.041 ± 0.021 | 0/5 | -0.149 | +0.031 |

## early_w5_noos minus early_w5 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.007 ± 0.010 | 0.134 | 5 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.012 ± 0.051 | 0.54 | 5 |
| kernel: cic_ids2017 → iot_23 | 0.318 ± 0.108 | 0.00121 | 5 |
| kernel: cse_cic_ids2018 → cic_ids2017 | -0.043 ± 0.058 | 0.106 | 5 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | -0.001 ± 0.001 | 0.121 | 5 |
| kernel: cse_cic_ids2018 → iot_23 | 0.026 ± 0.199 | 0.73 | 5 |
| kernel: iot_23 → cic_ids2017 | -0.071 ± 0.138 | 0.224 | 5 |
| kernel: iot_23 → cse_cic_ids2018 | 0.075 ± 0.163 | 0.269 | 5 |
| kernel: iot_23 → iot_23 | -0.000 ± 0.000 | 0.0992 | 5 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.000 ± 0.001 | 0.563 | 5 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | 0.014 ± 0.013 | 0.0422 | 5 |
| lgbm: cic_ids2017 → iot_23 | 0.395 ± 0.177 | 0.00349 | 5 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | -0.044 ± 0.014 | 0.000921 | 5 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | -0.000 ± 0.000 | 7.23e-05 | 5 |
| lgbm: cse_cic_ids2018 → iot_23 | 0.068 ± 0.088 | 0.0991 | 5 |
| lgbm: iot_23 → cic_ids2017 | -0.035 ± 0.044 | 0.0921 | 5 |
| lgbm: iot_23 → cse_cic_ids2018 | -0.065 ± 0.073 | 0.0671 | 5 |
| lgbm: iot_23 → iot_23 | -0.000 ± 0.000 | 0.00238 | 5 |
| kernel: mean of cross pairs | 0.049 ± 0.058 |  | 5 |
| lgbm: mean of cross pairs | 0.055 ± 0.023 |  | 5 |
