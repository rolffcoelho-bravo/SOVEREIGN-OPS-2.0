# DARP real-data validation

Protocol: chronological split (30% calibration), conformal epsilon = 0.05, spectral alpha = 0.05, 199 null windows, seed 20261213, pre-release of 2.2.0 (branch fix/real-data-integrity). Synthetic data used: no. Calibration windows are cleaned with the ground-truth labels, which a deployment cannot do: a label-free calibration would include anomalies, which usually raises the threshold (fewer false alarms and fewer detections) and contaminates the Airy reference, so these figures are not those of a label-free deployment.

**Detection quality on test windows** (precision / window recall / false-alarm rate / event recall). Every column is computed on all labelled test windows; a window that DARP abstains on or blocks, or that has no detector score, counts as no alert. The DARP columns apply the per-window governance rule in `scripts/research/run_darp_real_validation.py`, applied in this order: block when more than 50% of the window is missing; abstain when more than 20% is missing; supported alert when the Cauchy combination of the detector's conformal p-value and the Airy p-value is at most 1%; abstain when the window median is outside the calibrated operating range; investigate when the detector or the Airy p-value fires (including both firing with a fused p-value above 1%); otherwise no alert. The hindsight column moves the detector's threshold, using the test labels, until it makes as many false alarms as the supported alert; a deployment cannot do this. The package's `decision_engine.make_decision` is not used here: it decides for a whole dataset from labelled evaluation metrics, which a deployment does not have.

| Asset | Test windows (anomalous / nominal) | Events in test | Raw detector | DARP supported alert | Detector at the same false-alarm rate (hindsight) | DARP alert or investigate | Abstained or blocked |
|---|---|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3428 | 39 | 0.342 / 0.735 / 0.028 / 0.667 | 0.774 / 0.603 / 0.004 / 0.436 | 0.769 / 0.588 / 0.004 / 0.462 | 0.179 / 0.662 / 0.060 / 0.538 | 2068 of 3580 |
| ESA-AD-v2: channel_42 | 67 / 3429 | 38 | 0.260 / 0.672 / 0.037 / 0.605 | 0.717 / 0.567 / 0.004 / 0.395 | 0.712 / 0.552 / 0.004 / 0.395 | 0.239 / 0.627 / 0.039 / 0.500 | 1442 of 3580 |
| ESA-AD-v2: channel_43 | 67 / 3428 | 38 | 0.287 / 0.836 / 0.041 / 0.816 | 0.725 / 0.746 / 0.006 / 0.684 | 0.721 / 0.731 / 0.006 / 0.684 | 0.217 / 0.761 / 0.054 / 0.711 | 2356 of 3580 |
| ESA-AD-v2: channel_44 | 67 / 3429 | 38 | 0.313 / 0.761 / 0.033 / 0.711 | 0.737 / 0.627 / 0.004 / 0.474 | 0.732 / 0.612 / 0.004 / 0.500 | 0.178 / 0.687 / 0.062 / 0.579 | 1919 of 3580 |
| ESA-AD-v2: channel_45 | 67 / 3428 | 38 | 0.276 / 0.761 / 0.039 / 0.737 | 0.677 / 0.627 / 0.006 / 0.500 | 0.677 / 0.627 / 0.006 / 0.526 | 0.249 / 0.687 / 0.041 / 0.605 | 1851 of 3580 |
| ESA-AD-v2: channel_46 | 66 / 3430 | 37 | 0.292 / 0.758 / 0.035 / 0.703 | 0.566 / 0.712 / 0.010 / 0.622 | 0.571 / 0.727 / 0.010 / 0.676 | 0.189 / 0.742 / 0.061 / 0.676 | 1734 of 3580 |
| EDP-SCADA-v2: T01 | 8 / 503 | 1 | 0.000 / 0.000 / 0.095 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.070 / 0.000 | 377 of 511 |
| EDP-SCADA-v2: T06 | 40 / 471 | 5 | 0.000 / 0.000 / 0.025 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.091 / 0.075 / 0.064 / 0.600 | 367 of 511 |
| EDP-SCADA-v2: T07 | 33 / 478 | 5 | 0.000 / 0.000 / 0.031 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.046 / 0.000 | 378 of 511 |
| EDP-SCADA-v2: T11 | 24 / 488 | 3 | 0.143 / 0.125 / 0.037 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 1.000 / 0.042 / 0.000 / 0.333 | 0.077 / 0.042 / 0.025 / 0.333 | 355 of 512 |
| UST-NBER-v1: 10Y_PAR_YIELD | 13 / 87 | 3 | 0.667 / 0.154 / 0.011 / 0.333 | 0.000 / 0.000 / 0.011 / 0.000 | 0.667 / 0.154 / 0.011 / 0.333 | 0.400 / 0.154 / 0.034 / 0.333 | 28 of 100 |
| UST-NBER-v1: 2Y_PAR_YIELD | 13 / 87 | 3 | 0.000 / 0.000 / 0.057 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.046 / 0.000 | 50 of 100 |
| UST-NBER-v1: 5Y_PAR_YIELD | 13 / 87 | 3 | 0.000 / 0.000 / 0.023 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.057 / 0.000 | 28 of 100 |
| UST-NBER-v1: 10Y_2Y_SPREAD | 13 / 87 | 3 | 0.000 / 0.000 / 0.023 / 0.000 | 0.000 / 0.000 / 0.011 / 0.000 | 0.000 / 0.000 / 0.011 / 0.000 | 0.000 / 0.000 / 0.046 / 0.000 | 19 of 100 |

