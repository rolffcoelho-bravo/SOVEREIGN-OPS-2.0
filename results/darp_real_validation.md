# DARP real-data validation

Protocol: chronological split (30% calibration), conformal epsilon = 0.05, spectral alpha = 0.05, 199 null windows, seed 20261213, pre-release of 2.2.0 (branch fix/real-data-integrity). Synthetic data used: no. Calibration windows are cleaned with the ground-truth labels, which a deployment cannot do: a label-free calibration would include anomalies, which usually raises the threshold (fewer false alarms and fewer detections) and contaminates the Airy reference, so these figures are not those of a label-free deployment.

**Detection quality on test windows** (precision / window recall / false-alarm rate / event recall). Every column is computed on all labelled test windows; a window that DARP abstains on or blocks, or that has no detector score, counts as no alert. The DARP columns apply the per-window governance rule in `scripts/research/run_darp_real_validation.py`: supported alert when the conformal detector and the Airy p-value both fire, investigate when one fires, abstain when more than 20% of the window is missing or its median is outside the calibrated operating range, block when more than 50% is missing. The package's `decision_engine.make_decision` is not used here: it decides for a whole dataset from labelled evaluation metrics, which a deployment does not have.

| Asset | Test windows (anomalous / nominal) | Events in test | Raw detector | DARP supported alert | DARP alert or investigate | Abstained or blocked |
|---|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3428 | 39 | 0.342 / 0.735 / 0.028 / 0.667 | 0.188 / 0.088 / 0.008 / 0.154 | 0.085 / 0.147 / 0.032 / 0.256 | 2114 of 3580 |
| ESA-AD-v2: channel_42 | 67 / 3429 | 38 | 0.260 / 0.672 / 0.037 / 0.605 | 0.098 / 0.075 / 0.013 / 0.132 | 0.053 / 0.149 / 0.052 / 0.263 | 1485 of 3580 |
| ESA-AD-v2: channel_43 | 67 / 3428 | 38 | 0.287 / 0.836 / 0.041 / 0.816 | 0.128 / 0.075 / 0.010 / 0.132 | 0.042 / 0.104 / 0.047 / 0.184 | 2415 of 3580 |
| ESA-AD-v2: channel_44 | 67 / 3429 | 38 | 0.313 / 0.761 / 0.033 / 0.711 | 0.163 / 0.104 / 0.010 / 0.184 | 0.083 / 0.194 / 0.042 / 0.342 | 1966 of 3580 |
| ESA-AD-v2: channel_45 | 67 / 3428 | 38 | 0.276 / 0.761 / 0.039 / 0.737 | 0.078 / 0.060 / 0.014 / 0.105 | 0.064 / 0.164 / 0.047 / 0.289 | 1902 of 3580 |
| ESA-AD-v2: channel_46 | 66 / 3430 | 37 | 0.292 / 0.758 / 0.035 / 0.703 | 0.214 / 0.091 / 0.006 / 0.162 | 0.060 / 0.167 / 0.050 / 0.297 | 1787 of 3580 |
| EDP-SCADA-v2: T01 | 8 / 503 | 1 | 0.000 / 0.000 / 0.095 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.076 / 0.000 | 377 of 511 |
| EDP-SCADA-v2: T06 | 40 / 471 | 5 | 0.000 / 0.000 / 0.025 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.034 / 0.000 | 367 of 511 |
| EDP-SCADA-v2: T07 | 33 / 478 | 5 | 0.000 / 0.000 / 0.031 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.019 / 0.000 | 378 of 511 |
| EDP-SCADA-v2: T11 | 24 / 488 | 3 | 0.143 / 0.125 / 0.037 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.100 / 0.042 / 0.018 / 0.333 | 355 of 512 |
| UST-NBER-v1: 10Y_PAR_YIELD | 13 / 87 | 3 | 0.667 / 0.154 / 0.011 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.667 / 0.154 / 0.011 / 0.333 | 29 of 100 |

**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; nominal rejection rate of the Airy p-value at alpha = 0.05). The intervals treat windows as independent; anomalous windows cluster in events, so true intervals are wider.

