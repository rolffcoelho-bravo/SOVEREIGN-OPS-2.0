# DARP real-data validation

Protocol: chronological split (30% calibration), conformal epsilon = 0.05, spectral alpha = 0.05, 199 null windows, seed 20261213, pre-release of 2.2.0 (branch fix/real-data-integrity). Synthetic data used: no. Calibration windows are cleaned with the ground-truth labels, so these figures are an upper bound for a label-free deployment.

**Detection quality on test windows** (precision / window recall / false-alarm rate / event recall). Every column is computed on all labelled test windows; a window that DARP abstains on or blocks, or that has no detector score, counts as no alert. The DARP columns apply the per-window governance rule in `scripts/research/run_darp_real_validation.py`: supported alert when the conformal detector and the Airy p-value both fire, investigate when one fires, abstain when more than 20% of the window is missing or its median is outside the calibrated operating range, block when more than 50% is missing. The package's `decision_engine.make_decision` is not used here: it decides for a whole dataset from labelled evaluation metrics, which a deployment does not have.

| Asset | Test windows (anomalous / nominal) | Events in test | Raw detector | DARP supported alert | DARP alert or investigate | Abstained or blocked |
|---|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3429 | 39 | 0.342 / 0.735 / 0.028 / 0.667 | 0.176 / 0.088 / 0.008 / 0.154 | 0.073 / 0.147 / 0.037 / 0.256 | 2114 of 3580 |
| ESA-AD-v2: channel_42 | 67 / 3430 | 38 | 0.260 / 0.672 / 0.037 / 0.605 | 0.114 / 0.060 / 0.009 / 0.105 | 0.062 / 0.149 / 0.044 / 0.263 | 1485 of 3580 |
| ESA-AD-v2: channel_43 | 67 / 3429 | 38 | 0.287 / 0.836 / 0.041 / 0.816 | 0.138 / 0.060 / 0.007 / 0.105 | 0.045 / 0.104 / 0.043 / 0.184 | 2415 of 3580 |
| ESA-AD-v2: channel_44 | 67 / 3430 | 38 | 0.313 / 0.761 / 0.033 / 0.711 | 0.184 / 0.104 / 0.009 / 0.184 | 0.094 / 0.194 / 0.037 / 0.342 | 1966 of 3580 |
| ESA-AD-v2: channel_45 | 67 / 3429 | 38 | 0.276 / 0.761 / 0.039 / 0.737 | 0.097 / 0.045 / 0.008 / 0.079 | 0.071 / 0.164 / 0.042 / 0.289 | 1902 of 3580 |
| ESA-AD-v2: channel_46 | 66 / 3431 | 37 | 0.292 / 0.758 / 0.035 / 0.703 | 0.240 / 0.091 / 0.006 / 0.162 | 0.050 / 0.167 / 0.061 / 0.297 | 1787 of 3580 |
| EDP-SCADA-v2: T01 | 8 / 503 | 1 | 0.000 / 0.000 / 0.095 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.076 / 0.000 | 377 of 511 |
| EDP-SCADA-v2: T06 | 40 / 471 | 5 | 0.000 / 0.000 / 0.025 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.034 / 0.000 | 367 of 511 |
| EDP-SCADA-v2: T07 | 33 / 478 | 5 | 0.000 / 0.000 / 0.031 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.019 / 0.000 | 378 of 511 |
| EDP-SCADA-v2: T11 | 24 / 488 | 3 | 0.143 / 0.125 / 0.037 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.100 / 0.042 / 0.018 / 0.333 | 355 of 512 |
| FRED-MARKET-v1: NASDAQCOM | 12 / 91 | 3 | 0.500 / 0.167 / 0.022 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.091 / 0.083 / 0.110 / 0.333 | 2 of 103 |

**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; nominal rejection rate of the Airy p-value at alpha = 0.05). The intervals treat windows as independent; anomalous windows cluster in events, so true intervals are wider.

