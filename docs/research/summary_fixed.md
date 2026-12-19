# Cross-dataset summary (95% t-intervals over seeds)

## Overview

|  | cross ROC-AUC | in-domain ROC-AUC | seeds |
|---|---|---|---|
| w1 / kernel | 0.630 ± 0.010 | 0.961 ± 0.000 | 3 |
| w1 / lgbm | 0.625 ± 0.017 | 0.962 ± 0.000 | 3 |
| w5 / kernel | 0.640 ± 0.013 | 0.996 ± 0.000 | 3 |
| w5 / lgbm | 0.748 ± 0.025 | 0.996 ± 0.000 | 3 |
| w10 / kernel | 0.668 ± 0.035 | 0.974 ± 0.008 | 3 |
| w10 / lgbm | 0.683 ± 0.020 | 0.980 ± 0.000 | 3 |
| flows / kernel | 0.519 ± 0.121 | 0.980 ± 0.006 | 3 |
| flows / lgbm | 0.590 ± 0.055 | 0.984 ± 0.002 | 3 |

## Cross-dataset ROC-AUC per pair - kernel

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| w1 | 0.745 ± 0.070 | 0.250 ± 0.031 | 0.569 ± 0.002 | 0.771 ± 0.053 | 0.720 ± 0.085 | 0.728 ± 0.017 |
| w5 | 0.719 ± 0.105 | 0.892 ± 0.021 | 0.666 ± 0.027 | 0.338 ± 0.125 | 0.801 ± 0.105 | 0.423 ± 0.153 |
| w10 | 0.774 ± 0.035 | 0.817 ± 0.078 | 0.517 ± 0.106 | 0.733 ± 0.004 | 0.584 ± 0.165 | 0.581 ± 0.139 |
| flows | 0.587 ± 0.166 | 0.315 ± 0.320 | 0.610 ± 0.126 | 0.356 ± 0.204 | 0.536 ± 0.036 | 0.713 ± 0.048 |

## Cross-dataset ROC-AUC per pair - lgbm

|  | cic_ids2017 → cse_cic_ids2018 | cic_ids2017 → iot_23 | cse_cic_ids2018 → cic_ids2017 | cse_cic_ids2018 → iot_23 | iot_23 → cic_ids2017 | iot_23 → cse_cic_ids2018 |
|---|---|---|---|---|---|---|
| w1 | 0.720 ± 0.010 | 0.331 ± 0.107 | 0.572 ± 0.050 | 0.787 ± 0.129 | 0.556 ± 0.025 | 0.783 ± 0.030 |
| w5 | 0.799 ± 0.059 | 0.910 ± 0.039 | 0.856 ± 0.007 | 0.652 ± 0.054 | 0.740 ± 0.056 | 0.532 ± 0.095 |
| w10 | 0.830 ± 0.072 | 0.673 ± 0.053 | 0.677 ± 0.022 | 0.739 ± 0.022 | 0.607 ± 0.067 | 0.573 ± 0.117 |
| flows | 0.858 ± 0.055 | 0.259 ± 0.064 | 0.692 ± 0.053 | 0.712 ± 0.113 | 0.492 ± 0.070 | 0.530 ± 0.233 |

## E6 ablation - w1 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -port | 0.042 ± 0.049 | -0.106 ± 0.000 | 3/3 | 0.0664 |
| -os_fingerprint | 0.018 ± 0.048 | -0.010 ± 0.000 | 3/3 | 0.257 |
| -timing | -0.000 ± 0.000 | 0.000 ± 0.000 | 1/3 | 0.76 |
| -volume | -0.004 ± 0.016 | 0.000 ± 0.000 | 1/3 | 0.409 |
| -proto | -0.007 ± 0.040 | 0.000 ± 0.000 | 1/3 | 0.512 |
| -size | -0.021 ± 0.073 | -0.000 ± 0.000 | 1/3 | 0.34 |
| -flags | -0.022 ± 0.033 | 0.000 ± 0.000 | 0/3 | 0.105 |

Per pair, removing os_fingerprint (w1):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.186 ± 0.010 |
| cic_ids2017 → iot_23 | -0.063 ± 0.104 |
| cse_cic_ids2018 → cic_ids2017 | 0.008 ± 0.118 |
| cse_cic_ids2018 → iot_23 | -0.271 ± 0.248 |
| iot_23 → cic_ids2017 | 0.082 ± 0.043 |
| iot_23 → cse_cic_ids2018 | 0.164 ± 0.028 |

## E7 domain adaptation - w1 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.052 ± 0.108 | 0/3 | -0.249 | +0.487 |
| drop_domain_predictive | 0.008 ± 0.056 | 2/3 | -0.227 | +0.546 |
| importance_weighting | -0.057 ± 0.019 | 0/3 | -0.268 | +0.021 |

