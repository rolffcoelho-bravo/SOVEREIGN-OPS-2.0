# DARP real-data validation

Protocol: chronological split (30% calibration), conformal epsilon = 0.05, spectral alpha = 0.05, 199 null windows, seed 20261213, pre-release of 2.2.0 (branch fix/real-data-integrity). Synthetic data used: no. Calibration windows are cleaned with the ground-truth labels, which a deployment cannot do: a label-free calibration would include anomalies, which usually raises the threshold (fewer false alarms and fewer detections) and contaminates the Airy reference, so these figures are not those of a label-free deployment.

**Detection quality on test windows** (precision / window recall / false-alarm rate / event recall). Every column is computed on all labelled test windows; a window that DARP abstains on or blocks, or that has no detector score, counts as no alert. The DARP columns apply the per-window governance rule in `scripts/research/run_darp_real_validation.py`: supported alert when the Cauchy combination of the detector's conformal p-value and the Airy p-value is at most 1%; otherwise abstain when more than 20% of the window is missing or its median is outside the calibrated operating range, investigate when the detector or the Airy p-value fires alone; block when more than 50% is missing. The hindsight column moves the detector's threshold, using the test labels, until it makes as many false alarms as the supported alert; a deployment cannot do this. The package's `decision_engine.make_decision` is not used here: it decides for a whole dataset from labelled evaluation metrics, which a deployment does not have.

| Asset | Test windows (anomalous / nominal) | Events in test | Raw detector | DARP supported alert | Detector at the same false-alarm rate (hindsight) | DARP alert or investigate | Abstained or blocked |
|---|---|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3428 | 39 | 0.342 / 0.735 / 0.028 / 0.667 | 0.809 / 0.559 / 0.003 / 0.385 | 0.809 / 0.559 / 0.003 / 0.436 | 0.234 / 0.632 / 0.041 / 0.513 | 2072 of 3580 |
| ESA-AD-v2: channel_42 | 67 / 3429 | 38 | 0.260 / 0.672 / 0.037 / 0.605 | 0.704 / 0.567 / 0.005 / 0.395 | 0.698 / 0.552 / 0.005 / 0.395 | 0.206 / 0.627 / 0.047 / 0.500 | 1442 of 3580 |
| ESA-AD-v2: channel_43 | 67 / 3428 | 38 | 0.287 / 0.836 / 0.041 / 0.816 | 0.774 / 0.716 / 0.004 / 0.632 | 0.770 / 0.701 / 0.004 / 0.632 | 0.234 / 0.761 / 0.049 / 0.711 | 2359 of 3580 |
| ESA-AD-v2: channel_44 | 67 / 3429 | 38 | 0.313 / 0.761 / 0.033 / 0.711 | 0.816 / 0.597 / 0.003 / 0.447 | 0.816 / 0.597 / 0.003 / 0.500 | 0.235 / 0.687 / 0.044 / 0.605 | 1924 of 3580 |
| ESA-AD-v2: channel_45 | 67 / 3428 | 38 | 0.276 / 0.761 / 0.039 / 0.737 | 0.695 / 0.612 / 0.005 / 0.474 | 0.700 / 0.627 / 0.005 / 0.526 | 0.220 / 0.687 / 0.048 / 0.605 | 1856 of 3580 |
| ESA-AD-v2: channel_46 | 66 / 3430 | 37 | 0.292 / 0.758 / 0.035 / 0.703 | 0.719 / 0.697 / 0.005 / 0.595 | 0.714 / 0.682 / 0.005 / 0.622 | 0.207 / 0.742 / 0.055 / 0.676 | 1740 of 3580 |
| EDP-SCADA-v2: T01 | 8 / 503 | 1 | 0.000 / 0.000 / 0.095 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.068 / 0.000 | 377 of 511 |
| EDP-SCADA-v2: T06 | 40 / 471 | 5 | 0.000 / 0.000 / 0.025 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.049 / 0.000 | 367 of 511 |
| EDP-SCADA-v2: T07 | 33 / 478 | 5 | 0.000 / 0.000 / 0.031 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.019 / 0.000 | 378 of 511 |
| EDP-SCADA-v2: T11 | 24 / 488 | 3 | 0.143 / 0.125 / 0.037 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 1.000 / 0.042 / 0.000 / 0.333 | 0.100 / 0.042 / 0.018 / 0.333 | 355 of 512 |
| UST-NBER-v1: 10Y_PAR_YIELD | 13 / 87 | 3 | 0.667 / 0.154 / 0.011 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.333 / 0.154 / 0.046 / 0.333 | 29 of 100 |
| UST-NBER-v1: 2Y_PAR_YIELD | 13 / 87 | 3 | 0.000 / 0.000 / 0.057 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.023 / 0.000 | 50 of 100 |
| UST-NBER-v1: 5Y_PAR_YIELD | 13 / 87 | 3 | 0.000 / 0.000 / 0.023 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.057 / 0.000 | 28 of 100 |
| UST-NBER-v1: 10Y_2Y_SPREAD | 13 / 87 | 3 | 0.000 / 0.000 / 0.023 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.103 / 0.000 | 19 of 100 |

