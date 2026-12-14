# Corrections to releases up to 2.1.4

**Issued:** 14 December 2026 · **Applies to:** GitHub releases up to v2.1.4, the matching Zenodo versions of concept DOI 10.5281/zenodo.24364517 (v2.1.4: 10.5281/zenodo.24991932), the PyPI package `shockbridge-sovereign-ops` 2.1.1 to 2.1.4 (whose description still advertises "provable cross-domain operational reliability"), and the scientific working paper of 2 November 2026 (SSRN 7800759).

An internal audit of the code that produced the published results found errors that change the paper's main conclusions. The results listed below are withdrawn. They are superseded by the real-data validation in [`results/darp_real_validation.md`](results/darp_real_validation.md), which is generated from pinned public data; no generated signal is used as data.

## Withdrawn results

| Published claim | What the code actually did | Status |
|---|---|---|
| Each sector evaluated on its native data (cross-sector tables, Airy vs Haar ratios, SEES scores) | Aerospace, energy and defense results came from generated sine-plus-noise signals (`scripts/run_cross_sector_validation.py`); only the financial sector used real data | Withdrawn; script removed |
| 6/6 pairwise transfers validated after SACP | The final SACP step blended every threshold toward a common geometric mean and raised an error if any pair stayed more than 15% apart, so Pillar 4 passed by construction | Withdrawn; SACP removed |
| Decision envelope distributes identically across domains (CDTV Pillar 1) | Outcome counts were built from the labels and fixed fractions, not from the decision engine | Withdrawn |
| Provenance chain verified end to end (CDTV Pillar 5) | The flag was set to true by the script | Withdrawn |
| Regime tracking with CUSUM (ASRD) | CUSUM parameters meant for standardised data were applied to raw divergence values bounded by ln 2; no alarm was possible, so Pillars 2 and 3 compared zero with zero | Fixed: two-sided CUSUM on AR(1)-prewhitened residuals standardised from the reference quarter only, monitoring after that quarter, re-anchoring after each alarm; counts compared with a simulated no-change null. On the real series the counts fall below that null, so they carry no evidence of regime change |
| Conformal coverage 0.950 in every sector | Without labels the function returned the nominal level 1 − ε instead of a measurement | Fixed: coverage is now always measured |
| FRED sample 2000 to 2024, including 2008 and 2020 | FRED's S&P 500 series covers only the last ten years; the script took the last 1,024 values of S&P 500 and VIX separately, without date alignment, and defined anomalies from VIX, which was also an input | Replaced. A first replacement (NASDAQCOM with NBER labels from FRED USREC) was itself withdrawn on 14 December 2026: FRED's terms of use prohibit using FRED content to develop or train software or machine-learning systems, and NASDAQCOM requires the copyright holder's pre-approval. The financial sector now uses US Treasury 10-year par yields (US government data) with NBER business cycle dates (copied with attribution) |
| Airy wavelet outperforms Haar by 1.2× to 3.6× | Ratios of raw divergences on generated signals, with 32 Airy bins against 16 Haar bands; not a measure of discrimination | Withdrawn; on real ESA telemetry the calibrated Airy divergence separates anomalous from nominal windows (AUC 0.83 to 0.90) but less well than the Haar baseline (0.89 to 0.94) |
| Defense sector (CICIDS-2017) | Never evaluated on the real dataset | Domain removed |

The working paper also contains smaller errors (Hill estimator formula, compression percentages, figure and table values that disagree, the "compact support" statement for an analytic wavelet). They will be corrected when the paper is rewritten on the real-data results; the withdrawn source is removed from this branch and remains only in the Git history (tags up to `v2.1.4`, and `main` until this branch is merged); see [paper/README.md](paper/README.md).

## What changed in the code

