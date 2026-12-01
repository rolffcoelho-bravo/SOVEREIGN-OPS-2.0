<div align="center">

# SOVEREIGN OPS 2.0

### Domain-Aware Reliability Protocol (DARP)

**Abstention-First Anomaly Detection with Cryptographic Provenance**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24364517.svg)](https://doi.org/10.5281/zenodo.24364517)
[![CI](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/actions/workflows/ci.yml/badge.svg)](https://github.com/rolffcoelho-bravo/sovereign-ops-2.0/actions)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-918%20passing-brightgreen.svg)](#development-status)
[![mypy](https://img.shields.io/badge/mypy-strict-blue.svg)](#technology-stack)
[![Contracts](https://img.shields.io/badge/contracts-99%20frozen-purple.svg)](#architecture)

<br>

[**Live Dashboard**](https://rolffcoelho-bravo.github.io/SOVEREIGN-OPS-2.0/dashboard.html) ·
[**Technical Report**](docs/TECHNICAL_REPORT.md) ·
[**Quick Start**](#quick-start) ·
[**Key Findings**](#key-findings)

</div>

<br>

---

## What is Sovereign Ops?

Mission-critical telemetry systems (spacecraft housekeeping, wind-turbine SCADA, fleet diagnostics) share a structural problem: anomaly detection models produce scores, but operators need **decisions**. They especially need to know when the system **should not decide** because data quality, evidence coverage, or regime novelty renders any conclusion unreliable.

**Sovereign Ops** is a research software platform that implements the **Domain-Aware Reliability Protocol (DARP)**: a shared governance layer for alerting, abstention, and evidence synthesis across physically distinct telemetry domains.

> **The key contribution is not a new anomaly detector.** It is a structured decision framework that separates *what is shared* (contracts, abstention vocabulary, evaluation protocol, provenance) from *what must remain domain-specific* (preprocessing, physical models, event definitions).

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

Every decision flows through a priority-ordered taxonomy. The system never produces a bare anomaly score. Instead, it returns one of five typed outcomes:

| Priority | Outcome | Meaning |
|:---:|---|---|
| **P1** | `BLOCK_DATA_INTEGRITY` | Source provenance or hash verification failed. Halt. |
| **P2** | `DEGRADED_SERVICE` | Upstream component unavailable. Degrade gracefully. |
| **P3** | `ABSTAIN_INSUFFICIENT_EVIDENCE` | Data quality or coverage too low to decide. Abstain. |
| **P4** | `SUPPORTED_ALERT` | Evidence supports anomaly investigation. Actionable. |
| **P5** | `INVESTIGATE` | Mixed evidence. Human review warranted. |

Each decision carries typed evidence citations, model provenance hashes, and an explicit abstention reason when applicable.

## Why This Matters

A turbine SCADA system with 40% missing data should return `ABSTAIN_INSUFFICIENT_EVIDENCE`, not a low-confidence alert that an operator might act on.

Standard anomaly detectors give you a score. DARP gives you a **verdict with an audit trail**: what evidence supports it, what evidence was missing, and whether the system had enough information to decide at all.

<br>

---

## Key Findings

<div align="center">

```mermaid
%%{init: {'theme':'dark','themeVariables':{'primaryColor':'#1a3a5c','primaryTextColor':'#e8eaf0','primaryBorderColor':'#4a9eff','lineColor':'#4a9eff','secondaryColor':'#0a3020','tertiaryColor':'#2d1d5e'}}}%%
graph TB
    subgraph findings ["Empirical Results"]
        direction TB
        A["<b>Airy Wavelet Superiority</b><br/>1.9x more discriminative than Haar (ESA)<br/>1.8x more discriminative than Haar (EDP)<br/>JSD: 0.361 vs 0.193 (ESA) | 0.311 vs 0.173 (EDP)"]
        B["<b>Cross-Domain Transfer: VALIDATED</b><br/>5/5 pillars passed<br/>Structural Isomorphism | Pipeline Fidelity<br/>Regime Transfer | Decision Boundary | Provenance Chain"]
        C["<b>Conformal Coverage: 0.950</b><br/>Distribution-free guarantee<br/>Finite-sample validity for any distribution"]
        D["<b>SEES Anomaly Scores</b><br/>ESA: 0.681 | EDP: 0.553<br/>Dempster-Shafer plausibility of anomaly"]
    end
    
    style A fill:#0a3020,stroke:#22c55e,color:#e8eaf0
    style B fill:#1a3a5c,stroke:#4a9eff,color:#e8eaf0
    style C fill:#2d1d5e,stroke:#8b5cf6,color:#e8eaf0
    style D fill:#401040,stroke:#c060e0,color:#e8eaf0
```

</div>

| Metric | ESA (Spacecraft) | EDP (Wind Turbine) | Interpretation |
|---|:---:|:---:|---|
| **Airy wavelet JSD** | 0.361 | 0.311 | Spectral divergence between normal and anomalous regimes |
| **Haar wavelet JSD** | 0.193 | 0.173 | Baseline comparison (replaced by Airy) |
| **Discrimination ratio** | **1.9x** | **1.8x** | Airy wavelets nearly double the spectral separation |
| **Conformal coverage** | 0.950 | 0.950 | Distribution-free guarantee maintained |
| **SEES score** | 0.681 | 0.553 | Fused anomaly plausibility (Dempster-Shafer) |
| **CDTV verdict** | | **TRANSFER_VALIDATED** | 5/5 structural pillars passed |

<br>

---

## Novel Methodology

SOVEREIGN OPS introduces four novel methodological pillars, each implemented from first principles with zero external signal-processing dependencies.

### I. 5-Layer Confirmatory Evaluation (G5)

A non-parametric confirmatory evaluation pipeline combining five statistical layers not found together in standard ML evaluation:

| Layer | Method | Purpose |
|:---:|---|---|
| L1 | Wilcoxon signed-rank test | Non-parametric paired comparison |
| L2 | Holm-Bonferroni correction | Step-down family-wise error rate control |
| L3 | Cliff's delta | Non-parametric ordinal effect size [-1, +1] |
| L4 | BCa bootstrap confidence intervals | Bias-corrected intervals (10,000 resamples) |
| L5 | Kendall's W | Rank concordance across chronological splits |

All five layers produce immutable Pydantic contracts with SHA-256 provenance chains.

### II. Spectral-Entropic Evidence Synthesis (SEES, G7)

A four-component framework for multi-domain anomaly characterisation that fuses signal-theoretic, information-theoretic, and uncertainty-aware evidence into a single auditable score.

<div align="center">

```mermaid
flowchart TD
    TS["Time-Series Data"] --> P1["<b>P1: Airy Wavelet CWT</b><br/>GMW(beta=3, gamma=3)<br/>Optimal time-frequency resolution"]
    RES["Residuals"] --> P2["<b>P2: Renyi Entropy</b><br/>alpha-spectrum profiling<br/>Tail-sensitive distributional shifts"]
    NC["Nonconformity Scores"] --> P3["<b>P3: Conformal Prediction</b><br/>Distribution-free coverage<br/>Finite-sample guarantee"]
    P1 --> |"Spectral Score"| P4["<b>P4: Dempster-Shafer Fusion</b><br/>Belief/plausibility intervals<br/>Explicit conflict mass"]
    P2 --> |"Entropy Score"| P4
    P3 --> |"Conformal Score"| P4
    P4 --> SEES["<b>SEES Score</b><br/>Pl(anomaly)"]
    
    style P1 fill:#083d4d,stroke:#06b6d4,color:#e8eaf0
    style P2 fill:#401040,stroke:#c060e0,color:#e8eaf0
    style P3 fill:#2d1d5e,stroke:#8b5cf6,color:#e8eaf0
    style P4 fill:#0a3020,stroke:#22c55e,color:#e8eaf0
    style SEES fill:#1a3a5c,stroke:#4a9eff,color:#e8eaf0
```

</div>

**P1 uses Airy wavelets** (Generalised Morse Wavelet family with beta=3, gamma=3), which achieve near-Gaussian symmetry in both time and frequency domains with optimal time-bandwidth product. These replace Haar and Morlet wavelets for superior multi-resolution spectral analysis.

Each asset receives a structural label (`spectral_dominant`, `entropic_dominant`, `joint_dominant`, or `ambiguous`) that reveals *why* an anomaly was flagged, not just *whether* it was flagged.

### III. Adaptive Spectral Regime Detection (ASRD, G8)

A four-component online regime detection framework that extends SEES from static analysis to temporal tracking:

| Pillar | Method | Key Property |
|---|---|---|
| **Spectral Tracking** | Sliding-window Jensen-Shannon divergence on Airy scalograms | Continuous spectral evolution monitoring |
| **Change-Point Detection** | CUSUM (cumulative sum) with drift correction | Detects sustained spectral shifts |
| **Regime Classification** | Entropy-signature PAM clustering with silhouette validation | Unsupervised regime discovery |
| **Regime-Conditioned Scoring** | Per-regime conformal prediction with adaptive calibration | Distribution-free scoring that respects regime boundaries |

### IV. Cross-Domain Transfer Validation (CDTV, G9)

A five-pillar statistical framework that validates whether the entire analytical pipeline generalises across fundamentally different operational domains:

| Pillar | Method | Validates |
|---|---|---|
| Structural Isomorphism | Chi-squared/Fisher exact + Cramer's V | Decision distributions match across domains |
| Pipeline Fidelity | Mann-Whitney U on spectral distributions | Processing pipelines produce compatible feature profiles |
| Regime Transfer | Stability coherence + transition density | Regime dynamics transfer consistently |
| Decision Boundary | Conformal threshold convergence | Calibration thresholds converge to compatible operating points |
| Provenance Chain | End-to-end SHA-256 verification | Complete audit trail from source to decision |

**Transfer verdict:** 5/5 pillars pass = `TRANSFER_VALIDATED` | 3-4/5 = `PARTIAL_TRANSFER` | 2 or fewer = `TRANSFER_REJECTED`

<br>

---

## Architecture

<div align="center">

```mermaid
graph TB
    DE["<b>Decision Envelope</b><br/>5-outcome taxonomy<br/>Priority cascade"]
    ESA["<b>ESA Domain</b><br/>Spacecraft telemetry<br/>3 missions, 11.6 GB"]
    GOV["<b>DARP Governance</b><br/>Contracts, Abstention Protocol<br/>Evaluation, G5 Statistics"]
    EDP["<b>EDP Domain</b><br/>Wind turbine SCADA<br/>4 turbines, 188.8 MB"]
    SDL["<b>Sovereign Data Layer</b><br/>SHA-256 + MD5<br/>DOI-pinned, Resumable"]
    G5["<b>G5 Confirmatory</b><br/>Wilcoxon, Holm, Cliff's delta<br/>BCa Bootstrap, Kendall's W"]
    SEES["<b>G7 SEES</b><br/>Airy Wavelet, Renyi Entropy<br/>Conformal, Dempster-Shafer"]
    ASRD["<b>G8 ASRD</b><br/>Spectral Tracking, CUSUM<br/>PAM Clustering, Regime Conformal"]
    CDTV["<b>G9 CDTV</b><br/>5-Pillar Transfer Validation<br/>Cross-Domain Proof"]
    OBS["<b>G6 Observability</b><br/>Pipeline Logger, Metrics<br/>Stage Timing, Audit Trail"]

    DE --> ESA & GOV & EDP
    ESA & GOV & EDP --> SDL
    GOV --> G5
    G5 --> SEES
    SEES --> ASRD
    ASRD --> CDTV
    GOV --> OBS

    style DE fill:#1a3a5c,stroke:#3987e5,color:#f0efec
    style ESA fill:#3a2010,stroke:#d95926,color:#f0efec
    style GOV fill:#0a3020,stroke:#199e70,color:#f0efec
    style EDP fill:#3a2010,stroke:#d95926,color:#f0efec
    style SDL fill:#302a08,stroke:#c98500,color:#f0efec
    style G5 fill:#2a1040,stroke:#9070e0,color:#f0efec
    style SEES fill:#401040,stroke:#c060e0,color:#f0efec
    style ASRD fill:#401020,stroke:#e04060,color:#f0efec
    style CDTV fill:#3a2a08,stroke:#e09020,color:#f0efec
    style OBS fill:#103040,stroke:#60a0c0,color:#f0efec
```

</div>

**Key architectural decisions:**

- **Contract-first design.** All data flows through immutable Pydantic models (`extra="forbid"`, `frozen=True`). `canonical_json()` + `sha256_digest()` for deterministic hashing. 99 frozen contract types.
- **Domain isolation.** Evidence cannot cross domain boundaries (enforced at the type level). No ESA model output ever enters an EDP decision envelope.
- **Cryptographic provenance.** SHA-256 chains from source bytes through every decision. DOI-pinned datasets with dual-hash verification.
- **Abstention-aware scoring.** Precision/recall/F1 computed only over non-abstaining subsets; coverage = 1 minus abstention rate.
- **Historical replay only.** This is a research platform for offline analysis. No connection to live satellites, wind farms, or industrial controls.

## Core Domains

| Domain | Dataset | Scale | License |
|---|---|---|---|
| **Space** | ESA Anomaly Dataset v2 ([Zenodo](https://zenodo.org/records/15237121)) | 11.6 GB, 3 missions | CC BY 3.0 IGO |
| **Energy** | EDP Onshore Wind Farm SCADA v2 ([Mendeley](https://data.mendeley.com/datasets/zjxjnjp3xs/2)) | 188.8 MB, 4 turbines | CC BY 4.0 |

Additional domains (Scania fleet, HAI security testbed, TraCSS orbital) are registered but deferred until core governance works end-to-end.

## Development Status

**100% complete. All 10 gates passed.** 918 tests across 38 test modules. 41 source modules. 12,952 lines. mypy strict.

| Gate | Status | Description | Tests |
|:---:|:---:|---|:---:|
| G0 | Done | Foundation: contracts, API skeleton, CI, threat model | 38 |
| G1 | Done | Data sovereignty: cryptographic provenance, DOI-pinned acquisition | 72 |
| G2 | Done | Structural audit: domain parsers, quality profiler, schema validation | 110 |
| G3 | Done | Baseline models: Z-Score (MAD), Isolation Forest, abstention-aware eval | 169 |
| G4 | Done | DARP core: pipeline orchestrator, decision engine, evidence chains | 199 |
| G5 | Done | Confirmatory eval: 5-layer statistical pipeline | 365 |
| G6 | Done | Observability: pipeline logger, metrics, stage timing, audit trail | 410 |
| G7 | Done | SEES: Airy wavelet spectral, Renyi entropy, conformal, Dempster-Shafer | 548 |
| G8 | Done | ASRD: adaptive spectral regime detection (tracking, CUSUM, PAM, regime conformal) | 802 |
| G9 | Done | CDTV: cross-domain transfer validation (5-pillar generalization proof) | 918 |

<div align="center">

```mermaid
%%{init: {'theme':'dark'}}%%
xychart-beta
    title "Test Growth by Gate"
    x-axis ["G0","G1","G2","G3","G4","G5","G6","G7","G8","G9"]
    y-axis "Cumulative Tests" 0 --> 1000
    bar [38,72,110,169,199,365,410,548,802,918]
```

</div>

## Quick Start

**Requirements:** Python 3.12+, [uv](https://docs.astral.sh/uv/) 0.13.6+

```bash
# Clone and install
git clone https://github.com/rolffcoelho-bravo/sovereign-ops-2.0.git
cd sovereign-ops-2.0
uv sync --locked

# Run the full test suite (918 tests)
uv run --locked pytest

# Run the empirical demonstration
uv run --locked python scripts/run_empirical_demo.py
# Produces 26 JSON artefacts in evidence/empirical_demo/

# Quick vignette (synthetic data, runs in under 1 second)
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

## Repository Structure

```
sovereign-ops-2.0/
|
+-- src/sovereign_ops/         41 modules, 12,952 lines
|   +-- contracts.py           Immutable Pydantic contracts (22 frozen types)
|   +-- pipeline.py            DARP pipeline orchestrator
|   +-- decision_engine.py     Five-outcome decision envelope
|   +-- statistics.py          5-layer confirmatory pipeline (1,138 lines)
|   +-- spectral.py            Airy wavelet CWT engine
|   +-- entropy.py             Renyi entropy profiling
|   +-- conformal.py           Distribution-free conformal prediction
|   +-- synthesis.py           Dempster-Shafer fusion + SEES orchestrator
|   +-- spectral_tracking.py   Sliding-window spectral tracking
|   +-- regime_classifier.py   PAM clustering
|   +-- regime_conformal.py    Regime-conditioned conformal scoring
|   +-- asrd_pipeline.py       ASRD pipeline orchestrator
|   +-- transfer_validation.py 5-pillar cross-domain transfer engine
|   +-- esa_parser.py          ESA telemetry parser
|   +-- edp_parser.py          EDP SCADA parser
|   +-- ...                    (26 additional modules)
|
+-- tests/                     38 test modules (918 tests)
+-- scripts/                   Verification, packaging, demo, figures
+-- docs/                      Dashboard, technical report, figures
|   +-- dashboard.html         Interactive research dashboard (GitHub Pages)
|   +-- TECHNICAL_REPORT.md    Full technical report
|   +-- figures/               8 SVG + PNG publication figures
+-- r_package/                 R interface via reticulate
+-- evidence/                  Machine-readable verification artefacts
+-- .github/workflows/         CI pipeline (7-step)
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

## Documentation

| Document | Description |
|---|---|
| [**Research Dashboard**](https://rolffcoelho-bravo.github.io/SOVEREIGN-OPS-2.0/dashboard.html) | Interactive project frontpage with live metrics and methodology visualization |
| [**Technical Report**](docs/TECHNICAL_REPORT.md) | Complete methodology, mathematical foundations, and empirical findings |
| [Product Contract](PRODUCT_CONTRACT.md) | 8 binding boundaries the system must respect |
| [Architecture](ARCHITECTURE.md) | Implemented vs. target design, trust boundaries |
| [Evaluation Protocol](EVALUATION_PROTOCOL.md) | 5-layer confirmatory pipeline specification |
| [Threat Model](THREAT_MODEL.md) | Attack surfaces and mitigations |
| [Dataset Registry](DATASET_REGISTRY.md) | Source metadata, DOIs, access constraints |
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
| Spectral Analysis | Airy wavelet CWT engine (GMW beta=3, gamma=3), first principles |
| Information Theory | Renyi entropy alpha-profiling, KL/Jensen-Shannon divergence |
| Uncertainty | Conformal prediction, Dempster-Shafer theory of evidence |
| Statistics | Custom 5-layer non-parametric pipeline (1,138 lines) |
| Change-Point | CUSUM with drift correction |
| Transfer Validation | 5-pillar structural+statistical cross-domain engine |
| CI | GitHub Actions (ruff, format, mypy, pytest, smoke, secrets, audit) |
| Package Management | uv (locked, reproducible) |
| Reproducibility | Zenodo (DOI-pinned), SHA-256 provenance chains |

## Public and Private Boundary

This repository (`SOVEREIGN-OPS-2.0`) contains the open research platform. Proprietary algorithms, commercial methods, and sensitive configurations live in a separate private repository. The public project is fully functional without private components.

**Data policy:** Raw datasets are never committed. Acquisition scripts download from original sources with cryptographic verification. All derived artefacts are traceable to their source DOI and file hashes.

## Citation

```bibtex
@software{shockbridgepulse_sovereign_ops_2026,
  author       = {Pereira, Rodolfo},
  title        = {Sovereign Ops: Domain-Aware Reliability Protocol for
                  Mission-Critical Anomaly Detection},
  year         = {2026},
  organization = {ShockBridge Pulse Research Lab},
  url          = {https://github.com/rolffcoelho-bravo/sovereign-ops-2.0},
  doi          = {10.5281/zenodo.24364517},
  version      = {1.0.0},
  note         = {DARP, SEES, ASRD, CDTV, Airy wavelets, conformal prediction,
                  Dempster-Shafer fusion, 5-layer confirmatory evaluation}
}
```

## License

Apache License 2.0. See [LICENSE](LICENSE) for details.

Dataset licenses are separate and documented in [DATA_RIGHTS.md](DATA_RIGHTS.md).

---

<div align="center">

*ShockBridge Pulse Research Lab · [shockbridgepulse.com](https://shockbridgepulse.com)*

</div>
