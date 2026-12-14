<div align="center">

# SOVEREIGN OPS 2.0

### Domain-Aware Reliability Protocol (DARP)

**A Reliability Framework with Structured Abstention and Provable Cross-Domain Transfer**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24364517.svg)](https://doi.org/10.5281/zenodo.24364517)
[![Working Paper](https://img.shields.io/badge/Working%20Paper-Available-orange.svg)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7800759)
[![CI](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/actions/workflows/ci.yml/badge.svg)](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/actions)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-948%20passing-brightgreen.svg)](#development-status)
[![mypy](https://img.shields.io/badge/mypy-strict-blue.svg)](#technology-stack)
[![Contracts](https://img.shields.io/badge/contracts-99%20frozen-purple.svg)](#architecture)
[![Sectors](https://img.shields.io/badge/sectors-4%20validated-orange.svg)](#cross-sector-transfer-results)

<br>

[**Live Dashboard**](https://rolffcoelho-bravo.github.io/SOVEREIGN-OPS-2.0/dashboard.html) ·
[**Technical Report**](docs/TECHNICAL_REPORT.md) ·
[**Quick Start**](#quick-start) ·
[**Docker**](#docker-deployment) ·
[**Key Findings**](#key-findings)

</div>

<br>

---

## What is Sovereign Ops?

Mission-critical telemetry systems (spacecraft housekeeping, wind-turbine SCADA, financial market feeds, network intrusion sensors) share a structural problem: operational systems produce scores, but operators need **decisions**. They especially need to know when the system **should not decide** because data quality, evidence coverage, or regime novelty renders any conclusion unreliable.

**Sovereign Ops** implements the **Domain-Aware Reliability Protocol (DARP)**: a shared governance layer for alerting, abstention, and evidence synthesis across physically distinct telemetry domains. From release 2.2.0 it is evaluated on **real data only** from three sectors: aerospace (ESA Mission 1 telemetry), energy (EDP wind-turbine SCADA) and financial markets (FRED, with NBER recession labels). Read [CORRECTIONS.md](CORRECTIONS.md) before citing any earlier result.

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

Each decision carries typed evidence citations, model provenance hashes, and an explicit abstention reason when applicable.

## Why This Matters

A turbine SCADA system with 40% missing data should return `ABSTAIN_INSUFFICIENT_EVIDENCE`, not a low-confidence alert that an operator might act on. A financial market feed during a regime transition should flag `INVESTIGATE`, not silently apply thresholds calibrated under different volatility conditions.

Standard anomaly detectors give you a score. DARP gives you a **verdict with an audit trail**: what evidence supports it, what evidence was missing, and whether the system had enough information to decide at all.

<br>

---

## Airy Wavelet Spectral Analysis

The spectral engine uses the **Airy wavelet**, the generalized Morse wavelet with β = 3 and γ = 3 (Lilly and Olhede, 2009). From release 2.2.0 the transform pads by reflection, discards coefficients inside the cone of influence, caps the largest scale so the wavelet fits inside the window, and reports divergences as **Monte Carlo p-values against nominal history** (`AiryNullModel`, `airy_divergence_pvalue`) instead of raw Jensen-Shannon values, which have no common meaning across domains or transforms.

Earlier releases compared raw Airy and Haar divergences on generated signals and reported a 1.2× to 3.6× Airy advantage. Those generated signals are not evidence and the claim is withdrawn. The real-data comparison is in the validation section below; on ESA telemetry the calibrated single-taper Airy divergence does **not** outperform the Haar baseline.

<br>

---

## Validation on Real Data

All numbers below are generated by `scripts/research/run_darp_real_validation.py` from hash-pinned public data and copied into this section by `scripts/research/render_results.py`. No generated or simulated signal is used anywhere in these results.

<!-- REAL-RESULTS:START -->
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
<!-- REAL-RESULTS:END -->

<br>

---

## Novel Methodology

SOVEREIGN OPS introduces four novel methodological pillars, each implemented from first principles with zero external signal-processing dependencies.

### I. 5-Layer Confirmatory Evaluation (G5)

A non-parametric confirmatory evaluation pipeline combining five statistical layers:

| Layer | Method | Purpose |
|:---:|---|---|
| L1 | Wilcoxon signed-rank test | Non-parametric paired comparison |
| L2 | Holm-Bonferroni correction | Step-down family-wise error rate control |
| L3 | Cliff's delta | Non-parametric ordinal effect size [-1, +1] |
| L4 | BCa bootstrap confidence intervals | Bias-corrected intervals (10,000 resamples) |
| L5 | Kendall's W | Rank concordance across chronological splits |

All five layers produce immutable Pydantic contracts with SHA-256 provenance chains.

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

Each asset receives a structural label (`spectral_dominant`, `entropic_dominant`, `joint_dominant`, or `ambiguous`) that reveals *why* an anomaly was flagged, not just *whether* it was flagged.

<div align="center">
<img src="https://raw.githubusercontent.com/rolffcoelho-bravo/sovereign-ops-2.0/main/figures/sees_pipeline.png" alt="SEES Pipeline: Four-component spectral-entropic evidence synthesis" width="800">
</div>

*Figure: SEES evidence synthesis pipeline. Airy wavelet spectral analysis, Rényi entropy profiling, conformal prediction, and Dempster-Shafer fusion.*

### III. Adaptive Spectral Regime Detection (ASRD, G8)

A four-component online regime detection framework that extends SEES from static analysis to temporal tracking:

| Pillar | Method | Key Property |
|---|---|---|
| **Spectral Tracking** | Sliding-window Jensen-Shannon divergence on Airy scalograms | Continuous spectral evolution monitoring |
| **Change-Point Detection** | CUSUM (cumulative sum) with drift correction | Detects sustained spectral shifts |
| **Regime Classification** | Entropy-signature PAM clustering with silhouette validation | Unsupervised regime discovery |
| **Regime-Conditioned Scoring** | Per-regime conformal prediction with adaptive calibration | Distribution-free scoring that respects regime boundaries |

### IV. Cross-Domain Transfer Validation (CDTV, G9)

A five-pillar statistical comparison of two domains. From release 2.2.0 the pillars are reported as **diagnostics only**: a pillar that passes because a test failed to reject equality is not evidence of transfer, and earlier releases fed Pillars 1 and 5 with fixed values (see [CORRECTIONS.md](CORRECTIONS.md)).

| Pillar | Method | Validates |
|---|---|---|
| Structural Isomorphism | Chi-squared/Fisher exact + Cramér's V | Decision distributions match across domains |
| Pipeline Fidelity | Mann-Whitney U on spectral distributions | Processing pipelines produce compatible feature profiles |
| Regime Transfer | Stability coherence + transition density | Regime dynamics transfer consistently |
| Decision Boundary | Conformal threshold convergence | Calibration thresholds converge to compatible operating points |
| Provenance Chain | End-to-end SHA-256 verification | Complete audit trail from source to decision |

Whether a calibrated threshold keeps its false-alarm rate on another asset is reported directly in the validation section (threshold portability, measured out of sample).

### V. Sector-Adaptive Calibration Protocol (SACP): withdrawn

SACP is withdrawn from release 2.2.0. Its final step blended every domain's threshold toward a common geometric mean and stopped with an error if any pair stayed apart, so the reported 6/6 transfer result was true by construction. Its FRED inputs also covered only the most recent four years and used VIX both as input and as label. Details are in [CORRECTIONS.md](CORRECTIONS.md).

<br>

### Publication Figures

All figures are generated by `scripts/generate_figures.py` and stored in `figures/` as PDF + PNG at 300 DPI:

| Figure | File | Description |
|---|---|---|
| DARP Architecture | `darp_architecture.pdf` | 10-gate development framework with sector routing |
| SEES Pipeline | `sees_pipeline.pdf` | Four-component spectral-entropic evidence synthesis |
| Gate Progress | `gate_progress.pdf` | Cumulative test growth across 10 gates |

<br>

---

## Architecture

<div align="center">

```mermaid
graph TB
    DE["<b>Decision Envelope</b><br/>5-outcome taxonomy"]
    ESA["<b>Aerospace</b><br/>ESA v2 · 11.6 GB"]
    GOV["<b>DARP Governance</b><br/>Contracts · Abstention"]
    EDP["<b>Energy</b><br/>EDP SCADA v2"]
    FRED["<b>Financial</b><br/>FRED Market v1"]
    SDL["<b>Sovereign Data Layer</b><br/>SHA-256 · DOI-pinned"]
    G5["<b>G5 Confirmatory</b><br/>Wilcoxon · Cliff's δ"]
    SEES["<b>G7 SEES</b><br/>Airy · Rényi · DS"]
    ASRD["<b>G8 ASRD</b><br/>CUSUM · PAM"]
    CDTV["<b>G9 CDTV</b><br/>5-Pillar Transfer"]
    OBS["<b>G6 Observability</b><br/>Logger · Audit Trail"]

    DE --> ESA & GOV & EDP & FRED
    ESA & GOV & EDP & FRED --> SDL
    GOV --> G5
    G5 --> SEES
    SEES --> ASRD
    ASRD --> CDTV
    GOV --> OBS

    style DE fill:#1a3a5c,stroke:#3987e5,color:#f0efec
    style ESA fill:#3a2010,stroke:#d95926,color:#f0efec
    style GOV fill:#0a3020,stroke:#199e70,color:#f0efec
    style EDP fill:#3a2010,stroke:#d95926,color:#f0efec
    style FRED fill:#2a1040,stroke:#9070e0,color:#f0efec
    style SDL fill:#302a08,stroke:#c98500,color:#f0efec
    style G5 fill:#2a1040,stroke:#9070e0,color:#f0efec
    style SEES fill:#401040,stroke:#c060e0,color:#f0efec
    style ASRD fill:#401020,stroke:#e04060,color:#f0efec
    style CDTV fill:#3a2a08,stroke:#e09020,color:#f0efec
    style OBS fill:#103040,stroke:#60a0c0,color:#f0efec
```

</div>

<div align="center">
<img src="https://raw.githubusercontent.com/rolffcoelho-bravo/sovereign-ops-2.0/main/figures/darp_architecture.png" alt="DARP Architecture: 10-gate development framework with sector routing" width="850">
</div>

*Figure: DARP 10-gate development framework showing the gated progression from foundation (G0) through cross-domain transfer validation (G9).*

**Key architectural decisions:**

- **Contract-first design.** All data flows through immutable Pydantic models (`extra="forbid"`, `frozen=True`). `canonical_json()` + `sha256_digest()` for deterministic hashing. 99 frozen contract types.
- **Domain isolation.** Evidence cannot cross domain boundaries (enforced at the type level). No ESA model output ever enters an EDP decision envelope.
- **Cryptographic provenance.** SHA-256 chains from source bytes through every decision. DOI-pinned datasets with dual-hash verification.
- **Abstention-aware scoring.** Precision/recall/F1 computed only over non-abstaining subsets; coverage = 1 minus abstention rate.
- **Historical replay only.** This is a research platform for offline analysis. No connection to live satellites, wind farms, trading systems, or industrial controls.

## Evaluated Domains

| Domain | Dataset | DOI | Scale | License |
|---|---|---|---|---|
| **Aerospace** | ESA Anomaly Dataset v2 | [10.5281/zenodo.15237121](https://zenodo.org/records/15237121) | 11.6 GB, 3 missions | CC BY 3.0 IGO |
| **Energy** | EDP Onshore Wind Farm SCADA v2 | [10.17632/zjxjnjp3xs.2](https://data.mendeley.com/datasets/zjxjnjp3xs/2) | 188.8 MB, 4 turbines | CC BY 4.0 |
| **Financial** | FRED: NASDAQCOM, VIXCLS, USREC (NBER) | [fred.stlouisfed.org](https://fred.stlouisfed.org) | 1990 to 2026, snapshot pinned by SHA-256 | Public domain |

## Development Status

**All 10 gates implemented.** 948 tests across 39 test modules (gate history below is as recorded at v2.1.4). mypy strict. 3 sectors evaluated on real data.

<div align="center">
<img src="https://raw.githubusercontent.com/rolffcoelho-bravo/sovereign-ops-2.0/main/figures/gate_progress.png" alt="Gate Progress: Cumulative test growth across 10 gates" width="750">
</div>

*Figure: Cumulative test growth from G0 (38 tests) through G9 (965 tests), showing the gated progression of validation coverage.*

| Gate | Status | Description | Tests |
|:---:|:---:|---|:---:|
| G0 | Done | Foundation: contracts, API skeleton, CI, threat model | 38 |
| G1 | Done | Data sovereignty: cryptographic provenance, DOI-pinned acquisition | 72 |
| G2 | Done | Structural audit: domain parsers, quality profiler, schema validation | 110 |
| G3 | Done | Baseline models: Z-Score (MAD), Isolation Forest, abstention-aware eval | 169 |
| G4 | Done | DARP core: pipeline orchestrator, decision engine, evidence chains | 199 |
| G5 | Done | Confirmatory eval: 5-layer statistical pipeline | 365 |
| G6 | Done | Observability: pipeline logger, metrics, stage timing, audit trail | 410 |
| G7 | Done | SEES: Airy wavelet spectral, Rényi entropy, conformal, Dempster-Shafer | 548 |
| G8 | Done | ASRD: adaptive spectral regime detection (tracking, CUSUM, PAM, regime conformal) | 802 |
| G9 | Done | CDTV: cross-domain transfer diagnostics (3 sectors from release 2.2.0) | 965 |

<div align="center">

```mermaid
%%{init: {'theme':'dark'}}%%
xychart-beta
    title "Test Growth by Gate"
    x-axis ["G0","G1","G2","G3","G4","G5","G6","G7","G8","G9"]
    y-axis "Cumulative Tests" 0 --> 1050
    bar [38,72,110,169,199,365,410,548,802,965]
```

</div>

## Quick Start

**Requirements:** Python 3.12+, [uv](https://docs.astral.sh/uv/) 0.13.6+

```bash
# Clone and install
git clone https://github.com/rolffcoelho-bravo/sovereign-ops-2.0.git
cd sovereign-ops-2.0
uv sync --locked

# Run the full test suite (948 tests)
uv run --locked pytest

# Run the empirical demonstration (2-domain pipeline)
uv run --locked python scripts/run_empirical_demo.py
# Produces 26 JSON artefacts in evidence/empirical_demo/

# Real-data validation (ESA Mission 1, EDP SCADA, FRED + NBER)
# 1. Download the pinned files (see DATASET_REGISTRY.json and REPRODUCING.md)
# 2. Verify hashes and convert to CSV
uv run --locked --group research python scripts/research/prepare_real_data.py \
    --esa-zip data/raw/esa/ESA-Mission1.zip --edp-dir data/raw/edp-v2 \
    --fred-dir data/raw/fred --out data/derived
# 3. Run the protocol and render the README tables
uv run --locked python scripts/research/run_darp_real_validation.py --derived data/derived
uv run --locked python scripts/research/render_results.py

# Generate the architecture figures (PDF + PNG)
uv run --locked python scripts/generate_figures.py
# Produces figures/*.pdf and figures/*.png

# Quick vignette (deterministic test fixture, runs in under 1 second)
uv run --locked python scripts/quick_vignette.py

# Start the API (development mode)
uv run --locked uvicorn sovereign_ops.api:app --host 127.0.0.1 --port 8000
curl http://127.0.0.1:8000/health/live
```

**Full verification pipeline:**

```bash
uv run --locked python scripts/verify.py     # 7-step verification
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
pip install git+https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0.git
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
from sovereign_ops import airy_cwt, renyi_spectrum, conformal_threshold, dempster_combine

# P1: Airy Wavelet spectral analysis (GMW beta=3, gamma=3)
scales = np.geomspace(1.0, 64.0, num=32)
scalogram = airy_cwt(signal, scales=scales, beta=3.0, gamma=3.0)

# P2: Renyi entropy divergence profiling
spectrum = renyi_spectrum(signal, dataset_id="ESA-AD-v2", alphas=(0.5, 1.0, 2.0, 3.0))

# P3: Conformal prediction with distribution-free coverage guarantee
threshold = conformal_threshold(calibration_scores, significance_level=0.05)

# P4: Dempster-Shafer evidence fusion
fused = dempster_combine(mass_spectral, mass_entropy)
```

### SDK Usage: Full SEES Pipeline (All Pillars Combined)

```python
from sovereign_ops import SEES, SEESReport

# Requires outputs from each pillar (P1, P2, P3) as typed contracts.
# See individual pillar examples above for how to produce each input.
report: SEESReport = SEES(
    dataset_id="ESA-AD-v2",
    model_id="darp-v2.1.4",
    asset_id="mission-1",
    spectral=spectral_score,  # from airy_cwt pipeline
    entropy=entropy_profile,  # from renyi_spectrum pipeline
    conformal=conformal_set,  # from conformal_threshold pipeline
    spectral_uncertainty=0.15,
    entropy_uncertainty=0.15,
    conformal_uncertainty=0.10,
)

print(report.sees_score)  # Plausibility of anomaly [0, 1]
print(report.fusion)  # Dempster-Shafer combined result
print(report.characterisation)  # joint_dominant | spectral_dominant | ...
```

### SDK Usage: Cross-Domain Transfer Validation

```python
from sovereign_ops import run_cdtv_pipeline, CDTVConfig

config = CDTVConfig(significance_level=0.05, boundary_convergence_tolerance=0.15)
report = run_cdtv_pipeline(profile_a, profile_b, config=config)

print(report.verdict)  # TRANSFER_VALIDATED | PARTIAL_TRANSFER | TRANSFER_REJECTED
print(report.pillars_passed)  # 5/5 for full validation
```

### Public API Surface

| Symbol | Module | Description |
|---|---|---|
| `SEES` | `synthesis` | Main entry point: full 4-pillar evidence synthesis pipeline |
| `SEESConfig` | `g7_contracts` | Airy wavelet configuration (beta, gamma, scales) |
| `SEESReport` | `g7_contracts` | Immutable result: verdict, belief, conflict mass, per-pillar evidence |
| `run_pipeline` | `pipeline` | Single-domain DARP pipeline with cryptographic provenance |
| `PipelineResult` | `pipeline` | Pipeline output: decision envelope + evidence chain |
| `airy_cwt` | `spectral` | Airy wavelet continuous wavelet transform |
| `renyi_spectrum` | `entropy` | Renyi alpha-spectrum construction |
| `renyi_divergence` | `entropy` | Divergence profile between reference and test distributions |
| `conformal_threshold` | `conformal` | Distribution-free conformal calibration |
| `dempster_combine` | `synthesis` | Dempster-Shafer pairwise evidence fusion |
| `run_cdtv_pipeline` | `transfer_validation` | Cross-domain transfer validation (5-pillar) |
| `CDTVConfig` | `g9_contracts` | CDTV configuration: significance, tolerance, min observations |
| `DatasetId` | `contracts` | Type-safe domain identifier |

All 13 public symbols are importable from `sovereign_ops` directly. Each function returns frozen Pydantic contracts with SHA-256 provenance.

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
├── src/sovereign_ops/         47 modules, 14,926 lines
│   ├── contracts.py           Immutable Pydantic contracts (22 frozen types)
│   ├── pipeline.py            DARP pipeline orchestrator
│   ├── decision_engine.py     Five-outcome decision envelope
│   ├── statistics.py          5-layer confirmatory pipeline (1,138 lines)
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
│   ├── financial_parser.py    FRED market data parser
│   └── ...                    (28 additional modules)
│
├── tests/                     39 test modules (948 tests)
├── scripts/                   Verification, packaging, demos, figures
│   ├── run_empirical_demo.py  2-domain empirical demonstration
│   ├── run_cross_sector_validation.py  4-domain CDTV validation
│   ├── research/              Real-data preparation and validation
│   ├── generate_figures.py    8 publication-quality figures (PDF + PNG)
│   └── ...
├── configs/                   Per-sector TOML configurations
│   ├── aerospace.toml
│   ├── energy.toml
│   ├── financial.toml
│   └── defense.toml
├── docs/                      Dashboard, technical report, figures
│   ├── dashboard.html         Interactive research dashboard (GitHub Pages)
│   ├── TECHNICAL_REPORT.md    Full technical report
│   └── figures/               Publication figures (Airy wavelet analysis, etc.)
├── figures/                   Architecture figures (PDF + PNG at 300 DPI)
├── evidence/                  Machine-readable verification artefacts
│   └── g0/                    Source registry evidence
├── results/                   Real-data validation results (single source of truth)
├── r_package/                 R interface via reticulate
└── .github/workflows/         CI pipeline (7-step)
```

## Contract Architecture

SOVEREIGN OPS enforces reliability through **99 frozen Pydantic models** with `extra="forbid"` and SHA-256 provenance. Every data point, every decision, every intermediate result is an immutable, hashable, auditable contract.

| Gate | Contract Count | Purpose |
|:---:|:---:|---|
| G0-G4 | 22 | Core contracts: domain schemas, detection, evaluation, decision envelope |
| G5 | 8 | Confirmatory statistics: paired tests, effect sizes, rank stability |
| G7 | 15 | SEES: wavelet spectra, entropy profiles, conformal sets, fusion results |
| G8 | 14 | ASRD: spectral evolution, CUSUM states, regime labels, regime-conditioned conformal |
| G9 | 8 | CDTV: domain profiles, structural isomorphism, pipeline fidelity, transfer verdict |
| **Total** | **99** | **Frozen, immutable, SHA-256 chained** |

Full contract catalogue is available in the [Technical Report](docs/TECHNICAL_REPORT.md#contract-type-catalogue).

### EU AI Act Compliance (Regulation 2024/1689)

DARP's architecture directly addresses the mandatory requirements for high-risk AI systems established by the EU AI Act:

| EU AI Act Requirement | DARP Implementation |
|---|---|
| **Transparency** | Structured 5-outcome decision envelope with explicit abstention vocabulary |
| **Auditability** | SHA-256 provenance chains from raw source bytes to final decision |
| **Human oversight** | INVESTIGATE/ABSTAIN outcomes route uncertain cases to human operators |
| **Immutability** | 99 frozen Pydantic contracts (`extra="forbid"`, `frozen=True`) |
| **Risk management** | Conflict mass monitoring ($\kappa \geq 0.15$ triggers escalation) |

As regulatory frameworks mature across jurisdictions, DARP provides a concrete, validated foundation for deploying AI systems that are auditable, explainable, and defensible under regulatory scrutiny.

## Documentation

| Document | Description |
|---|---|
| [**Scientific Working Paper**](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7800759) | Full research paper (in preparation for IEEE TKDE submission) |
| [**Research Dashboard**](https://rolffcoelho-bravo.github.io/SOVEREIGN-OPS-2.0/dashboard.html) | Interactive project frontpage with live metrics and methodology visualization |
| [**Technical Report**](docs/TECHNICAL_REPORT.md) | Complete methodology, mathematical foundations, and empirical findings |
| [Product Contract](PRODUCT_CONTRACT.md) | 8 binding boundaries the system must respect |
| [Architecture](ARCHITECTURE.md) | Implemented vs. target design, trust boundaries |
| [Evaluation Protocol](EVALUATION_PROTOCOL.md) | 5-layer confirmatory pipeline specification |
| [Threat Model](THREAT_MODEL.md) | Attack surfaces and mitigations |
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
| Data | NumPy, SciPy, Polars, PyArrow, Parquet |
| ML | scikit-learn (Isolation Forest, PAM clustering) |
| Spectral Analysis | Airy wavelet CWT engine (GMW β=3, γ=3), first principles |
| Information Theory | Rényi entropy α-profiling, KL/Jensen-Shannon divergence |
| Uncertainty | Conformal prediction, Dempster-Shafer theory of evidence |
| Statistics | Custom 5-layer non-parametric pipeline (1,138 lines) |
| Change-Point | CUSUM with drift correction |
| Transfer Validation | 5-pillar structural+statistical cross-domain engine |
| CI | GitHub Actions (ruff, format, mypy, pytest, smoke, secrets, audit) |
| Package Management | uv (locked, reproducible) |
| Reproducibility | Zenodo (DOI-pinned), SHA-256 provenance chains |

## Data Transparency

This project maintains strict separation between three data categories:

| Category | Purpose | Location |
|---|---|---|
| **Real datasets** | Empirical validation across 3 sectors | Downloaded at runtime via acquisition scripts; never committed to git |
| **Test fixtures** | 948 deterministic unit tests | Generated by test factories in `tests/conftest.py` |
| **Empirical results** | Published findings from real data runs | JSON artefacts in `evidence/` with SHA-256 provenance chains |

Raw datasets are **never redistributed**, only referenced by DOI and downloaded from original sources with cryptographic verification. All 948 tests run on deterministic test fixtures without any data download. From release 2.2.0, empirical results come exclusively from real datasets. Releases up to v2.1.4 did not meet this standard: see [CORRECTIONS.md](CORRECTIONS.md).

For complete provenance details, licensing, and verification steps, see **[Data Transparency Notice](docs/DATA_NOTICE.md)**.

## Public and Private Boundary

This repository (`SOVEREIGN-OPS-2.0`) contains the open research platform. Proprietary algorithms, commercial methods, and sensitive configurations live in a separate private repository. The public project is fully functional without private components.

## Citation

**Scientific Working Paper:** [DARP: A Reliability Framework with Structured Abstention and Provable Cross-Domain Transfer for Critical Infrastructure](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7800759)

```bibtex
@software{shockbridgepulse_sovereign_ops_2026,
  author       = {Pereira, Rodolfo},
  title        = {DARP: A Reliability Framework with Structured Abstention
                  and Provable Cross-Domain Transfer for Critical Infrastructure},
  year         = {2026},
  organization = {ShockBridge Pulse Research Lab},
  url          = {https://github.com/rolffcoelho-bravo/sovereign-ops-2.0},
  doi          = {10.5281/zenodo.24364517},
  version      = {2.1.4},
  note         = {DARP, SEES, ASRD, CDTV, SACP, Airy wavelets, conformal prediction,
                  Dempster-Shafer fusion, Hill-estimator tail correction,
                  5-layer confirmatory evaluation, 4-sector cross-domain validation}
}
```

## License

Apache License 2.0. See [LICENSE](LICENSE) for details.

Dataset licenses are separate and documented in [DATA_RIGHTS.md](DATA_RIGHTS.md).

---

*Rodolfo Pereira: ShockBridge Pulse Research Lab · [shockbridgepulse.com](https://shockbridgepulse.com)*
