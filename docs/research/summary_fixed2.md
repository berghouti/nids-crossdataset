# Cross-dataset summary (95% t-intervals over seeds)

## Overview

|  | cross ROC-AUC | in-domain ROC-AUC | seeds |
|---|---|---|---|
| early_w1 / kernel | 0.654 ± 0.014 | 0.962 ± 0.000 | 5 |
| early_w1 / lgbm | 0.667 ± 0.016 | 0.962 ± 0.000 | 5 |
| early_w5 / kernel | 0.699 ± 0.037 | 0.996 ± 0.000 | 5 |
| early_w5 / lgbm | 0.728 ± 0.008 | 0.996 ± 0.000 | 5 |
| early_w10 / kernel | 0.639 ± 0.013 | 0.995 ± 0.001 | 5 |
| early_w10 / lgbm | 0.646 ± 0.015 | 0.995 ± 0.000 | 5 |
| flows / kernel | 0.597 ± 0.039 | 0.990 ± 0.005 | 5 |
| flows / lgbm | 0.605 ± 0.019 | 0.997 ± 0.000 | 5 |

## Cross-dataset ROC-AUC per pair - kernel

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.808 ± 0.065 | 0.242 ± 0.015 | 0.520 ± 0.036 | 0.814 ± 0.016 | 0.726 ± 0.031 | 0.812 ± 0.029 |
| early_w5 | 0.786 ± 0.042 | 0.854 ± 0.042 | 0.738 ± 0.033 | 0.586 ± 0.159 | 0.821 ± 0.027 | 0.412 ± 0.059 |
| early_w10 | 0.842 ± 0.041 | 0.434 ± 0.116 | 0.567 ± 0.021 | 0.738 ± 0.018 | 0.686 ± 0.031 | 0.564 ± 0.065 |
| flows | 0.817 ± 0.111 | 0.272 ± 0.088 | 0.512 ± 0.173 | 0.800 ± 0.096 | 0.524 ± 0.040 | 0.660 ± 0.029 |

## Cross-dataset ROC-AUC per pair - lgbm

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| early_w1 | 0.777 ± 0.003 | 0.376 ± 0.031 | 0.616 ± 0.065 | 0.825 ± 0.015 | 0.562 ± 0.014 | 0.844 ± 0.017 |
| early_w5 | 0.816 ± 0.016 | 0.911 ± 0.008 | 0.877 ± 0.011 | 0.547 ± 0.040 | 0.760 ± 0.016 | 0.458 ± 0.055 |
| early_w10 | 0.836 ± 0.030 | 0.429 ± 0.058 | 0.680 ± 0.012 | 0.734 ± 0.009 | 0.624 ± 0.059 | 0.574 ± 0.011 |
| flows | 0.879 ± 0.057 | 0.256 ± 0.031 | 0.638 ± 0.074 | 0.784 ± 0.040 | 0.553 ± 0.025 | 0.519 ± 0.064 |

## E6 ablation - early_w1 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -port | 0.028 ± 0.016 | -0.099 ± 0.000 | 5/5 | 0.00843 |
| -timing | 0.000 ± 0.000 | 0.000 ± 0.000 | 1/5 | 0.374 |
| -volume | 0.000 ± 0.011 | 0.000 ± 0.000 | 2/5 | 0.938 |
| -proto | -0.009 ± 0.025 | 0.000 ± 0.000 | 3/5 | 0.355 |
| -flags | -0.015 ± 0.024 | 0.000 ± 0.000 | 1/5 | 0.158 |
| -os_fingerprint | -0.018 ± 0.015 | -0.008 ± 0.000 | 1/5 | 0.0261 |
| -size | -0.025 ± 0.012 | -0.000 ± 0.000 | 0/5 | 0.00509 |

