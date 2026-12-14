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
| Regime tracking with CUSUM (ASRD) | CUSUM parameters meant for standardised data were applied to raw divergence values bounded by ln 2; no alarm was possible, so Pillars 2 and 3 compared zero with zero | Fixed: two-sided CUSUM on AR(1)-prewhitened residuals standardised from the reference quarter only, monitoring after that quarter, re-anchoring after each alarm; counts compared with a simulated no-change null |
| Conformal coverage 0.950 in every sector | Without labels the function returned the nominal level 1 − ε instead of a measurement | Fixed: coverage is now always measured |
| FRED sample 2000 to 2024, including 2008 and 2020 | FRED's S&P 500 series covers only the last ten years; the script took the last 1,024 values of S&P 500 and VIX separately, without date alignment, and defined anomalies from VIX, which was also an input | Replaced: NASDAQCOM and VIX, date-aligned, labels from NBER recession months (USREC) |
| Airy wavelet outperforms Haar by 1.2× to 3.6× | Ratios of raw divergences on generated signals, with 32 Airy bins against 16 Haar bands; not a measure of discrimination | Withdrawn; on real ESA telemetry the calibrated Airy divergence separates anomalous from nominal windows (AUC 0.81 to 0.88) but less well than the Haar baseline (0.89 to 0.94) |
| Defense sector (CICIDS-2017) | Never evaluated on the real dataset | Domain removed |

The working paper also contains smaller errors (Hill estimator formula, compression percentages, figure and table values that disagree, the "compact support" statement for an analytic wavelet). They will be corrected when the paper is rewritten on the real-data results; the withdrawn source is kept only at tag `v2.1.4` (see [paper/README.md](paper/README.md)).

## What changed in the code

* CICIDS-2017 removed from the registry, contracts, schemas and tests.
* FRED files (NASDAQCOM, VIXCLS, USREC) pinned by SHA-256 and by date-bounded download URLs, and the ESA Mission 1 archive pinned by SHA-256, in `DATASET_REGISTRY.json`; the EDP files are checked against the publisher's SHA-256. NASDAQCOM and VIXCLS are copyrighted by their sources, so the registry no longer labels the FRED set public domain and no FRED file is redistributed.
* CUSUM standardises its input, starts monitoring after the reference block, and reports Siegmund's in-control run length. Because samples after each alarm are used to re-anchor and are not monitored, length / ARL0 overstates the false alarms expected with no change; the expected count now comes from simulating the same procedure on an AR(1) null fitted to the reference block (`simulate_null_change_point_counts`).
* `conformal_predict` reports measured coverage, false-alarm rate and anomaly recall; `calibrate_conformal` flags calibrations too small to carry the finite-sample guarantee.
* Airy transform: reflection padding, cone-of-influence trimming, a scale cap so the wavelet fits the window, and Monte Carlo p-values against nominal history, with the fingerprint and the null windows taken from disjoint halves of that history and only from stretches with at most 20% gap-filled samples, the rule applied to the windows that receive a p-value.
* Window labels: a window containing any ESA Rare Event or Communication Gap point (and no anomaly) is excluded from calibration and evaluation, as the protocol states; earlier drafts excluded it only when more than half of it was affected.
* The real-data governance outcomes come from a per-window rule in the validation script, stated there; the package's `decision_engine.make_decision`, which decides for a whole dataset from labelled metrics, is not used for them.
* EDP: duplicate SCADA timestamps whose readings disagree are set to missing (T01: 10, T06: 5, T07: 6, T11: 11), exact duplicates are kept once, and the failure-log times, which carry no time zone, are read as UTC like the SCADA timestamps.
* New real-data pipeline: `scripts/research/prepare_real_data.py` and `scripts/research/run_darp_real_validation.py`; README tables are rendered from the results file by `scripts/research/render_results.py`.
* Removed: `run_cross_sector_validation.py`, `run_real_data_validation.py`, `run_sacp_validation.py`, `run_empirical_demo.py`, the result figures built from withdrawn runs (in `figures/`, `docs/figures/` and the arXiv package), the compiled and source working paper, the technical report, the arXiv and Zenodo deposit guides, and the example that printed hard-coded transfer results. The project status page (`docs/dashboard.html`) now shows only the withdrawal notice and links. Historical release notes carry a banner.

## What the real data show

See [`results/darp_real_validation.md`](results/darp_real_validation.md). In short:

* The baseline detector finds 61% to 82% of the ESA anomaly events in the test period at a 2.8% to 4.1% false-alarm rate.
* The calibrated Airy divergence separates anomalous from nominal ESA windows (AUC 0.81 to 0.88), but less well than the Haar baseline (0.89 to 0.94) on every channel. An earlier draft of this notice reported Airy AUCs of 0.32 to 0.45; that was an artefact of building the nominal fingerprint and null from history in which long gaps had been filled by linear interpolation, and it disappears when those stretches are excluded (on channel 41 the AUC moves from 0.43 to 0.84 with that change alone).
* The Airy p-value rejects 3.5% to 6.7% of nominal ESA test windows at the 5% level, 0.6% to 5.9% on EDP and 8.8% on FRED; the p-values are valid only when test windows resemble the calibration history.
* A threshold calibrated on ESA channel 41 keeps its false-alarm rate on the other five channels of the same subsystem. Thresholds do not reliably carry over between turbines or sectors: 2 of 3 turbine pairs and 3 of 6 sector pairs exceed the tolerance of ε + δ = 0.10.
* The governance rule as configured does not improve decisions over the raw detector. On ESA a supported alert (detector and Airy agree) lowers the false-alarm rate from 2.8%–4.1% to 0.6%–0.9%, but catches only 8% to 18% of events instead of 61% to 82%, and its precision (0.10 to 0.24) is not higher than the detector's (0.26 to 0.34). The operating-range abstention withholds a decision on 41% to 67% of ESA test windows because the telemetry drifts over the 14-year mission. Rolling recalibration is needed before any claim that the governance layer improves decisions.
* EDP and FRED have too few labelled events for firm conclusions; no spectral method ranks their anomalous windows above nominal ones with confidence.
* ASRD finds 9 to 11 change points per ESA channel, while the same procedure produces 11.2 to 11.9 on average on series with no change; no asset shows more change points than its no-change null at the 20% level, so these counts carry no evidence of regime change.
* Calibration windows are cleaned with the ground-truth labels, so all figures are an upper bound for a label-free deployment.
* The protocol was revised during three internal audit rounds after results had been seen (each revision is recorded above); the evaluation is not pre-registered.

Unit tests and the API quickstarts use seeded example signals with known ground truth; they are labelled as such and never reported as results.

## Contact

Rodolfo Pereira, ShockBridge Pulse Research Lab · rolffcoelho@hotmail.com