## E6 ablation - w5 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -port | 0.011 ± 0.045 | -0.001 ± 0.000 | 2/3 | 0.391 |
| -os_fingerprint | -0.002 ± 0.040 | -0.000 ± 0.000 | 1/3 | 0.829 |
| -proto | -0.003 ± 0.018 | 0.000 ± 0.000 | 1/3 | 0.591 |
| -volume | -0.007 ± 0.028 | -0.000 ± 0.001 | 1/3 | 0.38 |
| -flags | -0.016 ± 0.043 | 0.000 ± 0.000 | 1/3 | 0.251 |
| -size | -0.061 ± 0.082 | 0.000 ± 0.000 | 0/3 | 0.0858 |
| -timing | -0.181 ± 0.006 | -0.003 ± 0.001 | 0/3 | 6.53e-05 |

Per pair, removing os_fingerprint (w5):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.044 ± 0.047 |
| cic_ids2017 → iot_23 | 0.031 ± 0.033 |
| cse_cic_ids2018 → cic_ids2017 | -0.008 ± 0.019 |
| cse_cic_ids2018 → iot_23 | -0.026 ± 0.084 |
| iot_23 → cic_ids2017 | 0.017 ± 0.037 |
| iot_23 → cse_cic_ids2018 | -0.072 ± 0.100 |

## E7 domain adaptation - w5 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | -0.127 ± 0.146 | 0/3 | -0.268 | +0.181 |
| drop_domain_predictive | -0.031 ± 0.039 | 0/3 | -0.251 | +0.255 |
| importance_weighting | -0.023 ± 0.026 | 0/3 | -0.069 | +0.012 |

## E6 ablation - w10 (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -os_fingerprint | 0.044 ± 0.025 | -0.001 ± 0.000 | 3/3 | 0.0165 |
| -flags | 0.033 ± 0.037 | -0.000 ± 0.000 | 3/3 | 0.0611 |
| -port | 0.019 ± 0.015 | -0.001 ± 0.001 | 3/3 | 0.0332 |
| -size | 0.013 ± 0.074 | 0.004 ± 0.000 | 2/3 | 0.519 |
| -proto | -0.002 ± 0.010 | -0.000 ± 0.001 | 1/3 | 0.392 |
| -volume | -0.002 ± 0.042 | -0.000 ± 0.000 | 2/3 | 0.831 |
| -timing | -0.095 ± 0.028 | -0.001 ± 0.000 | 0/3 | 0.00474 |

Per pair, removing os_fingerprint (w10):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.017 ± 0.190 |
| cic_ids2017 → iot_23 | 0.162 ± 0.063 |
| cse_cic_ids2018 → cic_ids2017 | 0.044 ± 0.054 |
| cse_cic_ids2018 → iot_23 | 0.066 ± 0.020 |
| iot_23 → cic_ids2017 | -0.028 ± 0.040 |
| iot_23 → cse_cic_ids2018 | 0.002 ± 0.108 |

## E7 domain adaptation - w10 (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.006 ± 0.075 | 2/3 | -0.285 | +0.206 |
| drop_domain_predictive | 0.052 ± 0.027 | 3/3 | -0.122 | +0.193 |
| importance_weighting | -0.039 ± 0.035 | 0/3 | -0.260 | +0.041 |

## E6 ablation - flows (lgbm, paired by seed)

|  | Δ cross | Δ in-domain | seeds > 0 | p (t-test) |
|---|---|---|---|---|
| -direction | 0.068 ± 0.035 | 0.001 ± 0.002 | 3/3 | 0.0136 |
| -size | 0.060 ± 0.027 | -0.002 ± 0.002 | 3/3 | 0.0109 |
| -volume | 0.031 ± 0.022 | -0.000 ± 0.002 | 3/3 | 0.025 |
| -timing | 0.019 ± 0.021 | -0.002 ± 0.001 | 3/3 | 0.0589 |
| -os_fingerprint | 0.011 ± 0.016 | 0.000 ± 0.001 | 3/3 | 0.106 |
| -proto | 0.007 ± 0.006 | 0.000 ± 0.001 | 3/3 | 0.0383 |
| -port | -0.007 ± 0.053 | -0.001 ± 0.001 | 1/3 | 0.635 |

Per pair, removing os_fingerprint (flows):

|  | Δ ROC-AUC |
|---|---|
| cic_ids2017 → cse_cic_ids2018 | 0.027 ± 0.039 |
| cic_ids2017 → iot_23 | 0.006 ± 0.098 |
| cse_cic_ids2018 → cic_ids2017 | -0.030 ± 0.046 |
| cse_cic_ids2018 → iot_23 | 0.011 ± 0.101 |
| iot_23 → cic_ids2017 | 0.006 ± 0.028 |
| iot_23 → cse_cic_ids2018 | 0.043 ± 0.199 |

## E7 domain adaptation - flows (lgbm, paired by seed)

|  | Δ cross ROC-AUC | seeds > 0 | worst pair | best pair |
|---|---|---|---|---|
| benign_quantile_norm | 0.133 ± 0.020 | 3/3 | -0.302 | +0.610 |
| drop_domain_predictive | 0.088 ± 0.062 | 3/3 | -0.075 | +0.267 |
| importance_weighting | 0.016 ± 0.039 | 2/3 | -0.039 | +0.075 |
