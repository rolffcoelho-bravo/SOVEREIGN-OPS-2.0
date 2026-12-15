# DARP: Domain-Aware Reliability Protocol

**A reliability layer that decides what your detector's output is worth: alert, investigate, no alert, or abstain.**

DARP sits on top of the detection stack you already run. It calibrates scores against normal history, adds spectral evidence, checks data quality and operating range, and returns a structured decision with a provenance record. When the evidence does not support a decision, it says so.

```bash
pip install "shockbridge-sovereign-ops>=2.2.0"
```

```python
import numpy as np
from sovereign_ops import conformal_threshold
from sovereign_ops.conformal import conformal_predict

calibration_scores = np.load("normal_history_scores.npy")  # your detector, normal period
new_scores = np.load("new_scores.npy")

calibration = conformal_threshold(
    calibration_scores,
    dataset_id="ESA-AD-v2",
    model_id="my-detector",
    significance_level=0.05,
)
decision_set = conformal_predict(new_scores, calibration)
```

## What it does on real data

Spacecraft telemetry, ESA Mission 1, six channels, about 3,400 normal and 67 anomalous test windows each:

| | Raw detector | DARP supported alert |
|---|---|---|
| False alarms per 1,000 normal windows | 28 to 41 | 4 to 10 |
| Alerts that are real anomalies | 26 to 34% | 57 to 77% |
| Anomaly events found | 61 to 82% | 39 to 68% |

Fewer false alarms cost some detection. Energy (EDP wind turbines) and finance (US Treasury yields) have too few labelled events for firm conclusions. Full tables, protocol and limits: [results](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/blob/main/results/darp_real_validation.md) and [dashboard](https://rolffcoelho-bravo.github.io/SOVEREIGN-OPS-2.0/dashboard.html).

## Releases up to 2.1.4 carry withdrawn results

Their descriptions advertised "provable cross-domain operational reliability". Three of the four sectors behind that claim used generated signals, and the transfer result was forced by a calibration step. Please upgrade, and read the [corrections notice](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/blob/main/CORRECTIONS.md) before citing any earlier figure.

## Links

[Source](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0) · [Reproduce the results](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/blob/main/REPRODUCING.md) · [Archive, DOI 10.5281/zenodo.24364517](https://doi.org/10.5281/zenodo.24364517) · Apache-2.0

Rodolfo Pereira, ShockBridge Pulse Research Lab · research@shockbridgepulse.com