| Asset | Anomalous / nominal windows | Airy AUC (95% CI) | Haar AUC (95% CI) | Airy nominal rejection rate | ASRD change points (no-change null: mean, 95% range; p) |
|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3429 | 0.836 (0.78 to 0.90) | 0.887 (0.83 to 0.94) | 0.040 | 11 (null 11.9, 11 to 12; p = 1.000) |
| ESA-AD-v2: channel_42 | 67 / 3430 | 0.823 (0.76 to 0.88) | 0.892 (0.84 to 0.94) | 0.038 | 9 (null 11.4, 11 to 12; p = 1.000) |
| ESA-AD-v2: channel_43 | 67 / 3429 | 0.882 (0.83 to 0.93) | 0.935 (0.89 to 0.98) | 0.049 | 11 (null 11.6, 11 to 12; p = 0.998) |
| ESA-AD-v2: channel_44 | 67 / 3430 | 0.856 (0.80 to 0.91) | 0.897 (0.85 to 0.95) | 0.035 | 10 (null 11.8, 11 to 12; p = 1.000) |
| ESA-AD-v2: channel_45 | 67 / 3429 | 0.812 (0.75 to 0.87) | 0.917 (0.87 to 0.96) | 0.037 | 10 (null 11.8, 11 to 12; p = 1.000) |
| ESA-AD-v2: channel_46 | 66 / 3431 | 0.805 (0.74 to 0.87) | 0.909 (0.86 to 0.96) | 0.067 | 10 (null 11.2, 10 to 12; p = 1.000) |
| EDP-SCADA-v2: T01 | 1 / 139 | 0.460 (0.00 to 1.00) | 0.273 (0.00 to 0.68) | 0.050 | 2 (null 5.3, 2 to 8; p = 0.978) |
| EDP-SCADA-v2: T06 | 13 / 135 | 0.371 (0.22 to 0.52) | 0.577 (0.41 to 0.75) | 0.059 | 5 (null 4.6, 1 to 8; p = 0.541) |
| EDP-SCADA-v2: T07 | 8 / 137 | 0.561 (0.35 to 0.77) | 0.557 (0.35 to 0.77) | 0.015 | 2 (null 1.6, 0 to 6; p = 0.401) |
| EDP-SCADA-v2: T11 | 7 / 166 | 0.417 (0.21 to 0.62) | 0.529 (0.31 to 0.75) | 0.006 | 6 (null 4.0, 0 to 7; p = 0.216) |
| FRED-MARKET-v1: NASDAQCOM | 12 / 91 | 0.375 (0.22 to 0.53) | 0.627 (0.45 to 0.81) | 0.088 | 3 (null 5.3, 2 to 9; p = 0.932) |

ASRD counts are compared with the same CUSUM procedure run on 500 series with no change (AR(1) fitted to the reference block, innovations resampled from its residuals); p is the Monte Carlo probability of at least as many change points under that null.

**Threshold portability** (false-alarm rate of the source threshold on the target's nominal test windows that have a detector score; tolerance epsilon + delta)

| Source | Target | Nominal test windows | Realised false-alarm rate | Within tolerance |
|---|---|---|---|---|
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_42 | 3430 | 0.032 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_43 | 3429 | 0.033 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_44 | 3430 | 0.033 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_45 | 3429 | 0.030 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_46 | 3431 | 0.035 | yes |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T06 | 272 | 0.158 | no |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T07 | 294 | 0.156 | no |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T11 | 327 | 0.058 | yes |
| ESA-AD-v2:channel_41 | EDP-SCADA-v2:T01 | 308 | 0.812 | no |
| ESA-AD-v2:channel_41 | FRED-MARKET-v1:NASDAQCOM | 91 | 0.571 | no |
| EDP-SCADA-v2:T01 | ESA-AD-v2:channel_41 | 3429 | 0.000 | yes |
| EDP-SCADA-v2:T01 | FRED-MARKET-v1:NASDAQCOM | 91 | 0.000 | yes |
| FRED-MARKET-v1:NASDAQCOM | ESA-AD-v2:channel_41 | 3429 | 0.000 | yes |
| FRED-MARKET-v1:NASDAQCOM | EDP-SCADA-v2:T01 | 308 | 0.344 | no |
