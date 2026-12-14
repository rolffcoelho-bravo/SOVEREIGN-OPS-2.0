# Corrections to releases up to 2.1.4

**Issued:** 14 December 2026 · **Applies to:** GitHub releases up to v2.1.4, the matching Zenodo versions of DOI 10.5281/zenodo.24364517, and the scientific working paper of 2 November 2026 (SSRN 7800759).

An internal audit of the code that produced the published results found errors that change the paper's main conclusions. The results listed below are withdrawn. They are superseded by the real-data validation in [`results/darp_real_validation.md`](results/darp_real_validation.md), which is generated from pinned public data with no synthetic input.

## Withdrawn results

| Published claim | What the code actually did | Status |
|---|---|---|
| Each sector evaluated on its native data (cross-sector tables, Airy vs Haar ratios, SEES scores) | Aerospace, energy and defense results came from generated sine-plus-noise signals (`scripts/run_cross_sector_validation.py`); only the financial sector used real data | Withdrawn; script removed |
| 6/6 pairwise transfers validated after SACP | The final SACP step blended every threshold toward a common geometric mean and raised an error if any pair stayed more than 15% apart, so Pillar 4 passed by construction | Withdrawn; SACP removed |
| Decision envelope distributes identically across domains (CDTV Pillar 1) | Outcome counts were built from the labels and fixed fractions, not from the decision engine | Withdrawn |
| Provenance chain verified end to end (CDTV Pillar 5) | The flag was set to true by the script | Withdrawn |
| Regime tracking with CUSUM (ASRD) | CUSUM parameters meant for standardised data were applied to raw divergence values bounded by ln 2; no alarm was possible, so Pillars 2 and 3 compared zero with zero | Fixed: the series is now standardised |
| Conformal coverage 0.950 in every sector | Without labels the function returned the nominal level 1 − ε instead of a measurement | Fixed: coverage is now always measured |
| FRED sample 2000 to 2024, including 2008 and 2020 | FRED's S&P 500 series covers only the last ten years; the script took the last 1,024 values of S&P 500 and VIX separately, without date alignment, and defined anomalies from VIX, which was also an input | Replaced: NASDAQCOM and VIX, date-aligned, labels from NBER recession months (USREC) |
| Airy wavelet outperforms Haar by 1.2× to 3.6× | Ratios of raw divergences on generated signals, with 32 Airy bins against 16 Haar bands; not a measure of discrimination | Withdrawn; on real ESA telemetry the calibrated Airy divergence does not outperform Haar |
| Defense sector (CICIDS-2017) | Never evaluated on the real dataset | Domain removed |

Smaller errors in the working paper (Hill estimator formula, compression percentages, figure and table values that disagree, the "compact support" statement for an analytic wavelet) are corrected in the paper revision.

## What changed in the code

* CICIDS-2017 removed from the registry, contracts, schemas and tests.
* FRED snapshot (NASDAQCOM, VIXCLS, USREC) and the ESA Mission 1 archive pinned by SHA-256 in `DATASET_REGISTRY.json`; the EDP files are checked against the publisher's SHA-256.
* CUSUM standardises its input and reports Siegmund's in-control run length.
* `conformal_predict` reports measured coverage, false-alarm rate and anomaly recall.
* Airy transform: reflection padding, cone-of-influence trimming, a scale cap so the wavelet fits the window, and Monte Carlo p-values against nominal history.
* New real-data pipeline: `scripts/research/prepare_real_data.py` and `scripts/research/run_darp_real_validation.py`; README tables are rendered from the results file by `scripts/research/render_results.py`.
* Removed: `run_cross_sector_validation.py`, `run_real_data_validation.py`, `run_sacp_validation.py`, and the figures built from their output.

## What the real data show

See [`results/darp_real_validation.md`](results/darp_real_validation.md). In short: the baseline detector finds most ESA anomaly events at about a 3 to 4% false-alarm rate; the public single-taper Airy evidence is weak on ESA telemetry; a threshold calibrated on one ESA channel keeps its false-alarm rate on the other five channels of the same subsystem, but thresholds do not reliably carry over between turbines or sectors: 2 of 3 turbine pairs and 3 of 6 sector pairs exceed the tolerance of ε + δ = 0.10. The governance rule as configured in this release adds no value over the raw detector on these data: on ESA its supported alerts are almost never issued, and the operating-range abstention withholds a decision on more than 40% of ESA test windows because the telemetry drifts over the 14-year mission. Rolling recalibration is needed before any claim that the governance layer improves decisions. Unit tests still use seeded fixtures with known ground truth; those fixtures are never reported as results.

## Contact

Rodolfo Pereira, ShockBridge Pulse Research Lab · rolffcoelho@hotmail.com