* CICIDS-2017 removed from the registry, contracts, schemas and tests.
* FRED removed. The financial sector (`UST-NBER-v1`) uses the US Treasury Daily Par Yield Curve Rates, 10-year tenor, complete years 1990 to 2025 (36 annual files pinned by SHA-256), and the NBER business cycle peak and trough months, committed in `reference/` with attribution. The signal (log 21-day realised volatility of daily yield changes) was fixed before the Treasury data were analysed and mirrors the earlier NASDAQ signal. The ESA Mission 1 archive is pinned by SHA-256; the EDP files are checked against the publisher's SHA-256.
* CUSUM standardises its input by the standard deviation of the reference residuals (the robust MAD scale understated the spread of heavy-tailed divergences), starts monitoring after the reference block, re-anchors the level after each alarm over a fixed warm-up of 21 samples (earlier drafts used a quarter of the reference length, which capped the number of possible alarms), and reports Siegmund's in-control run length. The expected count with no change comes from simulating the same procedure on an AR(1) null fitted to the reference block with resampled real residuals (`simulate_null_change_point_counts`); on simulated no-change series its p-value rejected 0.7% to 7% at the 5% level.
* `conformal_predict` reports measured coverage, false-alarm rate and anomaly recall; `calibrate_conformal` flags calibrations too small to carry the finite-sample guarantee.
* Airy transform: reflection padding, cone-of-influence trimming, a scale cap so the wavelet fits the window, and Monte Carlo p-values against nominal history, with the fingerprint and the null windows taken from disjoint halves of that history and only from stretches with at most 20% gap-filled samples, the rule applied to the windows that receive a p-value.
* Labels: a 10-minute bin is labelled when any part of it overlaps an annotated interval (earlier drafts could shift a label by one bin when an interval did not start on a bin boundary), and a window containing any ESA Rare Event or Communication Gap point (and no anomaly) is excluded from calibration and evaluation, as the protocol states.
* The real-data governance outcomes come from a per-window rule in the validation script, stated there; the package's `decision_engine.make_decision`, which decides for a whole dataset from labelled metrics, is not used for them.
* EDP: duplicate SCADA timestamps whose readings disagree are set to missing (T01: 10, T06: 5, T07: 6, T11: 11), exact duplicates are kept once, and the failure-log times, which carry no time zone, are read as UTC like the SCADA timestamps.
* New real-data pipeline: `scripts/research/prepare_real_data.py` and `scripts/research/run_darp_real_validation.py`; README tables are rendered from the results file by `scripts/research/render_results.py`.
* Removed: `run_cross_sector_validation.py`, `run_real_data_validation.py`, `run_sacp_validation.py`, `run_empirical_demo.py`, the result figures built from withdrawn runs (in `figures/`, `docs/figures/` and the arXiv package), the compiled and source working paper, the technical report, the arXiv and Zenodo deposit guides, and the example that printed hard-coded transfer results. The project status page (`docs/dashboard.html`) now shows only the withdrawal notice and links. Historical release notes carry a banner.

## What the real data show

See [`results/darp_real_validation.md`](results/darp_real_validation.md). In short:

* The baseline detector finds 61% to 82% of the ESA anomaly events in the test period at a 2.8% to 4.1% false-alarm rate.
* The calibrated Airy divergence separates anomalous from nominal ESA windows (AUC 0.83 to 0.90), but less well than the Haar baseline (0.89 to 0.94) on every channel. An earlier draft of this notice reported Airy AUCs of 0.32 to 0.45. That came from a contaminated nominal reference: anomaly labels could be placed one 10-minute bin late, so anomalous samples could enter the "nominal" history, and long gaps in that history were filled by linear interpolation. Correcting either problem alone restores the result (on channel 41 the AUC is 0.43 with both problems, 0.84 with only the gap rule, 0.85 with only the label fix, and 0.86 with both).
* The Airy p-value rejects 2.7% to 5.5% of nominal ESA test windows at the 5% level, 0.6% to 5.9% on EDP and 3.4% on the Treasury series; the p-values are valid only when test windows resemble the calibration history.
* A threshold calibrated on ESA channel 41 keeps its false-alarm rate on the other five channels of the same subsystem. Thresholds do not reliably carry over between turbines or sectors: 2 of 3 turbine pairs and 3 of 6 sector pairs exceed the tolerance of ε + δ = 0.10.
* The governance rule as configured does not improve decisions over the raw detector. On ESA a supported alert (detector and Airy agree) lowers the false-alarm rate from 2.8%–4.1% to 0.6%–1.4%, but catches only 11% to 18% of events instead of 61% to 82%, and its precision (0.08 to 0.21) is lower than the detector's (0.26 to 0.34) on every channel. The operating-range abstention withholds a decision on 41% to 67% of ESA test windows because the telemetry drifts over the 14-year mission. Rolling recalibration is needed before any claim that the governance layer improves decisions.
* EDP and the Treasury series have too few labelled events for firm conclusions (Treasury: 13 recession windows from 3 recessions in the test period); no spectral method ranks their anomalous windows above nominal ones with confidence. On the Treasury series the raw detector flags 1 of the 3 test-period recessions.
* ASRD finds 9 to 16 change points per ESA channel, fewer than the same procedure produces on average on AR(1) series with no change (29 to 31), so the AR(1) null does not describe these series well and the counts carry no evidence of regime change either way. No EDP or Treasury series shows more change points than its null at the 20% level.
* Calibration windows are cleaned with the ground-truth labels, so all figures are an upper bound for a label-free deployment.
* The protocol was revised during four internal audit rounds after results had been seen (each revision is recorded above); the evaluation is not pre-registered.

Unit tests and the API quickstarts use seeded example signals with known ground truth; they are labelled as such and never reported as results.

## Contact

Rodolfo Pereira, ShockBridge Pulse Research Lab · rolffcoelho@hotmail.com