**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; nominal rejection rate of the Airy p-value at alpha = 0.05). The intervals treat windows as independent; anomalous windows cluster in events, so true intervals are wider.

| Asset | Anomalous / nominal windows | Airy AUC (95% CI) | Haar AUC (95% CI) | Airy nominal rejection rate | ASRD change points (no-change null: mean, 95% range; p) |
|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3428 | 0.875 (0.82 to 0.93) | 0.888 (0.84 to 0.94) | 0.042 | 6 (null 28.0, 16 to 40; p = 1.000) |
| ESA-AD-v2: channel_42 | 67 / 3429 | 0.878 (0.82 to 0.93) | 0.893 (0.84 to 0.94) | 0.042 | 6 (null 27.5, 16 to 39; p = 1.000) |
| ESA-AD-v2: channel_43 | 67 / 3428 | 0.926 (0.88 to 0.97) | 0.934 (0.89 to 0.98) | 0.071 | 6 (null 28.0, 17 to 40; p = 1.000) |
| ESA-AD-v2: channel_44 | 67 / 3429 | 0.881 (0.83 to 0.93) | 0.898 (0.85 to 0.95) | 0.043 | 6 (null 27.8, 16 to 39; p = 1.000) |
| ESA-AD-v2: channel_45 | 67 / 3428 | 0.889 (0.84 to 0.94) | 0.918 (0.87 to 0.96) | 0.043 | 6 (null 28.2, 16 to 40; p = 1.000) |
| ESA-AD-v2: channel_46 | 66 / 3430 | 0.864 (0.81 to 0.92) | 0.908 (0.86 to 0.96) | 0.055 | 6 (null 27.9, 16 to 39; p = 1.000) |
| EDP-SCADA-v2: T01 | 1 / 139 | 0.360 (0.00 to 0.85) | 0.324 (0.00 to 0.78) | 0.022 | 0 (null 1.8, 0 to 4; p = 1.000) |
| EDP-SCADA-v2: T06 | 13 / 135 | 0.351 (0.21 to 0.49) | 0.571 (0.40 to 0.74) | 0.119 | 1 (null 1.8, 0 to 4; p = 0.762) |
| EDP-SCADA-v2: T07 | 8 / 137 | 0.339 (0.17 to 0.51) | 0.556 (0.34 to 0.77) | 0.022 | 0 (null 1.9, 0 to 4; p = 1.000) |
| EDP-SCADA-v2: T11 | 7 / 166 | 0.413 (0.21 to 0.62) | 0.516 (0.30 to 0.74) | 0.006 | 2 (null 1.8, 0 to 5; p = 0.525) |
| UST-NBER-v1: 10Y_PAR_YIELD | 13 / 87 | 0.527 (0.36 to 0.70) | 0.439 (0.28 to 0.60) | 0.057 | 3 (null 0.8, 0 to 3; p = 0.056) |
| UST-NBER-v1: 2Y_PAR_YIELD | 13 / 87 | 0.477 (0.31 to 0.64) | 0.452 (0.29 to 0.62) | 0.034 | 3 (null 0.9, 0 to 3; p = 0.098) |
| UST-NBER-v1: 5Y_PAR_YIELD | 13 / 87 | 0.562 (0.39 to 0.73) | 0.494 (0.33 to 0.66) | 0.034 | 2 (null 1.3, 0 to 3; p = 0.461) |
| UST-NBER-v1: 10Y_2Y_SPREAD | 13 / 87 | 0.480 (0.31 to 0.65) | 0.464 (0.30 to 0.63) | 0.103 | 2 (null 1.1, 0 to 3; p = 0.349) |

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