Per pair, removing os_fingerprint (early_w1):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.129 ± 0.003 |
| cic_ids2017 → iot_23 | -0.103 ± 0.030 |
| cse_cic_ids2018 → cic_ids2017 | -0.054 ± 0.077 |
| cse_cic_ids2018 → iot_23 | -0.275 ± 0.105 |
| iot_23 → cic_ids2017 | 0.082 ± 0.017 |
| iot_23 → cse_cic_ids2018 | 0.114 ± 0.018 |

## E7 domain adaptation - early_w1 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.069 ± 0.033 | 0/5 | -0.287 | +0.465 |
| drop_domain_predictive | 0.002 ± 0.023 | 3/5 | -0.232 | +0.528 |
| importance_weighting | -0.054 ± 0.022 | 0/5 | -0.196 | +0.040 |

## E6 ablation - early_w5 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.029 ± 0.016 | 0.000 ± 0.000 | 5/5 | 0.00798 |
| -port | 0.019 ± 0.016 | -0.001 ± 0.000 | 5/5 | 0.0295 |
| -proto | -0.002 ± 0.009 | 0.000 ± 0.000 | 2/5 | 0.635 |
| -volume | -0.005 ± 0.009 | -0.000 ± 0.000 | 1/5 | 0.16 |
| -flags | -0.023 ± 0.022 | 0.000 ± 0.000 | 0/5 | 0.0474 |
| -size | -0.063 ± 0.011 | 0.000 ± 0.000 | 0/5 | 0.000105 |
| -timing | -0.103 ± 0.019 | -0.003 ± 0.000 | 0/5 | 0.000113 |

Per pair, removing os_fingerprint (early_w5):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.053 ± 0.022 |
| cic_ids2017 → iot_23 | 0.022 ± 0.004 |
| cse_cic_ids2018 → cic_ids2017 | -0.008 ± 0.017 |
| cse_cic_ids2018 → iot_23 | 0.109 ± 0.068 |
| iot_23 → cic_ids2017 | 0.012 ± 0.022 |
| iot_23 → cse_cic_ids2018 | -0.014 ± 0.033 |

## E7 domain adaptation - early_w5 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.134 ± 0.015 | 0/5 | -0.305 | +0.252 |
| drop_domain_predictive | -0.012 ± 0.009 | 0/5 | -0.274 | +0.327 |
| importance_weighting | -0.019 ± 0.011 | 0/5 | -0.063 | +0.002 |

## E6 ablation - early_w10 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.092 ± 0.009 | -0.001 ± 0.000 | 5/5 | 1.03e-05 |
| -flags | 0.042 ± 0.018 | 0.000 ± 0.000 | 5/5 | 0.00328 |
| -port | 0.020 ± 0.024 | -0.000 ± 0.000 | 5/5 | 0.0785 |
| -size | 0.017 ± 0.015 | -0.001 ± 0.000 | 5/5 | 0.0324 |
| -volume | 0.007 ± 0.019 | 0.000 ± 0.000 | 4/5 | 0.351 |
| -proto | -0.001 ± 0.013 | 0.000 ± 0.000 | 3/5 | 0.824 |
| -timing | -0.078 ± 0.026 | -0.001 ± 0.000 | 0/5 | 0.00105 |

Per pair, removing os_fingerprint (early_w10):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.040 ± 0.042 |
| cic_ids2017 → iot_23 | 0.176 ± 0.056 |
| cse_cic_ids2018 → cic_ids2017 | 0.035 ± 0.038 |
| cse_cic_ids2018 → iot_23 | 0.148 ± 0.025 |
| iot_23 → cic_ids2017 | 0.102 ± 0.061 |
| iot_23 → cse_cic_ids2018 | 0.052 ± 0.028 |

## E7 domain adaptation - early_w10 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.056 ± 0.032 | 5/5 | -0.241 | +0.388 |
| drop_domain_predictive | 0.063 ± 0.013 | 5/5 | -0.176 | +0.385 |
| importance_weighting | -0.032 ± 0.015 | 0/5 | -0.108 | +0.010 |