**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; nominal rejection rate of the Airy p-value at alpha = 0.05). The intervals treat windows as independent; anomalous windows cluster in events, so true intervals are wider.

| Asset | Anomalous / nominal windows | Airy AUC (95% CI) | Haar AUC (95% CI) | Airy nominal rejection rate | ASRD change points (no-change null: mean, 95% range; p) |
|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3428 | 0.886 (0.83 to 0.94) | 0.887 (0.83 to 0.94) | 0.058 | 6 (null 27.4, 15 to 40; p = 1.000) |
| ESA-AD-v2: channel_42 | 67 / 3429 | 0.871 (0.82 to 0.93) | 0.891 (0.84 to 0.94) | 0.021 | 6 (null 25.0, 14 to 37; p = 1.000) |
| ESA-AD-v2: channel_43 | 67 / 3428 | 0.917 (0.87 to 0.96) | 0.933 (0.89 to 0.97) | 0.056 | 6 (null 26.9, 15 to 40; p = 1.000) |
| ESA-AD-v2: channel_44 | 67 / 3429 | 0.885 (0.83 to 0.94) | 0.897 (0.85 to 0.95) | 0.058 | 6 (null 26.9, 14 to 40; p = 1.000) |
| ESA-AD-v2: channel_45 | 67 / 3428 | 0.888 (0.84 to 0.94) | 0.917 (0.87 to 0.96) | 0.019 | 6 (null 26.2, 14 to 40; p = 1.000) |
| ESA-AD-v2: channel_46 | 66 / 3430 | 0.866 (0.81 to 0.92) | 0.906 (0.86 to 0.95) | 0.057 | 6 (null 26.2, 15 to 39; p = 1.000) |
| EDP-SCADA-v2: T01 | 1 / 139 | 0.388 (0.00 to 0.90) | 0.324 (0.00 to 0.78) | 0.029 | 1 (null 1.7, 0 to 5; p = 0.721) |
| EDP-SCADA-v2: T06 | 13 / 135 | 0.630 (0.46 to 0.80) | 0.570 (0.40 to 0.74) | 0.178 | 0 (null 1.4, 0 to 4; p = 1.000) |
| EDP-SCADA-v2: T07 | 8 / 137 | 0.664 (0.45 to 0.88) | 0.556 (0.34 to 0.77) | 0.131 | 2 (null 1.4, 0 to 4; p = 0.441) |
| EDP-SCADA-v2: T11 | 7 / 166 | 0.577 (0.35 to 0.80) | 0.516 (0.30 to 0.74) | 0.024 | 2 (null 1.6, 0 to 5; p = 0.493) |
| UST-NBER-v1: 10Y_PAR_YIELD | 13 / 87 | 0.427 (0.27 to 0.59) | 0.430 (0.27 to 0.59) | 0.057 | 0 (null 0.9, 0 to 3; p = 1.000) |
| UST-NBER-v1: 2Y_PAR_YIELD | 13 / 87 | 0.269 (0.14 to 0.40) | 0.457 (0.29 to 0.62) | 0.046 | 0 (null 1.1, 0 to 3; p = 1.000) |
| UST-NBER-v1: 5Y_PAR_YIELD | 13 / 87 | 0.302 (0.17 to 0.44) | 0.490 (0.32 to 0.66) | 0.057 | 1 (null 0.9, 0 to 3; p = 0.591) |
| UST-NBER-v1: 10Y_2Y_SPREAD | 13 / 87 | 0.356 (0.21 to 0.50) | 0.467 (0.30 to 0.63) | 0.046 | 2 (null 0.7, 0 to 2; p = 0.200) |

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
