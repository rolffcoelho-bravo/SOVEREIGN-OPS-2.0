# DARP real-data validation

Protocol: chronological split (30% calibration), conformal epsilon = 0.05, spectral alpha = 0.05, 199 null windows, seed 20261213, pre-release of 2.2.0 (branch fix/real-data-integrity). Synthetic data used: no. Calibration windows are cleaned with the ground-truth labels, so these figures are an upper bound for a label-free deployment.

**Detection quality on test windows** (precision / window recall / false-alarm rate / event recall). Every column is computed on all labelled test windows; a window that DARP abstains on or blocks, or that has no detector score, counts as no alert.

| Asset | Test windows (anomalous / nominal) | Events in test | Raw detector | DARP supported alert | DARP alert or investigate | Abstained or blocked |
|---|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3484 | 39 | 0.318 / 0.735 / 0.031 / 0.667 | 0.000 / 0.000 / 0.001 / 0.000 | 0.071 / 0.132 / 0.034 / 0.231 | 2091 of 3580 |
| ESA-AD-v2: channel_42 | 67 / 3485 | 38 | 0.263 / 0.672 / 0.036 / 0.605 | 0.000 / 0.000 / 0.000 / 0.000 | 0.053 / 0.149 / 0.051 / 0.263 | 1456 of 3580 |
| ESA-AD-v2: channel_43 | 67 / 3485 | 38 | 0.296 / 0.836 / 0.038 / 0.816 | 0.000 / 0.000 / 0.001 / 0.000 | 0.035 / 0.104 / 0.056 / 0.184 | 2406 of 3580 |
| ESA-AD-v2: channel_44 | 67 / 3485 | 38 | 0.304 / 0.761 / 0.034 / 0.711 | 0.000 / 0.000 / 0.001 / 0.000 | 0.085 / 0.179 / 0.037 / 0.316 | 1955 of 3580 |
| ESA-AD-v2: channel_45 | 67 / 3485 | 38 | 0.259 / 0.746 / 0.041 / 0.711 | 0.000 / 0.000 / 0.001 / 0.000 | 0.068 / 0.149 / 0.039 / 0.263 | 1893 of 3580 |
| ESA-AD-v2: channel_46 | 66 / 3486 | 37 | 0.279 / 0.758 / 0.037 / 0.703 | 0.000 / 0.000 / 0.001 / 0.000 | 0.039 / 0.167 / 0.077 / 0.297 | 1769 of 3580 |
| EDP-SCADA-v2: T01 | 8 / 503 | 1 | 0.000 / 0.000 / 0.095 / 0.000 | 0.000 / 0.000 / 0.004 / 0.000 | 0.000 / 0.000 / 0.089 / 0.000 | 377 of 511 |
| EDP-SCADA-v2: T06 | 40 / 471 | 5 | 0.000 / 0.000 / 0.025 / 0.000 | 0.000 / 0.000 / 0.002 / 0.000 | 0.000 / 0.000 / 0.062 / 0.000 | 367 of 511 |
| EDP-SCADA-v2: T07 | 33 / 478 | 5 | 0.000 / 0.000 / 0.031 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.019 / 0.000 | 378 of 511 |
| EDP-SCADA-v2: T11 | 24 / 488 | 3 | 0.143 / 0.125 / 0.037 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.083 / 0.042 / 0.023 / 0.333 | 355 of 512 |
| FRED-MARKET-v1: NASDAQCOM | 12 / 91 | 3 | 0.500 / 0.167 / 0.022 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.091 / 0.083 / 0.110 / 0.333 | 2 of 103 |

**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; nominal rejection rate of the Airy p-value at alpha = 0.05). The intervals treat windows as independent; anomalous windows cluster in events, so true intervals are wider.

| Asset | Anomalous / nominal windows | Airy AUC (95% CI) | Haar AUC (95% CI) | Airy nominal rejection rate | ASRD change points (expected if no change) |
|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3484 | 0.433 (0.37 to 0.50) | 0.882 (0.83 to 0.93) | 0.046 | 13 (21.2) |
| ESA-AD-v2: channel_42 | 67 / 3485 | 0.434 (0.37 to 0.50) | 0.888 (0.84 to 0.94) | 0.042 | 13 (21.2) |
| ESA-AD-v2: channel_43 | 67 / 3485 | 0.431 (0.36 to 0.50) | 0.930 (0.89 to 0.97) | 0.100 | 11 (21.2) |
| ESA-AD-v2: channel_44 | 67 / 3485 | 0.322 (0.27 to 0.38) | 0.894 (0.84 to 0.94) | 0.043 | 12 (21.2) |
| ESA-AD-v2: channel_45 | 67 / 3485 | 0.397 (0.33 to 0.46) | 0.912 (0.87 to 0.96) | 0.030 | 12 (21.2) |
| ESA-AD-v2: channel_46 | 66 / 3486 | 0.449 (0.38 to 0.52) | 0.903 (0.85 to 0.95) | 0.112 | 10 (21.2) |
| EDP-SCADA-v2: T01 | 1 / 139 | 0.496 (0.00 to 1.00) | 0.273 (0.00 to 0.68) | 0.108 | 4 (0.8) |
| EDP-SCADA-v2: T06 | 13 / 135 | 0.418 (0.26 to 0.57) | 0.577 (0.41 to 0.75) | 0.163 | 9 (0.9) |
| EDP-SCADA-v2: T07 | 8 / 137 | 0.533 (0.32 to 0.74) | 0.557 (0.35 to 0.77) | 0.015 | 2 (0.9) |
| EDP-SCADA-v2: T11 | 7 / 166 | 0.322 (0.14 to 0.50) | 0.529 (0.31 to 0.75) | 0.024 | 10 (1.0) |
| FRED-MARKET-v1: NASDAQCOM | 12 / 91 | 0.379 (0.22 to 0.54) | 0.627 (0.45 to 0.81) | 0.088 | 3 (0.6) |

**Threshold portability** (false-alarm rate of the source threshold on the target's nominal test windows that have a detector score; tolerance epsilon + delta)

| Source | Target | Nominal test windows | Realised false-alarm rate | Within tolerance |
|---|---|---|---|---|
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_42 | 3485 | 0.034 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_43 | 3485 | 0.034 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_44 | 3485 | 0.035 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_45 | 3485 | 0.032 | yes |
| ESA-AD-v2:channel_41 | ESA-AD-v2:channel_46 | 3486 | 0.036 | yes |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T06 | 272 | 0.158 | no |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T07 | 294 | 0.156 | no |
| EDP-SCADA-v2:T01 | EDP-SCADA-v2:T11 | 327 | 0.058 | yes |
| ESA-AD-v2:channel_41 | EDP-SCADA-v2:T01 | 308 | 0.808 | no |
| ESA-AD-v2:channel_41 | FRED-MARKET-v1:NASDAQCOM | 91 | 0.549 | no |
| EDP-SCADA-v2:T01 | ESA-AD-v2:channel_41 | 3484 | 0.000 | yes |
| EDP-SCADA-v2:T01 | FRED-MARKET-v1:NASDAQCOM | 91 | 0.000 | yes |
| FRED-MARKET-v1:NASDAQCOM | ESA-AD-v2:channel_41 | 3484 | 0.001 | yes |
| FRED-MARKET-v1:NASDAQCOM | EDP-SCADA-v2:T01 | 308 | 0.344 | no |