## E6 ablation - flows (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -size | 0.092 ± 0.028 | -0.000 ± 0.000 | 5/5 | 0.000781 |
| -direction | 0.039 ± 0.014 | -0.000 ± 0.000 | 5/5 | 0.00145 |
| -port | 0.027 ± 0.020 | -0.001 ± 0.000 | 5/5 | 0.0179 |
| -os_fingerprint | 0.014 ± 0.019 | -0.000 ± 0.000 | 4/5 | 0.108 |
| -proto | 0.002 ± 0.009 | 0.000 ± 0.000 | 3/5 | 0.531 |
| -volume | -0.002 ± 0.013 | -0.000 ± 0.000 | 3/5 | 0.755 |
| -timing | -0.009 ± 0.023 | -0.002 ± 0.000 | 2/5 | 0.324 |

Per pair, removing os_fingerprint (flows):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.052 ± 0.040 |
| cic_ids2017 → iot_23 | 0.042 ± 0.067 |
| cse_cic_ids2018 → cic_ids2017 | -0.019 ± 0.028 |
| cse_cic_ids2018 → iot_23 | -0.027 ± 0.086 |
| iot_23 → cic_ids2017 | 0.017 ± 0.015 |
| iot_23 → cse_cic_ids2018 | 0.020 ± 0.048 |

## E7 domain adaptation - flows (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.112 ± 0.035 | 5/5 | -0.299 | +0.595 |
| drop_domain_predictive | 0.161 ± 0.014 | 5/5 | -0.039 | +0.591 |
| importance_weighting | 0.006 ± 0.016 | 3/5 | -0.037 | +0.038 |

## early_w5 minus early_w10 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | 0.004 ± 0.002 | 0.0139 | 5 |
| kernel: cic_ids2017 → cse_cic_ids2018 | -0.056 ± 0.051 | 0.0377 | 5 |
| kernel: cic_ids2017 → iot_23 | 0.420 ± 0.127 | 0.00079 | 5 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.170 ± 0.053 | 0.000886 | 5 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.001 ± 0.001 | 0.0245 | 5 |
| kernel: cse_cic_ids2018 → iot_23 | -0.152 ± 0.156 | 0.054 | 5 |
| kernel: iot_23 → cic_ids2017 | 0.135 ± 0.052 | 0.00194 | 5 |
| kernel: iot_23 → cse_cic_ids2018 | -0.152 ± 0.063 | 0.0026 | 5 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 0.00109 | 5 |
| lgbm: cic_ids2017 → cic_ids2017 | 0.004 ± 0.001 | 0.000174 | 5 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.020 ± 0.030 | 0.143 | 5 |
| lgbm: cic_ids2017 → iot_23 | 0.482 ± 0.058 | 2.12e-05 | 5 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.197 ± 0.017 | 5.61e-06 | 5 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.0122 | 5 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.186 ± 0.046 | 0.000347 | 5 |
| lgbm: iot_23 → cic_ids2017 | 0.135 ± 0.056 | 0.00257 | 5 |
| lgbm: iot_23 → cse_cic_ids2018 | -0.115 ± 0.047 | 0.00236 | 5 |
| lgbm: iot_23 → iot_23 | 0.000 ± 0.000 | 0.00693 | 5 |
| kernel: mean of cross pairs | 0.061 ± 0.046 |  | 5 |
| lgbm: mean of cross pairs | 0.082 ± 0.018 |  | 5 |

