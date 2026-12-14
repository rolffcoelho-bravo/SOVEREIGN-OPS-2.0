# DARP real-data validation

Protocol: chronological split (30% calibration), conformal epsilon = 0.05, spectral alpha = 0.05, 199 null windows, seed 20261213, package 2.1.4. Synthetic data used: no.

**Detection quality on test windows** (precision / window recall / false-alarm rate / event recall)

| Asset | Test windows (anomalous / nominal) | Events | Raw detector | DARP supported alert | DARP alert or investigate | Abstained or blocked |
|---|---|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 68 / 3484 | 51 | 0.318 / 0.735 / 0.031 / 0.667 | 0.000 / 0.000 / 0.001 / 0.000 | 0.070 / 0.692 / 0.082 / 0.231 | 2091 of 3580 |
| ESA-AD-v2: channel_42 | 67 / 3485 | 50 | 0.263 / 0.672 / 0.036 / 0.605 | 0.000 / 0.000 / 0.000 / 0.000 | 0.065 / 0.556 / 0.068 / 0.263 | 1456 of 3580 |
| ESA-AD-v2: channel_43 | 67 / 3485 | 50 | 0.296 / 0.836 / 0.038 / 0.816 | 0.000 / 0.000 / 0.002 / 0.000 | 0.033 / 1.000 / 0.177 / 0.184 | 2406 of 3580 |
| ESA-AD-v2: channel_44 | 67 / 3485 | 50 | 0.304 / 0.761 / 0.034 / 0.711 | 0.250 / 0.062 / 0.002 / 0.026 | 0.078 / 0.750 / 0.089 / 0.316 | 1955 of 3580 |
| ESA-AD-v2: channel_45 | 67 / 3485 | 50 | 0.259 / 0.746 / 0.041 / 0.711 | 0.000 / 0.000 / 0.001 / 0.000 | 0.063 / 0.667 / 0.090 / 0.263 | 1893 of 3580 |
| ESA-AD-v2: channel_46 | 66 / 3486 | 49 | 0.279 / 0.758 / 0.037 / 0.703 | 0.000 / 0.000 / 0.003 / 0.000 | 0.043 / 0.786 / 0.139 / 0.297 | 1769 of 3580 |
| EDP-SCADA-v2: T01 | 8 / 503 | 2 | 0.000 / 0.000 / 0.156 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.246 / 0.000 | 376 of 511 |
| EDP-SCADA-v2: T06 | 40 / 471 | 8 | 0.000 / 0.000 / 0.044 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.144 / 0.000 | 366 of 511 |
| EDP-SCADA-v2: T07 | 33 / 478 | 7 | 0.000 / 0.000 / 0.051 / 0.000 | n/a / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.079 / 0.000 | 378 of 511 |
| EDP-SCADA-v2: T11 | 24 / 488 | 4 | 0.143 / 0.167 / 0.055 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.077 / 0.250 / 0.078 / 0.333 | 354 of 512 |
| FRED-MARKET-v1: NASDAQCOM | 12 / 91 | 4 | 0.500 / 0.167 / 0.022 / 0.333 | n/a / 0.000 / 0.000 / 0.000 | 0.111 / 0.091 / 0.089 / 0.333 | 2 of 103 |

**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; nominal rejection rate of the Airy p-value at alpha = 0.05)

| Asset | Airy AUC | Haar AUC | Airy nominal rejection rate | ASRD change points |
|---|---|---|---|---|
| ESA-AD-v2: channel_41 | 0.542 | 0.882 | 0.049 | 749 |
| ESA-AD-v2: channel_42 | 0.613 | 0.888 | 0.023 | 580 |
| ESA-AD-v2: channel_43 | 0.288 | 0.930 | 0.111 | 720 |
| ESA-AD-v2: channel_44 | 0.351 | 0.894 | 0.052 | 662 |
| ESA-AD-v2: channel_45 | 0.512 | 0.912 | 0.039 | 798 |
| ESA-AD-v2: channel_46 | 0.639 | 0.903 | 0.097 | 547 |
| EDP-SCADA-v2: T01 | 0.564 | 0.271 | 0.007 | 9 |
| EDP-SCADA-v2: T06 | 0.438 | 0.574 | 0.081 | 13 |
| EDP-SCADA-v2: T07 | 0.524 | 0.557 | 0.022 | 18 |
| EDP-SCADA-v2: T11 | 0.325 | 0.528 | 0.036 | 15 |
| FRED-MARKET-v1: NASDAQCOM | 0.377 | 0.627 | 0.066 | 12 |

**Threshold portability** (false-alarm rate of the source threshold on the target's nominal test windows; tolerance epsilon + delta)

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
