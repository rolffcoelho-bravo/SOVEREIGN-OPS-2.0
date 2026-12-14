<div align="center">

# SOVEREIGN OPS 2.0

### Domain-Aware Reliability Protocol (DARP)

**A Reliability Framework with Structured Abstention, Evaluated on Real Data**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24364517.svg)](https://doi.org/10.5281/zenodo.24364517)
[![Working Paper](https://img.shields.io/badge/Working%20Paper-results%20withdrawn-red.svg)](CORRECTIONS.md)
[![CI](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/actions/workflows/ci.yml/badge.svg)](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/actions)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen.svg)](#development-status)
[![mypy](https://img.shields.io/badge/mypy-strict-blue.svg)](#technology-stack)
[![Contracts](https://img.shields.io/badge/contracts-frozen%20Pydantic-purple.svg)](#architecture)
[![Sectors](https://img.shields.io/badge/real%20data-3%20sectors-orange.svg)](#validation-on-real-data)

<br>

[**Corrections**](CORRECTIONS.md) ·
[**Real-Data Results**](results/darp_real_validation.md) ·
[**Quick Start**](#quick-start) ·
[**Docker**](#docker-deployment) ·
[**Validation**](#validation-on-real-data)

</div>

<br>

---

## What is Sovereign Ops?

Mission-critical telemetry systems (spacecraft housekeeping, wind-turbine SCADA, financial market feeds) share a structural problem: operational systems produce scores, but operators need **decisions**. They especially need to know when the system **should not decide** because data quality, evidence coverage, or regime novelty renders any conclusion unreliable.

**Sovereign Ops** implements the **Domain-Aware Reliability Protocol (DARP)**: a shared governance layer for alerting, abstention, and evidence synthesis across physically distinct telemetry domains. From release 2.2.0 it is evaluated on **real data only** from three sectors: aerospace (ESA Mission 1 telemetry), energy (EDP wind-turbine SCADA) and financial markets (US Treasury 2-, 5- and 10-year par yields and the 10-year minus 2-year spread, with NBER recession labels). Read [CORRECTIONS.md](CORRECTIONS.md) before citing any earlier result.

> **The key contribution is not another detector.** It is a reliability framework that separates *what is shared* (contracts, abstention vocabulary, evaluation protocol, provenance) from *what must remain domain-specific* (preprocessing, physical models, event definitions), and measures, on real data, when that separation transfers and when it does not.

<br>

<div align="center">

```mermaid
flowchart LR
    A["Raw Telemetry"] --> B["Domain Parser"]
    B --> C["Quality Profiler"]
    C --> D{"DARP\nDecision\nEngine"}
    D -->|"P1"| E["BLOCK"]
    D -->|"P2"| F["DEGRADE"]
    D -->|"P3"| G["ABSTAIN"]
    D -->|"P4"| H["ALERT"]
    D -->|"P5"| I["INVESTIGATE"]
    
    style D fill:#1a3a5c,stroke:#4a9eff,color:#fff
    style E fill:#4d1414,stroke:#ef4444,color:#fff
    style F fill:#4d3c08,stroke:#eab308,color:#fff
    style G fill:#302a08,stroke:#c98500,color:#fff
    style H fill:#0d3d22,stroke:#22c55e,color:#fff
    style I fill:#2d1d5e,stroke:#8b5cf6,color:#fff
```

</div>

## Five-Outcome Decision Envelope

Every decision flows through a priority-ordered taxonomy. The system never produces a bare anomaly score; it returns one of five typed outcomes with full provenance:

| Priority | Outcome | Meaning |
|:---:|---|---|
| **P1** | `BLOCK_DATA_INTEGRITY` | Source provenance or hash verification failed. Halt. |
| **P2** | `DEGRADED_SERVICE` | Upstream component unavailable. Degrade gracefully. |
| **P3** | `ABSTAIN_INSUFFICIENT_EVIDENCE` | Data quality or coverage too low to decide. Abstain. |
| **P4** | `SUPPORTED_ALERT` | Evidence supports anomaly investigation. Actionable. |
| **P5** | `INVESTIGATE` | Mixed evidence. Human review warranted. |

Each decision carries typed evidence citations, model provenance hashes, and an explicit abstention reason when applicable. The real-data validation below applies this vocabulary per test window through a rule stated in `scripts/research/run_darp_real_validation.py`, plus a `NO_ALERT` label when no evidence fires; it does not run the package decision engine, which decides for a whole dataset from labelled metrics.

## Why This Matters

A turbine SCADA system with 40% missing data should return `ABSTAIN_INSUFFICIENT_EVIDENCE`, not a low-confidence alert that an operator might act on. A financial market feed during a regime transition should flag `INVESTIGATE`, not silently apply thresholds calibrated under different volatility conditions.

Standard anomaly detectors give you a score. DARP gives you a **verdict with an audit trail**: what evidence supports it, what evidence was missing, and whether the system had enough information to decide at all.

<br>

---

## Airy Wavelet Spectral Analysis

The spectral engine uses the **Airy wavelet**, the generalized Morse wavelet with β = 3 and γ = 3 (Lilly and Olhede, 2009). From release 2.2.0 the transform pads by reflection, discards coefficients inside the cone of influence, caps the largest scale so the wavelet fits inside the window, and reports divergences as **Monte Carlo p-values against nominal history** (`AiryNullModel`, `airy_divergence_pvalue`; given a mask of observed samples, reference and null windows are drawn only from stretches with at most 20% gap-filled samples, as the validation does) instead of raw Jensen-Shannon values, which have no common meaning across domains or transforms.

Earlier releases compared raw Airy and Haar divergences on generated signals and reported a 1.2× to 3.6× Airy advantage. Those generated signals are not evidence and the claim is withdrawn. The real-data comparison is in the validation section below. Both transforms use a 16-band frequency partition (the Airy bands start at the lowest frequency a wavelet within the window-length cap can resolve; the Haar bands start at zero) and the same reference blocks (release 2.2.0 corrected an Airy scale grid that barely covered the upper part of the band). On ESA telemetry the calibrated Airy divergence separates anomalous from nominal windows with AUC 0.87 to 0.92, slightly below the Haar baseline (0.89 to 0.93; the confidence intervals overlap on every channel). On the Treasury series neither method separates recession windows from expansion windows better than chance; on the 2-year and 5-year yields the Airy AUC is nominally below 0.5 (window-level intervals; only 3 recessions) (recession windows look more like the nominal fingerprint than expansion windows do).

<br>

---

## Validation on Real Data

All numbers below are generated by `scripts/research/run_darp_real_validation.py` from hash-pinned public data and copied into this section by `scripts/research/render_results.py`. No generated signal is used as data. The only simulation is the parametric bootstrap that gives the change-point no-change null, which resamples residuals of the real series; its size is checked on simulated series in [`docs/method_checks/`](docs/method_checks/README.md), which holds no results.

<!-- REAL-RESULTS:START -->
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
<!-- REAL-RESULTS:END -->

<br>

---

## Methodology

SOVEREIGN OPS combines four groups of established methods, implemented with NumPy and SciPy (no dedicated wavelet or signal-processing library). No novelty is claimed for the combination, and the real-data results do not yet show that it improves decisions (see [CORRECTIONS.md](CORRECTIONS.md)).

### I. 5-Layer Confirmatory Evaluation (G5)

A non-parametric confirmatory evaluation pipeline combining five statistical layers:

| Layer | Method | Purpose |
|:---:|---|---|
| L1 | Wilcoxon signed-rank test | Non-parametric paired comparison |
| L2 | Holm-Bonferroni correction | Step-down family-wise error rate control |
| L3 | Cliff's delta | Non-parametric ordinal effect size [-1, +1] |
| L4 | BCa bootstrap confidence intervals | Bias-corrected intervals (10,000 resamples) |
| L5 | Kendall's W | Rank concordance across chronological splits |

All five layers produce immutable Pydantic contracts that carry SHA-256 digests of their inputs.

### II. Spectral-Entropic Evidence Synthesis (SEES, G7)

A four-component evidence synthesis framework that fuses signal-theoretic, information-theoretic, and uncertainty-aware evidence into a single auditable reliability score.

<div align="center">

```mermaid
flowchart TD
    TS["Time-Series Data"] --> P1["<b>P1: Airy Wavelet</b><br/>GMW β=3, γ=3"]
    RES["Residuals"] --> P2["<b>P2: Rényi Entropy</b><br/>α-spectrum profiling"]
    NC["Nonconformity Scores"] --> P3["<b>P3: Conformal</b><br/>Distribution-free"]
    P1 --> |"Spectral"| P4["<b>P4: Dempster-Shafer</b><br/>Evidence Fusion"]
    P2 --> |"Entropy"| P4
    P3 --> |"Conformal"| P4
    P4 --> SEES["<b>SEES Score</b><br/>Pl(anomaly)"]
    
    style P1 fill:#083d4d,stroke:#06b6d4,color:#e8eaf0
    style P2 fill:#401040,stroke:#c060e0,color:#e8eaf0
    style P3 fill:#2d1d5e,stroke:#8b5cf6,color:#e8eaf0
    style P4 fill:#0a3020,stroke:#22c55e,color:#e8eaf0
    style SEES fill:#1a3a5c,stroke:#4a9eff,color:#e8eaf0
```

</div>

Each asset receives a structural label (`spectral_dominant`, `entropic_dominant`, `joint_dominant`, or `ambiguous`) that records which evidence source dominated the fused score. The entropy and spectral scores inside SEES are not calibrated against a null (unlike `AiryNullModel`): two independent samples of the same Gaussian noise already reach the maximum entropy score, so the SDK example below labels pure noise `entropic_dominant`. SEES scores are not used for any published result.

<div align="center">
<img src="figures/sees_pipeline.png" alt="SEES Pipeline: Four-component spectral-entropic evidence synthesis" width="800">
</div>

*Figure: SEES evidence synthesis pipeline. Airy wavelet spectral analysis, Rényi entropy profiling, conformal prediction, and Dempster-Shafer fusion.*

### III. Adaptive Spectral Regime Detection (ASRD, G8)

A four-component sequential regime detection framework that extends SEES from static analysis to temporal tracking (run on historical data only):

| Pillar | Method | Key Property |
|---|---|---|
| **Spectral Tracking** | Sliding-window Jensen-Shannon divergence on Airy scalograms | Continuous spectral evolution monitoring |
| **Change-Point Detection** | Two-sided CUSUM on AR(1)-prewhitened residuals, re-anchored after each alarm | Flags sustained spectral shifts; counts are compared with a simulated no-change null |
| **Regime Classification** | Entropy-signature PAM clustering with silhouette validation | Unsupervised regime discovery |
| **Regime-Conditioned Scoring** | Per-regime split-conformal calibration | Marginal coverage within a regime if calibration and test data are exchangeable within it |

### IV. Cross-Domain Transfer Validation (CDTV, G9)

A five-pillar statistical comparison of two domains. From release 2.2.0 the pillars are reported as **diagnostics only**: a pillar that passes because a test failed to reject equality is not evidence of transfer, and earlier releases fed Pillars 1 and 5 with fixed values (see [CORRECTIONS.md](CORRECTIONS.md)).

| Pillar | Method | What it reports (diagnostic) |
|---|---|---|
| Structural Isomorphism | Chi-squared (Fisher exact for sparse 2x2 tables) + Cramér's V | Passes only if no difference is detected (p > 0.05) and Cramér's V <= 0.3 |
| Pipeline Fidelity | Mann-Whitney U on spectral distributions, change-point density ratio within 0.2 to 5, regime counts within 2 | Whether the spectral distributions differ detectably and whether change-point densities and regime counts are of similar size |
| Regime Transfer | Stability coherence + transition density | How similar the regime dynamics look |
| Decision Boundary | Conformal threshold convergence | Relative difference of the two calibrated thresholds (raw by default; an optional, unvalidated normalisation, DASN, mixes units and is off by default) |
| Provenance Chain | AND of two integrity flags supplied by the caller | Whether the caller reports both provenance chains as intact; the pillar does not recompute any hash |

The verdict names `TRANSFER_VALIDATED`, `PARTIAL_TRANSFER` and `TRANSFER_REJECTED` are kept for API compatibility. Read them as "no pillar flagged a difference", not as evidence that a method transfers.

Whether a calibrated threshold keeps its false-alarm rate on another asset is reported directly in the validation section (threshold portability, measured out of sample).

### V. Sector-Adaptive Calibration Protocol (SACP): withdrawn

SACP is withdrawn from release 2.2.0. Its final step blended every domain's threshold toward a common geometric mean and stopped with an error if any pair stayed apart, so the reported 6/6 transfer result was true by construction. Its FRED inputs also covered only the most recent four years and used VIX both as input and as label. Details are in [CORRECTIONS.md](CORRECTIONS.md).

<br>

### Figures

`scripts/generate_figures.py` draws the SEES pipeline diagram (`figures/sees_pipeline.pdf` and `.png`). It contains no empirical results; all results are tables rendered from `results/darp_real_validation.json`.

<br>

---

## Architecture

<div align="center">

```mermaid
graph TB
    DE["<b>Decision Envelope</b><br/>5-outcome taxonomy"]
    ESA["<b>Aerospace</b><br/>ESA v2 Mission 1 · 3.8 GB"]
    GOV["<b>DARP Governance</b><br/>Contracts · Abstention"]
    EDP["<b>Energy</b><br/>EDP SCADA v2"]
    UST["<b>Financial</b><br/>US Treasury + NBER"]
    SDL["<b>Sovereign Data Layer</b><br/>SHA-256 · DOI-pinned"]
    G5["<b>G5 Confirmatory</b><br/>Wilcoxon · Cliff's δ"]
    SEES["<b>G7 SEES</b><br/>Airy · Rényi · DS"]
    ASRD["<b>G8 ASRD</b><br/>CUSUM · PAM"]
    CDTV["<b>G9 CDTV</b><br/>5-Pillar Transfer"]
    OBS["<b>G6 Observability</b><br/>Logger · Audit Trail"]

    DE --> ESA & GOV & EDP & UST
    ESA & GOV & EDP & UST --> SDL
    GOV --> G5
    G5 --> SEES
    SEES --> ASRD
    ASRD --> CDTV
    GOV --> OBS

    style DE fill:#1a3a5c,stroke:#3987e5,color:#f0efec
    style ESA fill:#3a2010,stroke:#d95926,color:#f0efec
    style GOV fill:#0a3020,stroke:#199e70,color:#f0efec
    style EDP fill:#3a2010,stroke:#d95926,color:#f0efec
    style UST fill:#2a1040,stroke:#9070e0,color:#f0efec
    style SDL fill:#302a08,stroke:#c98500,color:#f0efec
    style G5 fill:#2a1040,stroke:#9070e0,color:#f0efec
    style SEES fill:#401040,stroke:#c060e0,color:#f0efec
    style ASRD fill:#401020,stroke:#e04060,color:#f0efec
    style CDTV fill:#3a2a08,stroke:#e09020,color:#f0efec
    style OBS fill:#103040,stroke:#60a0c0,color:#f0efec
```

</div>

**Key architectural decisions:**

- **Contract-first design.** In the package, data flows through immutable Pydantic models (`extra="forbid"`, `frozen=True`). `canonical_json()` + `sha256_digest()` for deterministic hashing.
- **Domain isolation.** Evidence cannot cross domain boundaries (enforced at the type level). No ESA model output ever enters an EDP decision envelope.
- **Input provenance.** Every real input file is checked against a published or pinned SHA-256 before it is read (the registry also records the ESA publisher MD5, checked by `scripts/verify_local_esa.py --missions 1`), and the derived files are hashed into a manifest. Contracts carry SHA-256 fields; the real-data results record input hashes, not a chain through every decision.
- **Abstention-aware scoring.** The G3 evaluation module (`evaluation.py`) computes precision/recall/F1 over non-abstaining subsets, with coverage = 1 minus abstention rate. The real-data results table instead scores every labelled test window and counts an abstention as no alert.
- **Historical replay only.** This is a research platform for offline analysis. No connection to live satellites, wind farms, trading systems, or industrial controls.

## Evaluated Domains

| Domain | Dataset | DOI | Scale | License |
|---|---|---|---|---|
| **Aerospace** | ESA Anomaly Dataset v2, Mission 1, channels 41 to 46 | [10.5281/zenodo.15237121](https://zenodo.org/records/15237121) | 3.8 GB archive (of 11.6 GB, 3 missions) | CC BY 3.0 IGO |
| **Energy** | EDP Onshore Wind Farm SCADA v2 | [10.17632/zjxjnjp3xs.2](https://data.mendeley.com/datasets/zjxjnjp3xs/2) | 188.8 MB, 4 turbines | CC BY 4.0 |
| **Financial** | US Treasury Daily Par Yield Curve Rates (2-, 5- and 10-year, and the 10-year minus 2-year spread), with NBER recession months as labels | [home.treasury.gov](https://home.treasury.gov/resource-center/data-chart-center/interest-rates); [NBER chronology](https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions) | 1990 to 2025, 36 annual files pinned by SHA-256 | Treasury: US government work; NBER dates copied with attribution |

## Development Status

**All 10 gates implemented as code.** Run `uv run --locked pytest` for the current test count. mypy strict. 3 sectors evaluated on real data. The gate reports in `docs/` are historical records of each gate.

| Gate | Status | Description |
|:---:|:---:|---|
| G0 | Done | Foundation: contracts, API skeleton, CI, threat model |
| G1 | Done | Data sovereignty: cryptographic provenance, DOI-pinned acquisition |
| G2 | Done | Structural audit: domain parsers, quality profiler, schema validation |
| G3 | Done | Baseline models: Z-Score (MAD), Isolation Forest, abstention-aware eval |
| G4 | Done | DARP core: pipeline orchestrator, decision engine, evidence chains |
| G5 | Done | Confirmatory eval: 5-layer statistical pipeline |
| G6 | Done | Observability: pipeline logger, metrics, stage timing, audit trail |
| G7 | Done | SEES: Airy wavelet spectral, Rényi entropy, conformal, Dempster-Shafer |
| G8 | Done | ASRD: adaptive spectral regime detection (tracking, CUSUM, PAM, regime conformal) |
| G9 | Done | CDTV: cross-domain transfer diagnostics (3 sectors from release 2.2.0) |

## Quick Start

**Requirements:** Python 3.12+, [uv](https://docs.astral.sh/uv/) 0.13.6+

```bash
# Clone and install
git clone https://github.com/rolffcoelho-bravo/sovereign-ops-2.0.git
cd sovereign-ops-2.0
uv sync --locked

# Run the full test suite
uv run --locked pytest

# Real-data validation (ESA Mission 1, EDP SCADA, US Treasury + NBER)
# 1. Download the pinned files (see DATASET_REGISTRY.json and REPRODUCING.md)
# 2. Verify hashes and convert to CSV
uv run --locked --group research python scripts/research/prepare_real_data.py \
    --esa-zip data/raw/esa/ESA-Mission1.zip --edp-dir data/raw/edp-v2 \
    --treasury-dir data/raw/treasury --out data/derived
# 3. Run the protocol and render the README tables
uv run --locked python scripts/research/run_darp_real_validation.py --derived data/derived
uv run --locked python scripts/research/render_results.py

# Draw the SEES pipeline diagram (PDF + PNG)
uv run --locked --with matplotlib python scripts/generate_figures.py

# Start the API (development mode)
uv run --locked uvicorn sovereign_ops.api:app --host 127.0.0.1 --port 8000
curl http://127.0.0.1:8000/health/live
```

**Full verification pipeline:**

```bash
uv run --locked python scripts/verify.py     # all 9 checks (writes evidence/g0/)
uv run --locked mypy --strict src/            # Strict type checking
uv run --locked ruff check .                  # Lint
uv run --locked ruff format --check .         # Format verification
```

## Python SDK

Sovereign Ops exposes a clean Python SDK for programmatic use. All public symbols are available from the top-level `sovereign_ops` package via lazy imports.

### Installation

```bash
# From source (recommended)
git clone https://github.com/rolffcoelho-bravo/sovereign-ops-2.0.git
cd sovereign-ops-2.0
uv sync --locked

# Or install directly from GitHub
pip install "git+https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0.git@fix/real-data-integrity"
# (main still holds release 2.1.4, whose results are withdrawn, until this branch is merged)
```

### SDK Usage: Airy Wavelet Spectral Analysis (P1)

```python
import numpy as np
from sovereign_ops import airy_cwt

# Load telemetry signal
signal = np.load("telemetry.npy")  # shape (N,)
scales = np.logspace(-1, 1, 64)  # 64 log-spaced scales

# Compute Airy CWT (GMW beta=3, gamma=3)
W = airy_cwt(signal, scales, beta=3.0, gamma=3.0)  # shape (64, N), complex128
scalogram = np.abs(W) ** 2  # energy scalogram
```

### SDK Usage: Individual Pillars

```python
import hashlib

import numpy as np
from sovereign_ops import airy_cwt, renyi_spectrum, conformal_threshold, dempster_combine

# P1: Airy Wavelet spectral analysis (GMW beta=3, gamma=3)
scales = np.geomspace(1.0, 64.0, num=32)
scalogram = airy_cwt(signal, scales=scales, beta=3.0, gamma=3.0)

# P2: Renyi entropy divergence profiling
spectrum = renyi_spectrum(
    signal,
    dataset_id="ESA-AD-v2",
    alphas=(0.5, 1.0, 2.0, 3.0),
    source_sha256=hashlib.sha256(signal.tobytes()).hexdigest(),
)

# P3: Split conformal calibration (finite-sample marginal coverage under exchangeability)
calibration = conformal_threshold(
    calibration_scores, dataset_id="ESA-AD-v2", model_id="my-detector", significance_level=0.05
)

# P4: Dempster-Shafer evidence fusion
fused = dempster_combine(mass_spectral, mass_entropy)
```

### SDK Usage: Full SEES Pipeline (All Pillars Combined)

The SEES inputs are typed contracts from the spectral divergence, entropy divergence and conformal prediction steps (the random arrays stand in for your data):

```python
import hashlib

import numpy as np
from sovereign_ops import SEES, SEESReport, conformal_threshold, renyi_divergence
from sovereign_ops.conformal import conformal_predict
from sovereign_ops.spectral import airy_spectral_divergence, build_airy_spectrum

rng = np.random.default_rng(0)
reference, test = rng.standard_normal(512), rng.standard_normal(512)  # your data here
calibration_scores, test_scores = rng.standard_normal(200), rng.standard_normal(20)


def sha(x: np.ndarray) -> str:
    return hashlib.sha256(x.tobytes()).hexdigest()


spectral_score = airy_spectral_divergence(
    build_airy_spectrum(reference, dataset_id="ESA-AD-v2", source_sha256=sha(reference)),
    build_airy_spectrum(test, dataset_id="ESA-AD-v2", source_sha256=sha(test)),
)
entropy_profile = renyi_divergence(reference, test, dataset_id="ESA-AD-v2")
calibration = conformal_threshold(
    calibration_scores, dataset_id="ESA-AD-v2", model_id="my-detector", significance_level=0.05
)
conformal_set = conformal_predict(test_scores, calibration)

report: SEESReport = SEES(
    dataset_id="ESA-AD-v2",
    model_id="my-detector",
    asset_id="mission-1",
    spectral=spectral_score,
    entropy=entropy_profile,
    conformal=conformal_set,
)
print(report.sees_score)  # plausibility of anomaly in [0, 1]
print(report.fusion)  # Dempster-Shafer combined result
print(report.characterisation)  # entropic_dominant here: the entropy score is uncalibrated
```

### SDK Usage: Cross-Domain Transfer Validation

```python
from sovereign_ops import run_cdtv_pipeline, CDTVConfig

config = CDTVConfig(significance_level=0.05, boundary_convergence_tolerance=0.15)
report = run_cdtv_pipeline(
    profile_a,  # DomainPipelineProfile of domain A
    profile_b,  # DomainPipelineProfile of domain B
    spectral_a,  # spectral divergence values of domain A
    spectral_b,
    threshold_a=threshold_a,  # calibrated thresholds of the two domains
    threshold_b=threshold_b,
    config=config,
)

print(report.verdict)  # diagnostic label; not evidence of transfer (see CDTV above)
print(report.pillars_passed)  # number of pillars that flagged no difference
```

### Public API Surface

| Symbol | Module | Description |
|---|---|---|
| `SEES` | `synthesis` | Main entry point: full 4-pillar evidence synthesis pipeline |
| `SEESConfig` | `g7_contracts` | Airy wavelet configuration (beta, gamma, scales) |
| `SEESReport` | `g7_contracts` | Immutable result: SEES score, characterisation, Dempster-Shafer fusion (belief, conflict mass), per-pillar evidence |
| `run_pipeline` | `pipeline` | Single-domain DARP pipeline (engineering pipeline; not used for the real-data results) |
| `PipelineResult` | `pipeline` | Pipeline output: decision envelope + evidence chain |
| `airy_cwt` | `spectral` | Airy wavelet continuous wavelet transform |
| `renyi_spectrum` | `entropy` | Renyi alpha-spectrum construction |
| `renyi_divergence` | `entropy` | Divergence profile between reference and test distributions |
| `conformal_threshold` | `conformal` | Distribution-free conformal calibration |
| `dempster_combine` | `synthesis` | Dempster-Shafer pairwise evidence fusion |
| `run_cdtv_pipeline` | `transfer_validation` | Cross-domain transfer diagnostics (5 pillars; not evidence of transfer) |
| `CDTVConfig` | `g9_contracts` | CDTV configuration: significance, tolerance, min observations |
| `DatasetId` | `contracts` | Type-safe domain identifier |

All 13 public symbols (plus `__version__`) are importable from `sovereign_ops` directly.

<br>

---

## Docker Deployment

```bash
# Build and start the DARP API
docker compose up --build

# Or run detached
docker compose up --build -d

# Check health
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready

# View logs
docker compose logs -f darp-api

# Run the test suite in a container
docker compose --profile testing run --rm test-runner

# Stop
docker compose down
```

The API starts in `RESEARCH_ONLY` mode (historical replay, no live telemetry connections).
To mount local datasets, uncomment the volume mappings in `docker-compose.yml`.

## Repository Structure

```
sovereign-ops-2.0/
│
├── src/sovereign_ops/         Package source
│   ├── contracts.py           Core immutable Pydantic contracts (14 frozen types)
│   ├── pipeline.py            DARP pipeline orchestrator
│   ├── decision_engine.py     Five-outcome decision envelope
│   ├── statistics.py          5-layer confirmatory pipeline
│   ├── spectral.py            Airy wavelet CWT engine
│   ├── entropy.py             Rényi entropy profiling
│   ├── conformal.py           Distribution-free conformal prediction
│   ├── synthesis.py           Dempster-Shafer fusion + SEES orchestrator
│   ├── spectral_tracking.py   Sliding-window spectral tracking
│   ├── regime_classifier.py   PAM clustering
│   ├── regime_conformal.py    Regime-conditioned conformal scoring
│   ├── asrd_pipeline.py       ASRD pipeline orchestrator
│   ├── transfer_validation.py 5-pillar cross-domain transfer engine
│   ├── domain_registry.py     Central 3-sector domain configuration
│   ├── esa_parser.py          ESA telemetry parser
│   ├── edp_parser.py          EDP SCADA parser
│   ├── financial_parser.py    Vendor-style OHLC market parser (engineering adapter)
│   └── ...                    (additional modules)
│
├── tests/                     Unit tests (seeded fixtures)
├── scripts/                   Verification, packaging, data audits, figures
│   ├── research/              Real-data preparation and validation
│   ├── generate_figures.py    SEES pipeline diagram (PDF + PNG)
│   └── ...
├── configs/                   Descriptive per-sector defaults of the engineering pipeline (read by no code; the real-data protocol constants are in scripts/research/run_darp_real_validation.py)
│   ├── aerospace.toml
│   ├── energy.toml
│   └── financial.toml
├── docs/                      Status page, data notice, figures, method checks (simulated, not results)
│   ├── dashboard.html         Status page (GitHub Pages)
│   └── figures/               SEES pipeline diagram
├── reference/                 NBER business cycle dates (labels for the financial sector)
├── paper/                     Status of the withdrawn working paper
├── figures/                   SEES pipeline diagram (PDF + PNG at 300 DPI)
├── evidence/                  Source registry evidence (G0)
│   └── g0/                    Source registry evidence
├── results/                   Real-data validation results (single source of truth)
├── r_package/                 R interface via reticulate (R CMD INSTALL r_package; set RETICULATE_PYTHON to the uv environment)
└── .github/workflows/         CI pipeline
```

## Contract Architecture

SOVEREIGN OPS enforces reliability through **frozen Pydantic models** with `extra="forbid"` and SHA-256 provenance. The package's data points, decisions and pipeline results are immutable, hashable contracts; the real-data validation script works on arrays and records only its input hashes.

| Module | Frozen models | Purpose |
|---|:---:|---|
| `contracts.py` | 14 | Core contracts: acquisition, telemetry, detection, evaluation, decision envelope |
| `edp_contracts.py` | 15 | EDP source audit and SCADA ingestion |
| `statistics.py` | 8 | Confirmatory statistics: paired tests, effect sizes, rank stability |
| `g7_contracts.py` | 16 | SEES: wavelet spectra, entropy profiles, conformal sets, fusion results |
| `g8_contracts.py` | 14 | ASRD: spectral evolution, CUSUM states, regime labels, regime-conditioned conformal |
| `g9_contracts.py` | 8 | CDTV: domain profiles, pillar results, transfer verdict |
| `api.py` | 17 | HTTP request and response models |
| other modules | 15 | Registry, schemas, audit, observability, quality profiling |
| **Total** | **107** | **Frozen pydantic models** (counted by importing every module and checking `model_config["frozen"]`) |

The contracts are defined in `src/sovereign_ops/contracts.py` and the `g*_contracts.py` modules.

### Design features relevant to the EU AI Act (Regulation 2024/1689)

These design features relate to requirements for high-risk AI systems in the EU AI Act. They are not a conformity assessment, and no compliance claim is made:

| EU AI Act Requirement | DARP Implementation |
|---|---|
| **Transparency** | Structured 5-outcome decision envelope with explicit abstention vocabulary |
| **Auditability** | Input files verified by SHA-256; contracts carry SHA-256 fields; outcomes carry explicit reasons |
| **Human oversight** | INVESTIGATE/ABSTAIN outcomes route uncertain cases to human operators |
| **Immutability** | Frozen Pydantic contracts (`extra="forbid"`, `frozen=True`) |
| **Risk management** | Dempster-Shafer conflict mass is reported with every fused result; no automatic escalation rule is implemented |

These are design properties of the software. The real-data results show that the governance layer, as configured, does not yet improve decisions over the underlying detector; see [CORRECTIONS.md](CORRECTIONS.md).

## Documentation

| Document | Description |
|---|---|
| [**Corrections**](CORRECTIONS.md) | Results withdrawn from releases up to 2.1.4 and why |
| [**Real-data results**](results/darp_real_validation.md) | Current validation on ESA, EDP and US Treasury data |
| [Working paper status](paper/README.md) | The 2 November 2026 working paper is withdrawn; a revision is planned |
| [Product Contract](PRODUCT_CONTRACT.md) | G0 product boundaries (historical document) |
| [Architecture](ARCHITECTURE.md) | G0 architecture and trust boundaries (historical document) |
| [Evaluation Protocol](EVALUATION_PROTOCOL.md) | G0 draft protocol (historical; the protocol used is in the validation script) |
| [Threat Model](THREAT_MODEL.md) | G0 attack surfaces and mitigations (historical document) |
| [Dataset Registry](DATASET_REGISTRY.md) | Source metadata, DOIs, access constraints |
| [Data Transparency](docs/DATA_NOTICE.md) | Data provenance, verification, and test fixture policy |
| [Data Rights](DATA_RIGHTS.md) | License audit per dataset |
| [Reproducing](REPRODUCING.md) | Step-by-step reproduction guide |

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 (strict typing, `mypy --strict`) |
| Contracts | Pydantic v2 (immutable, `extra="forbid"`, `frozen=True`) |
| API | FastAPI (async REST, 12 endpoints) |
| Data | NumPy, SciPy (pandas only for the research data preparation) |
| ML | scikit-learn (Isolation Forest); PAM clustering implemented in NumPy |
| Spectral Analysis | Airy wavelet CWT engine (GMW β=3, γ=3), first principles |
| Information Theory | Rényi entropy α-profiling, KL/Jensen-Shannon divergence |
| Uncertainty | Conformal prediction, Dempster-Shafer theory of evidence |
| Statistics | Custom 5-layer non-parametric pipeline |
| Change-Point | Two-sided CUSUM on AR(1)-prewhitened residuals, null count by simulation |
| Transfer Diagnostics | 5-pillar structural and statistical cross-domain comparison |
| CI | GitHub Actions (ruff, format, mypy, pytest, smoke, secrets); `make verify` adds pip-audit |
| Package Management | uv (locked, reproducible) |
| Reproducibility | DOI-pinned or date-bounded inputs verified by SHA-256; uv.lock |

## Data Transparency

This project maintains strict separation between three data categories:

| Category | Purpose | Location |
|---|---|---|
| **Real datasets** | Empirical validation across 3 sectors | Downloaded at runtime via acquisition scripts; never committed to git |
| **Test fixtures** | Deterministic unit tests | Seeded helpers inside the test modules (`tests/test_*.py`); never used as results |
| **Empirical results** | Findings from real-data runs only | `results/darp_real_validation.json`, inputs pinned by SHA-256 |

Raw datasets are **never redistributed**, only referenced by DOI and downloaded from original sources with cryptographic verification. All unit tests run on deterministic test fixtures without any data download. From release 2.2.0, empirical results come exclusively from real datasets. Releases up to v2.1.4 did not meet this standard: see [CORRECTIONS.md](CORRECTIONS.md).

For complete provenance details, licensing, and verification steps, see **[Data Transparency Notice](docs/DATA_NOTICE.md)**.

## Public and Private Boundary

This repository (`SOVEREIGN-OPS-2.0`) contains the open research platform. Proprietary algorithms, commercial methods, and sensitive configurations live in a separate private repository. The public project is fully functional without private components.

## Citation

The 2 November 2026 working paper (SSRN 7800759) is withdrawn; please cite the software below and see [CORRECTIONS.md](CORRECTIONS.md).

```bibtex
@software{shockbridgepulse_sovereign_ops_2026,
  author       = {Pereira, Rodolfo},
  title        = {Sovereign Ops 2.0: Domain-Aware Reliability Protocol (DARP)},
  year         = {2026},
  organization = {ShockBridge Pulse Research Lab},
  url          = {https://github.com/rolffcoelho-bravo/sovereign-ops-2.0},
  doi          = {10.5281/zenodo.24364517},
  note         = {Results of releases up to 2.1.4 withdrawn; see CORRECTIONS.md}
}
```

## License

Apache License 2.0. See [LICENSE](LICENSE) for details.

Dataset licenses are separate and documented in [DATA_RIGHTS.md](DATA_RIGHTS.md).

---

*Rodolfo Pereira: ShockBridge Pulse Research Lab · [shockbridgepulse.com](https://shockbridgepulse.com)*
