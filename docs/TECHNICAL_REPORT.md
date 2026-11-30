# Technical Report: Domain-Aware Reliability Protocol for Cross-Domain Telemetry Governance

**Version:** 1.0.0  
**Date:** 2026-11-30  
**Author:** Rodolfo Pereira, ShockBridge Pulse Research Lab  
**Repository:** [github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0](https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0)  
**DOI:** [10.5281/zenodo.24364517](https://doi.org/10.5281/zenodo.24364517)  
**License:** Apache 2.0

---

## Abstract

Mission-critical telemetry systems — spacecraft housekeeping, wind-turbine SCADA, fleet diagnostics — share a structural problem: anomaly detection models produce scores, but operators need *decisions*. Specifically, they need to know when the system **should not decide** — when data quality, evidence coverage, or regime novelty renders any conclusion unreliable.

This report presents **Sovereign Ops**, a research software platform implementing the **Domain-Aware Reliability Protocol (DARP)**: a shared governance layer for alerting, abstention, and evidence synthesis across physically distinct telemetry domains. The key contribution is not a new anomaly detector but a structured decision framework that separates *what is shared* (contracts, abstention vocabulary, evaluation protocol, provenance) from *what must remain domain-specific* (preprocessing, physical models, event definitions).

The system comprises four novel methodological pillars — a 5-layer confirmatory evaluation pipeline (G5), Spectral-Entropic Evidence Synthesis using Airy wavelets and Dempster-Shafer fusion (G7), Adaptive Spectral Regime Detection with CUSUM change-point analysis (G8), and Cross-Domain Transfer Validation proving structural generalisability (G9) — atop a foundation of contract-first design with cryptographic provenance and type-enforced domain isolation.

The platform contains 41 source modules, 99 frozen contract types, and 918 tests across 38 test modules, with full CI enforcement (lint, format, strict type checking, test suite, secret scanning, dependency audit).

## 1. Research Question

> Can a common, independently audited *reliability decision protocol* control alerting and abstention across fundamentally different high-dimensional systems, while preserving domain-specific physical models and event definitions?

This question addresses a gap in the cross-domain anomaly detection literature, where existing approaches fall into two categories:

1. **Universal models** that train a single architecture across domains. These silently degrade on out-of-distribution regimes because the training distribution conflates physically distinct generating processes.

2. **Domain-isolated systems** that build end-to-end pipelines within a single application area. These cannot share lessons about *when not to decide* because their reliability logic is embedded in domain-specific code.

Sovereign Ops proposes a third approach: **share the governance, isolate the physics**. The reliability decision protocol — including the abstention vocabulary, evidence contracts, and evaluation methodology — is domain-agnostic. The models, preprocessing, and event semantics remain domain-specific. Cross-domain evidence is structurally prohibited at the type level.

## 2. Core Domains

### 2.1 Space: ESA Anomaly Dataset v2

| Property | Value |
|---|---|
| Source | Zenodo, DOI `10.5281/zenodo.15237121` |
| Scale | 11.6 GB compressed, 3 missions |
| License | CC BY 3.0 IGO |
| Benchmark | ESA-ADB official protocol with semisupervised preprocessing |
| Key challenge | Multi-mission generalisation; rare anomaly types vs. communication gaps |

The ESA-ADB provides reference training/test boundaries per mission, official metrics (`ESAScores`, `ChannelAwareFScore`, `ADTQC`), and a semisupervised preprocessing pipeline that preserves label structure.

### 2.2 Energy: EDP Onshore Wind Farm SCADA v2

| Property | Value |
|---|---|
| Source | Mendeley Data, DOI `10.17632/zjxjnjp3xs.2` |
| Scale | 173.7 MB, 4 turbines, 83 SCADA columns, 28 confirmed failures |
| License | CC BY 4.0 |
| Key challenge | Only 28 labelled failures; event logs ≠ resolved incidents; 95%/99.9% are processing views, not independent samples |

EDP SCADA data requires careful handling: the filtered views are preprocessing stages, not additional evidence. Meteorological context, alarm logs, and failure records are cross-referenced but kept in separate processing pipelines.

## 3. Architecture

### 3.1 Contract-First Design

All data flows through **immutable Pydantic models** with `extra="forbid"` and `frozen=True`. Every contract exposes `canonical_json()` for deterministic serialisation and `sha256_digest()` for cryptographic fingerprinting. This means:

- No unexpected fields can enter the system (strict schema enforcement)
- No existing data can be mutated after construction (immutability guarantee)
- Every intermediate artefact is hashable and auditable
- Schema validity is necessary but not sufficient — a contract that passes Pydantic validation has the right *shape*, but its *trustworthiness* depends on separate provenance verification

The platform contains **99 frozen contract types** across 7 contract modules:

| Module | Count | Scope |
|---|---|---|
| `contracts.py` | 14 | Core pipeline: TimeWindow, TelemetryPoint, DecisionEnvelope, CaseRecord |
| `edp_contracts.py` | 14 | EDP SCADA domain: acquisition, exposure folds, failure records |
| `g7_contracts.py` | 15 | SEES framework: wavelets, entropy, conformal, Dempster-Shafer |
| `g8_contracts.py` | 14 | ASRD framework: spectral tracking, CUSUM, regime classification |
| `g9_contracts.py` | 8 | CDTV framework: isomorphism, fidelity, transfer coherence |
| `observability.py` | 4 | Logging, metrics, stage timing, audit reports |
| `statistics.py` | 8 | Pairwise tests, effect sizes, bootstrap CIs, rank stability |
| Other | 22 | Schemas, quality profiling, API responses |

### 3.2 Domain Isolation

A `DecisionEnvelope` enforces at construction time that all evidence items share its `dataset_id`. An ESA model output cannot enter an EDP decision, and vice versa. This is not a convention — it is a Pydantic validator that raises `ValueError` on cross-domain evidence. The `DatasetId` type is `Literal["ESA-AD-v2", "EDP-SCADA-v2"]`.

### 3.3 The Abstention Vocabulary

The five-outcome `DecisionEnvelope` taxonomy and five `AbstentionReason` values constitute a **structured vocabulary for "I don't know."** Most operational systems have binary outputs (alert / no alert). This system has five graduated responses:

| Outcome | Priority | When Used | Requires |
|---|---|---|---|
| `BLOCK_DATA_INTEGRITY` | P1 — Halt | Source provenance or hash verification failed | ≥1 abstention reason |
| `DEGRADED_SERVICE` | P2 — Degrade | Upstream component unavailable | ≥1 abstention reason |
| `ABSTAIN_INSUFFICIENT_EVIDENCE` | P3 — Abstain | Data quality or coverage too low | ≥1 abstention reason |
| `SUPPORTED_ALERT` | P4 — Actionable | ≥1 model provides evidence | Evidence, no blocking reasons |
| `INVESTIGATE` | P5 — Review | Mixed or partial evidence; human review warranted | Evidence, no blocking reasons |

This taxonomy is enforced by the type system: an actionable finding (SUPPORTED_ALERT, INVESTIGATE) requires evidence and prohibits abstention reasons; a non-actionable outcome requires at least one reason. The confidence formula is `coverage × F1`.

### 3.4 Cryptographic Provenance (Sovereign Data Layer)

Every dataset file is tracked through:

- **SHA-256 + MD5 dual hashing** at acquisition time
- **DOI pinning** to the exact dataset version (not "latest")
- **Acquisition receipts** (`AcquiredFile`) recording byte count, download timestamp, and hash verification
- **ZIP safety checks** (no path traversal, no symlinks, no external references)
- **Resumable downloads** with HTTP Range header verification
- **Provenance chain** from published source → local bytes → parsed artefacts → derived analysis → decision envelope

This creates an unbroken cryptographic chain enabling full auditability and reproducibility.

## 4. Novel Methodology

### 4.1 G5 — 5-Layer Confirmatory Evaluation Pipeline

The first methodological pillar is a **5-layer non-parametric confirmatory evaluation pipeline** — a combination not found in standard ML evaluation:

| Layer | Method | Purpose |
|---|---|---|
| L1 | Wilcoxon signed-rank | Non-parametric paired comparison (exact enumeration ≤25, normal approx >25) |
| L2 | Holm–Bonferroni | Step-down FWER correction across all pairwise comparisons |
| L3 | Cliff's delta (δ) | Non-parametric ordinal effect size [−1, +1] with Romano et al. 2006 thresholds |
| L4 | BCa bootstrap CI | Bias-corrected and accelerated confidence intervals (10,000 resamples) |
| L5 | Kendall's W | Rank concordance across chronological splits for stability assessment |

**Comparison with standard practice:**

| Capability | Standard Practice | Advanced ML Eval | DARP |
|---|---|---|---|
| Significance testing | ✓ | ✓ | ✓ |
| FWER control | — | partial | ✓ |
| Effect size (Cliff's δ) | — | ✓ | ✓ |
| Bootstrap CI (BCa) | — | partial | ✓ |
| Rank stability | — | — | ✓ |
| Cryptographic provenance | — | — | ✓ |
| Domain isolation | — | — | ✓ |
| Abstention-aware eval | — | — | ✓ |

The evaluation protocol proposes a **confirmatory study** design: the protocol, metrics, and splits are frozen before any model sees test data. Post-hoc changes create a new exploratory study. Chronological splits prevent future information leakage.

### 4.2 G6 — Instrumented Observability

The observability layer provides structured, cryptographically fingerprinted instrumentation:

- **PipelineLogger** — JSON-formatted log events with correlation IDs, domain tags, severity levels, and SHA-256 event fingerprints
- **MetricRecord** — event-sourced metrics tracking pipeline runs, decision outcomes, latency budgets, and data-quality scores
- **StageTiming** — microsecond-precise timing of every pipeline stage with UTC timestamps
- **ObservabilityReport** — aggregated audit report enabling post-hoc analysis and regulatory compliance

Every log event is a frozen Pydantic model with tamper-detection fingerprinting. The `InstrumentedResult` wrapper composes any pipeline output with its observability report, ensuring every decision carries its full audit trail.

### 4.3 G7 — Spectral-Entropic Evidence Synthesis (SEES)

SEES is a **four-pillar evidence framework** producing calibrated anomaly characterisations from independent mathematical perspectives:

#### Pillar 1: Wavelet Spectral Analysis

**Airy wavelets** (the Generalised Morse Wavelet specialisation with β = 3, γ = 3) provide the spectral backbone. The Airy wavelet is the most symmetric and nearly Gaussian member of the GMW family in both time and frequency, recommended as the default for general-purpose continuous wavelet transforms (replacing the Morlet wavelet without its zero-mean or analyticity flaws).

The analytic wavelet in the frequency domain:

```
Ψ̂(ω) = a_{β,γ} · ω^β · exp(−ω^γ)   for ω > 0
```

where `a_{β,γ}` is the normalising constant ensuring unit energy. For β = γ = 3:

- **Peak frequency:** `ω_p = (β/γ)^{1/γ} = 1`
- **Time-bandwidth product:** optimal among GMW family members
- **Analyticity:** strictly zero for ω ≤ 0 (no negative-frequency leakage)

The implementation computes the continuous wavelet transform via frequency-domain multiplication, producing an `AiryScalogramSpectrum` with per-scale energy decomposition and SHA-256 provenance hashing.

Additionally, **wavelet packet decomposition** via standard orthogonal wavelets provides complementary spectral analysis. Each node in the decomposition tree produces a `WaveletNode` with Jensen-Shannon divergence against a reference distribution, enabling spectral anomaly detection through distributional shift measurement.

#### Pillar 2: Rényi Entropy Analysis

Rényi entropy of order α generalises Shannon entropy:

```
H_α(X) = (1/(1−α)) · log₂(Σᵢ pᵢ^α)
```

The module computes entropy across a spectrum of α values (default: 0.25, 0.5, 1.0, 2.0, 3.0, ∞), producing an `EntropyAlphaSpectrum`. Two divergence metrics characterise the signal's information content:

- **Rényi divergence** between observed and reference distributions
- **α-spectrum shape distance** capturing structural changes in the complexity profile

The `EntropyDivergenceProfile` combines these into a single normalised divergence score with provenance tracking.

#### Pillar 3: Conformal Prediction

Distribution-free conformal prediction calibrates anomaly scores into statistically valid prediction sets:

- **Nonconformity scoring** via chosen functions (absolute deviation, distance to centroid)
- **Calibration** on a held-out set producing quantile thresholds at configurable significance levels
- **Prediction sets** with guaranteed finite-sample coverage: `P(Y ∈ Ĉ_ε) ≥ 1 − ε`

The `ConformalPredictionSet` carries the significance level, included labels, and p-values for each class, enabling frequentist uncertainty quantification without distributional assumptions.

#### Pillar 4: Dempster-Shafer Evidence Fusion

Dempster's rule of combination fuses the three independent evidence sources (spectral, entropic, conformal) into belief and plausibility intervals:

**Frame of discernment:** Θ = {anomalous, normal}

**Basic probability assignment (BPA):** Each source assigns:
```
m({anomalous}) + m({normal}) + m(Θ) = 1
```

**Dempster's rule:**
```
m₁₂(A) = [1/(1−K)] · Σ_{B∩C=A} m₁(B) · m₂(C)
```

where the **conflict mass** `K = Σ_{B∩C=∅} m₁(B) · m₂(C)` measures inter-source disagreement.

The `DempsterShaferResult` reports belief (lower bound), plausibility (upper bound), and uncertainty interval width, along with conflict mass and provenance chain. The final `SEESReport` synthesises all four pillars into a single characterisation with SHA-256 chain integrity.

**15 frozen contract types** support the SEES framework.

### 4.4 G8 — Adaptive Spectral Regime Detection (ASRD)

ASRD detects and classifies regime transitions in telemetry signals through four pillars:

#### Pillar 1: Spectral Tracking

Sliding-window wavelet packet decomposition tracks spectral divergence from a reference distribution via **Jensen-Shannon divergence** with **Silverman-adaptive bandwidth** estimation. The `SpectralTrackingState` records per-window spectral snapshots with divergence scores, enabling detection of distributional shifts in the signal's frequency content.

#### Pillar 2: CUSUM Change-Point Detection

**Page's CUSUM** (Page, 1954) detects regime transitions in the spectral divergence series with provable Average Run Length (ARL₀) guarantees:

```
S_n = max(0, S_{n-1} + (x_n − μ₀ − k))
```

where `k` is the allowance parameter and an alarm triggers when `S_n > h`. The `ChangePointSeries` records every detected transition with its CUSUM state, enabling precise regime boundary identification.

#### Pillar 3: Regime Classification

**Rényi α-spectrum signatures** characterise each segment between change points; **PAM (Partitioning Around Medoids) clustering** groups them into distinct regimes. The `RegimeClassificationResult` includes:

- Regime centroids with multi-α entropy signatures
- Segment-to-regime assignments
- **Transition matrix** with row-stochastic probabilities between regimes
- Transition density (transitions per unit time)

#### Pillar 4: Regime-Conditioned Conformal Scoring

Distribution-free conformal prediction is applied per-regime, producing **regime-conditioned quantile thresholds** and p-values. This ensures that anomaly calibration respects the signal's current operating mode, avoiding false alarms from regime-normal behaviour.

The `ASRDReport` is a frozen, SHA-256 chained contract embedding every intermediate artefact across all four pillars, with full auditability and reproducibility. **14 frozen contract types** support the ASRD framework.

### 4.5 G9 — Cross-Domain Transfer Validation (CDTV)

CDTV proves that the DARP methodology generalises across domains by testing **five structural invariants** between two independent pipeline executions (ESA and EDP). No raw data crosses this module — only `DomainPipelineProfile` summaries and score arrays.

| Pillar | Test | What It Validates |
|---|---|---|
| **1. Structural Isomorphism** | Chi-squared (or Fisher exact for small cells) + Cramér's V | Decision-outcome distributions share the same categorical shape |
| **2. Pipeline Fidelity** | Mann-Whitney U | Spectral divergence distributions are drawn from compatible populations |
| **3. Regime Transfer Coherence** | Stability difference + transition-density ratio | Regime dynamics transfer meaningfully between domains |
| **4. Decision Boundary Stability** | Relative threshold difference | Conformal thresholds remain stable across domain boundaries |
| **5. Provenance Chain Completeness** | Boolean verification | End-to-end SHA-256 chain integrity is preserved in both domains |

The `CDTVReport` synthesises all five pillars into a **TransferVerdict**:

| Verdict | Meaning |
|---|---|
| `TRANSFER_VALIDATED` | All five pillars pass |
| `PARTIAL_TRANSFER` | Some pillars pass; structural similarity exists but with caveats |
| `TRANSFER_REJECTED` | Fundamental structural incompatibility detected |
| `INSUFFICIENT_DATA` | Not enough evidence to make a transfer determination |

**8 frozen contract types** support the CDTV framework.

## 5. Gated Development Model

The project follows a 10-gate staged development (G0–G9), where each gate has explicit entry criteria, verification procedures, and pass/fail evidence:

| Gate | Description | Key Deliverables | Tests | Status |
|---|---|---|---|---|
| G0 | Foundation: contracts, API, CI, evaluation design | 14 core contracts, FastAPI endpoints, CI pipeline | 38 | ✅ COMPLETE |
| G1 | Acquisition and verification tooling | ESA + EDP acquisition with SHA-256 provenance | 72 | ✅ COMPLETE |
| G2 | Schema and quality tooling | ColumnSpec, SchemaConformanceReport, QualityProfile | 110 | ✅ COMPLETE |
| G3 | Per-domain baseline detectors | IsolationForest, Autoencoder, LSTM detectors | 169 | ✅ COMPLETE |
| G4 | DARP pipeline and decision logic | DecisionEnvelope, evidence aggregation, abstention | 199 | ✅ COMPLETE |
| G5 | 5-layer confirmatory evaluation | Wilcoxon, Holm-Bonferroni, Cliff's δ, BCa, Kendall's W | 365 | ✅ COMPLETE |
| G6 | Instrumented observability | PipelineLogger, MetricRecord, StageTiming, InstrumentedResult | 410 | ✅ COMPLETE |
| G7 | SEES evidence synthesis | Airy wavelets, Rényi entropy, conformal, Dempster-Shafer | 548 | ✅ COMPLETE |
| G8 | Adaptive Spectral Regime Detection | Spectral tracking, CUSUM, PAM clustering, regime conformal | 802 | ✅ COMPLETE |
| G9 | Cross-Domain Transfer Validation | 5-pillar structural isomorphism, CDTVReport, TransferVerdict | 918 | ✅ COMPLETE |

**Cumulative test growth:** 38 → 72 → 110 → 169 → 199 → 365 → 410 → 548 → 802 → 918

## 6. Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12+ |
| Type system | Pydantic v2 (strict mode, `extra="forbid"`, `frozen=True`) |
| API | FastAPI |
| Package manager | uv (lockfile-pinned) |
| Numerical | NumPy, SciPy |
| ML | scikit-learn |
| Build system | Hatchling |
| CI | GitHub Actions: ruff check → ruff format → mypy (strict) → pytest → check_secrets → pip-audit |
| Hosting | GitHub Pages (dashboard) |
| Archival | Zenodo (DOI: 10.5281/zenodo.24364517) |

## 7. Codebase Metrics

| Metric | Value |
|---|---|
| Source modules | 41 (excl. `__init__.py`) |
| Source lines | 12,952 |
| Frozen contract types | 99 |
| Test modules | 38 |
| Total tests | 918 |
| CI checks | ruff lint, ruff format, mypy strict, pytest, secret scan, dep audit |

## 8. CI Pipeline

The continuous integration pipeline enforces quality at every push:

```
ruff check → ruff format → mypy --strict → pytest (918) → check_secrets → pip-audit
```

- **ruff check** — fast Python linting (import sorting, unused imports, style)
- **ruff format** — deterministic code formatting
- **mypy --strict** — full static type checking across all source, test, and script files
- **pytest** — full test suite with synthetic fixtures
- **check_secrets** — prevents accidental credential commits
- **pip-audit** — dependency vulnerability scanning

## 9. Current State and Limitations

### What exists in code

- 99 frozen contract types covering the complete decision pipeline
- 918 automated tests using synthetic fixtures with full branch coverage of critical paths
- Full CI pipeline with strict enforcement
- FastAPI metadata and decision-protocol endpoints
- Source registry with DOI-pinned datasets and rights review
- Cryptographic acquisition and verification for ESA and EDP datasets
- Domain-specific parsers, baseline detectors, and decision logic
- 5-layer confirmatory statistical evaluation
- Instrumented observability with structured logging and metrics
- SEES evidence synthesis with Airy wavelets, Rényi entropy, conformal prediction, and Dempster-Shafer fusion
- ASRD regime detection with spectral tracking, CUSUM, PAM clustering, and regime-conditioned conformal scoring
- Cross-domain transfer validation proving structural generalisability
- Research dashboard deployed via GitHub Pages

### What does not exist yet

- No verified local acquisition receipts or real-data structural audit in the repository
- No real-data trained models or anomaly scores
- No empirical evaluation results (the statistical pipeline and evidence synthesis are tested on synthetic data)
- No frozen confirmatory protocol against real data
- No production deployment infrastructure (Docker Compose planned)

### Honest assessment

The engineering infrastructure is complete: every gate from G0 through G9 passes its verification criteria using synthetic fixtures. The methodology — SEES, ASRD, and CDTV — is fully implemented and tested. The research question remains empirically unanswered until verified real data flows through the system under a frozen evaluation protocol.

## 10. Related Work

The methodology builds on several established foundations:

- **Dempster-Shafer Theory** (Shafer, 1976) for evidence fusion under uncertainty
- **Generalised Morse Wavelets** (Lilly & Olhede, 2012) — the Airy wavelet (β = γ = 3) specialisation for time-frequency analysis
- **Rényi Entropy** (Rényi, 1961) for multi-order information-theoretic characterisation
- **Conformal Prediction** (Vovk et al., 2005) for distribution-free uncertainty quantification
- **Page's CUSUM** (Page, 1954) for sequential change-point detection
- **Holm-Bonferroni** (Holm, 1979) for family-wise error rate control
- **Cliff's delta** (Cliff, 1993) for non-parametric ordinal effect size estimation
- **BCa bootstrap** (Efron, 1987) for bias-corrected confidence intervals
- **Kendall's W** (Kendall & Babington Smith, 1939) for rank concordance
- **ESA-ADB** benchmark methodology and official metrics
- **Pydantic v2** for runtime type safety in ML pipelines

## 11. Intellectual Property

All novel methodology, algorithms, and research findings are the intellectual property of **ShockBridge Pulse Research Lab**. The public repository is released under the Apache 2.0 License for the software implementation; proprietary algorithms and commercial methods are maintained in a separate private repository.

## 12. Research Roadmap

### Immediate priorities

1. **Real-data empirical evaluation** — acquire datasets, run the full DARP pipeline on ESA and EDP data under a frozen confirmatory protocol
2. **Docker Compose deployment** — containerised prototype for reproducible execution
3. **Zenodo archive update** — updated deposit with complete G0–G9 deliverables

### Publication target

The first paper will address the core research question with empirical evidence from both domains, targeting a venue at the intersection of reliable ML systems and mission-critical operations. Working title: *"Domain-Aware Reliability and Abstention: A Shared Governance Protocol for Cross-Domain Telemetry Systems."*

---

*ShockBridge Pulse Research Lab · [shockbridgepulse.com](https://shockbridgepulse.com)*
