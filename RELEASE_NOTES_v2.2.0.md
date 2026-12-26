# SOVEREIGN-OPS 2.2.0: DARP on real data only

This release replaces every empirical result of releases up to 2.1.4. Those results are withdrawn: three of their four sectors used generated signals, and the cross-sector transfer result was forced by a calibration step. The full account is in [CORRECTIONS.md](CORRECTIONS.md).

## What DARP does

DARP (Domain-Aware Reliability Protocol) sits on top of an existing detector and decides what its output is worth: alert, investigate, no alert, or abstain when the evidence does not support a decision.

## Results on real data

On spacecraft telemetry (ESA Mission 1, six channels), compared with the raw detector:

* 4 to 10 false alarms per 1,000 normal windows, down from 28 to 41;
* 57% to 77% of alerts are real anomalies, up from 26% to 34%;
* 39% to 68% of anomaly events found, against 61% to 82%.

A detector tuned with hindsight to the same false-alarm rate performs about as well; DARP gets there without seeing the test labels. Energy (EDP wind turbines) and finance (US Treasury yields with NBER recession labels) have too few labelled events for firm conclusions. Fixed thresholds do not reliably carry over between sectors. Full tables: [results/darp_real_validation.md](results/darp_real_validation.md).

## Changes

* All results come from pinned public data with verified checksums; generated signals are used only in unit tests and API examples.
* SACP and the CICIDS-2017 and FRED sectors are removed. CDTV checks are reported as diagnostics, not as proof of transfer.
* Airy transform: reflection padding, cone-of-influence trimming, a window-length scale cap and Monte Carlo p-values against normal history.
* Conformal prediction reports measured coverage and false-alarm rates.
* Regime tracking uses standardised, prewhitened CUSUM with a simulated no-change reference.
* Dashboard and result tables are generated from the results file.
* R interface 0.2.0 with help pages and a corrected quickstart vignette.

## Upgrade

`pip install --upgrade "shockbridge-sovereign-ops>=2.2.0"`

© 2026 Rodolfo Pereira / ShockBridge Pulse Research Lab
