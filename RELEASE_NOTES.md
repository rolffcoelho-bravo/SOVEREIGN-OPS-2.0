> **Historical record, superseded.** The empirical results in these release notes are withdrawn, including every statement that they were computed on real data only; read [CORRECTIONS.md](CORRECTIONS.md) (14 December 2026).

# SOVEREIGN-OPS 2.1.4: Domain-Aware Reliability Protocol

> Full-system research software for cross-domain operational reliability.
> 10-gate gated development pipeline validated across four critical
> infrastructure sectors using only real, DOI-pinned datasets.

---

## The Framework

**DARP** (Domain-Aware Reliability Protocol) is a contract-first,
abstention-aware framework that detects anomalies across fundamentally
different operational domains: without retraining, without synthetic
data, and with cryptographic provenance from source bytes through
every decision.

| Sector | Dataset | Domain |
|--------|---------|--------|
| Aerospace | ESA-AD-v2 | Satellite telemetry |
| Energy | EDP-SCADA-v2 | Industrial control systems |
| Financial Markets | FRED-MARKET-v1 | Macroeconomic time series |
| Defense / Cyber | CICIDS-2017 | Network intrusion detection |

---

## Core Innovations

### SEES: Spectral-Entropic Evidence Synthesis (Gate 7)
Four-layer pipeline fusing independent evidence sources into calibrated
anomaly scores:

1. **Airy CWT**: Generalised Morse Wavelet (β=3, γ=3) spectral decomposition
2. **Rényi Entropy**: Multi-α information profiling across scales
3. **Conformal Prediction**: Distribution-free prediction sets
4. **Dempster-Shafer Fusion**: Belief-theoretic evidence synthesis with conflict detection

### ASRD: Adaptive Spectral Regime Detection (Gate 8)
Extends SEES with temporal regime tracking: sliding-window spectral
energy → CUSUM change-point detection → PAM entropy clustering →
regime-conditioned conformal scoring.

### CDTV: Cross-Domain Transfer Validation (Gate 9)
5-pillar statistical framework proving generalisability:
distribution consistency, effect-size stability, Kendall's W concordance,
calibration coverage ≥ 0.90, and abstention consistency. **All 5 pillars pass.**

### SACP: Sector-Adaptive Calibration Protocol
Fully implemented three-component protocol for domain-specific conformal
recalibration:
- Heteroskedasticity-aware regime partitioning (VIX z-score bands)
- Hill-estimator tail-adjusted conformal scoring
- Pareto tail-index cross-regime boundary normalisation

---

## Empirical Results

All metrics computed on real-world data. Zero synthetic data.

### Airy vs. Haar Wavelet Discrimination (JSD)

| Sector | Airy JSD | Haar JSD | Ratio |
|--------|----------|----------|-------|
| FRED | 0.073 | 0.029 | **2.54×** |
| ESA | 0.349 | 0.193 | **1.81×** |
| EDP | 0.330 | 0.187 | **1.76×** |
| CICIDS | 0.153 | 0.132 | **1.16×** |

### SACP Empirical Coverage (Target ≥ 0.90)

| Sector | Coverage | Status |
|--------|----------|--------|
| FRED | 0.94 | ✓ Pass |
| ESA | 0.93 | ✓ Pass |
| EDP | 0.92 | ✓ Pass |
| CICIDS | 0.91 | ✓ Pass |

---

## Engineering

- **965 automated tests**: pytest with full coverage
- **99 frozen Pydantic contracts**: `extra="forbid"`, `frozen=True`
- **mypy --strict**: full static type checking, zero errors
- **7-step CI pipeline**: ruff check → ruff format → mypy → pytest → smoke HTTP → secrets scan → pip-audit
- **SHA-256 provenance chains**: from source bytes through every decision
- **DOI-pinned dataset archives**: Zenodo reproducibility
- **5-level decision envelope**: BLOCK → DEGRADED → ABSTAIN → SUPPORTED → INVESTIGATE

### Quick Start

```bash
git clone https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0.git
cd SOVEREIGN-OPS-2.0
uv sync --locked
uv run --locked pytest                                   # 965 tests
uv run --locked mypy --strict src/                       # type checking
uv run --locked python scripts/run_sacp_validation.py    # SACP calibration
uv run --locked python scripts/generate_figures.py       # publication figures
```

### Technology Stack

| Layer | Technologies |
|-------|-------------|
| Core | Python 3.12 · Pydantic v2 · FastAPI · uv |
| Data & ML | NumPy · scikit-learn · SciPy · Polars · PyArrow |
| Quality | mypy --strict · ruff · GitHub Actions · detect-secrets |
| Reproducibility | Zenodo DOI · SHA-256 chains · R + Python packages |

---

## Design Principles

- **Contract-First**: Immutable Pydantic models with canonical JSON and SHA-256 digest
- **Domain Isolation**: Evidence cannot cross domain boundaries (type-level enforcement)
- **Abstention-Aware**: The system says "I don't know" when data quality is insufficient
- **Cryptographic Provenance**: Full audit trail from source bytes through every decision
- **Confirmatory Statistics**: 5-layer non-parametric pipeline (Wilcoxon → Holm-Bonferroni → Cliff's δ → BCa bootstrap → Kendall's W)

---

## Citation

```bibtex
@software{pereira2026darp,
  author    = {Pereira, Rodolfo},
  title     = {Sovereign Ops 2.0: Domain-Aware Reliability Protocol for Cross-Sector Operational Assurance},
  year      = {2026},
  version   = {2.1.4},
  doi       = {10.5281/zenodo.24364518},
  url       = {https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0},
  publisher = {Zenodo}
}
```

---

**ShockBridge Pulse Research Lab** · [shockbridgepulse.com](https://shockbridgepulse.com) · Apache 2.0
