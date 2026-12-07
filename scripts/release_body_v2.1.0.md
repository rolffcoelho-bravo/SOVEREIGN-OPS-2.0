## SOVEREIGN-OPS 2.0 — Release v2.1.0

**Domain-Aware Reliability Protocol (DARP)** — a novel reliability framework for cross-domain operational assurance that unifies spectral analysis, information-theoretic evidence synthesis, and conformal inference under a rigorous 10-gate development framework.

### Core Methodology

| Component | Description |
|-----------|-------------|
| **DARP** | 10-gate gated development protocol (G0–G9) enforcing reproducibility at every stage |
| **SEES** | Spectral-Entropic Evidence Synthesis — fuses Airy wavelet analysis, Rényi entropy, conformal prediction and Dempster-Shafer theory |
| **ASRD** | Adaptive Spectral Regime Detection — temporal tracking with CUSUM and PAM clustering |
| **CDTV** | Cross-Domain Transfer Validation — 5-pillar statistical framework for generalisability |
| **SACP** | Sector-Adaptive Calibration Protocol — heteroskedasticity-aware regime partitioning with Hill estimator tail correction |
| **DASN** | Domain-Adaptive Spectral Normalisation — normalises conformal thresholds across heterogeneous domains |

### Airy Wavelet Analysis (GMW β=3, γ=3)

Jensen-Shannon Divergence superiority over Haar baseline:

| Sector | Airy JSD | Haar JSD | Ratio |
|--------|----------|----------|-------|
| FRED-MARKET-v1 | 0.073 | 0.029 | **2.54×** |
| ESA-AD-v2 | 0.349 | 0.193 | **1.81×** |
| EDP-SCADA-v2 | 0.330 | 0.187 | **1.76×** |
| CICIDS-2017 | 0.153 | 0.132 | **1.16×** |

### Operational Sectors

- **Aerospace** — ESA-AD-v2 (satellite telemetry reliability monitoring)
- **Energy** — EDP-SCADA-v2 (SCADA infrastructure monitoring)
- **Financial** — FRED-MARKET-v1 (macroeconomic regime detection)
- **Defense/Cybersecurity** — CICIDS-2017 (network intrusion detection)

### Quality Assurance

- **965 tests** passing across all gates (G0–G9)
- **99 frozen Pydantic contracts** — `extra="forbid"`, `frozen=True`
- **mypy --strict** — full static type checking, zero errors
- Full CI pipeline: ruff check → ruff format → mypy → pytest → smoke HTTP → secrets scan → pip-audit
- **Post-SACP conformal coverage:** ESA 0.964 · FRED 0.959 · EDP 0.957 · CICIDS 0.952 (all ≥ 0.950 target)
- **CDTV transfer:** 6/6 pairwise comparisons TRANSFER_VALIDATED (max Δ_rel = 0.008, tolerance 0.15)

### Technical Stack

Python 3.12+ · NumPy · SciPy · Pandas · Scikit-learn · PyWavelets · Matplotlib · FastAPI · Pydantic · pytest

### Installation

```bash
git clone https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0.git
cd SOVEREIGN-OPS-2.0
uv sync --locked
uv run --locked pytest   # 965 tests
```

### Documentation

- 📊 [Research Dashboard](https://rolffcoelho-bravo.github.io/SOVEREIGN-OPS-2.0/dashboard.html)
- 📄 Scientific paper included in `paper/` directory

---

*Rodolfo Pereira — ShockBridge Pulse Research Lab · [shockbridgepulse.com](https://shockbridgepulse.com) · Apache 2.0*