## early_w1 minus early_w5 (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | -0.087 ± 0.001 | 8.94e-10 | 5 |
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.022 ± 0.097 | 0.563 | 5 |
| kernel: cic_ids2017 → iot_23 | -0.611 ± 0.036 | 1.28e-06 | 5 |
| kernel: cse_cic_ids2018 → cic_ids2017 | -0.218 ± 0.008 | 1.5e-07 | 5 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | -0.003 ± 0.000 | 2.65e-09 | 5 |
| kernel: cse_cic_ids2018 → iot_23 | 0.228 ± 0.153 | 0.0144 | 5 |
| kernel: iot_23 → cic_ids2017 | -0.096 ± 0.046 | 0.00461 | 5 |
| kernel: iot_23 → cse_cic_ids2018 | 0.399 ± 0.042 | 1.17e-05 | 5 |
| kernel: iot_23 → iot_23 | -0.015 ± 0.000 | 8.76e-11 | 5 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.086 ± 0.000 | 1.27e-11 | 5 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.039 ± 0.018 | 0.00354 | 5 |
| lgbm: cic_ids2017 → iot_23 | -0.535 ± 0.035 | 1.92e-06 | 5 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | -0.261 ± 0.060 | 0.000273 | 5 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | -0.003 ± 0.000 | 7.69e-17 | 5 |
| lgbm: cse_cic_ids2018 → iot_23 | 0.278 ± 0.049 | 9.72e-05 | 5 |
| lgbm: iot_23 → cic_ids2017 | -0.197 ± 0.026 | 2.93e-05 | 5 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.385 ± 0.058 | 4.95e-05 | 5 |
| lgbm: iot_23 → iot_23 | -0.014 ± 0.000 | 2.39e-11 | 5 |
| kernel: mean of cross pairs | -0.046 ± 0.040 |  | 5 |
| lgbm: mean of cross pairs | -0.061 ± 0.018 |  | 5 |

## early_w10 minus flows (paired by model/pair/seed)

|  | Δ ROC-AUC | p | seeds |
|---|---|---|---|
| kernel: cic_ids2017 → cic_ids2017 | 0.015 ± 0.015 | 0.0556 | 5 |
| kernel: cic_ids2017 → cse_cic_ids2018 | 0.026 ± 0.137 | 0.631 | 5 |
| kernel: cic_ids2017 → iot_23 | 0.162 ± 0.177 | 0.0639 | 5 |
| kernel: cse_cic_ids2018 → cic_ids2017 | 0.055 ± 0.166 | 0.41 | 5 |
| kernel: cse_cic_ids2018 → cse_cic_ids2018 | 0.001 ± 0.001 | 0.0561 | 5 |
| kernel: cse_cic_ids2018 → iot_23 | -0.062 ± 0.103 | 0.171 | 5 |
| kernel: iot_23 → cic_ids2017 | 0.162 ± 0.057 | 0.00145 | 5 |
| kernel: iot_23 → cse_cic_ids2018 | -0.096 ± 0.070 | 0.0195 | 5 |
| kernel: iot_23 → iot_23 | 0.000 ± 0.000 | 0.213 | 5 |
| lgbm: cic_ids2017 → cic_ids2017 | -0.006 ± 0.001 | 5.16e-05 | 5 |
| lgbm: cic_ids2017 → cse_cic_ids2018 | -0.043 ± 0.044 | 0.0542 | 5 |
| lgbm: cic_ids2017 → iot_23 | 0.174 ± 0.038 | 0.000226 | 5 |
| lgbm: cse_cic_ids2018 → cic_ids2017 | 0.042 ± 0.068 | 0.16 | 5 |
| lgbm: cse_cic_ids2018 → cse_cic_ids2018 | 0.000 ± 0.000 | 0.0258 | 5 |
| lgbm: cse_cic_ids2018 → iot_23 | -0.050 ± 0.044 | 0.0345 | 5 |
| lgbm: iot_23 → cic_ids2017 | 0.071 ± 0.059 | 0.0282 | 5 |
| lgbm: iot_23 → cse_cic_ids2018 | 0.055 ± 0.067 | 0.0859 | 5 |
| lgbm: iot_23 → iot_23 | -0.000 ± 0.000 | 3.36e-05 | 5 |
| kernel: mean of cross pairs | 0.041 ± 0.045 |  | 5 |
| lgbm: mean of cross pairs | 0.041 ± 0.020 |  | 5 |