| Asset | Anomalous / nominal windows | Airy AUC (95% CI) | Haar AUC (95% CI) | Airy nominal rejection rate | ASRD change points (no-change null: mean, 95% range; p) |
|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3428 | 0.855 (0.80 to 0.91) | 0.887 (0.84 to 0.94) | 0.027 | 14 (null 31.4, 18 to 46; p = 0.998) |
| ESA-AD-v2: channel_42 | 67 / 3429 | 0.848 (0.79 to 0.91) | 0.892 (0.84 to 0.94) | 0.051 | 9 (null 31.3, 18 to 44; p = 1.000) |
| ESA-AD-v2: channel_43 | 67 / 3428 | 0.904 (0.86 to 0.95) | 0.935 (0.89 to 0.98) | 0.055 | 16 (null 29.4, 17 to 42; p = 0.986) |
| ESA-AD-v2: channel_44 | 67 / 3429 | 0.867 (0.81 to 0.92) | 0.897 (0.85 to 0.95) | 0.041 | 13 (null 30.5, 16 to 43; p = 1.000) |
| ESA-AD-v2: channel_45 | 67 / 3428 | 0.849 (0.79 to 0.91) | 0.917 (0.87 to 0.96) | 0.044 | 16 (null 30.9, 17 to 44; p = 0.986) |
| ESA-AD-v2: channel_46 | 66 / 3430 | 0.826 (0.76 to 0.89) | 0.909 (0.86 to 0.96) | 0.041 | 10 (null 30.3, 17 to 43; p = 1.000) |
| EDP-SCADA-v2: T01 | 1 / 139 | 0.460 (0.00 to 1.00) | 0.273 (0.00 to 0.68) | 0.050 | 0 (null 1.6, 0 to 4; p = 1.000) |
| EDP-SCADA-v2: T06 | 13 / 135 | 0.371 (0.22 to 0.52) | 0.577 (0.41 to 0.75) | 0.059 | 1 (null 1.6, 0 to 4; p = 0.723) |
| EDP-SCADA-v2: T07 | 8 / 137 | 0.561 (0.35 to 0.77) | 0.557 (0.35 to 0.77) | 0.015 | 1 (null 1.0, 0 to 3; p = 0.593) |
| EDP-SCADA-v2: T11 | 7 / 166 | 0.417 (0.21 to 0.62) | 0.529 (0.31 to 0.75) | 0.006 | 1 (null 1.4, 0 to 4; p = 0.691) |
| UST-NBER-v1: 10Y_PAR_YIELD | 13 / 87 | 0.382 (0.23 to 0.54) | 0.415 (0.26 to 0.57) | 0.034 | 1 (null 0.6, 0 to 3; p = 0.473) |

ASRD counts are compared with the same CUSUM procedure run on 500 series with no change (AR(1) fitted to the reference block, innovations resampled from its residuals); p is the Monte Carlo probability of at least as many change points under that null.

**Threshold portability** (false-alarm rate of the source threshold on the target's nominal test windows that have a detector score; tolerance epsilon + delta)

| Source | Target | Nominal test windows | Realised false-alarm rate | Within tolerance |
|---|---|---|---|---|
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_42 | 3429 | 0.032 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_43 | 3428 | 0.033 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_44 | 3429 | 0.033 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_45 | 3428 | 0.030 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_46 | 3430 | 0.035 | yes |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T06 | 272 | 0.158 | no |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T07 | 294 | 0.156 | no |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T11 | 327 | 0.058 | yes |
| ESA-AD-v2:channel_41 | EDP-SCADA-v2:T01 | 308 | 0.812 | no |
| ESA-AD-v2:channel_41 | UST-NBER-v1:10Y_PAR_YIELD | 87 | 0.770 | no |
| EDP-SCADA-v2:T01 | ESA-AD-v2:channel_41 | 3428 | 0.000 | yes |
| EDP-SCADA-v2:T01 | UST-NBER-v1:10Y_PAR_YIELD | 87 | 0.000 | yes |
| UST-NBER-v1:10Y_PAR_YIELD | ESA-AD-v2:channel_41 | 3428 | 0.000 | yes |
| UST-NBER-v1:10Y_PAR_YIELD | EDP-SCADA-v2:T01 | 308 | 0.302 | no |
