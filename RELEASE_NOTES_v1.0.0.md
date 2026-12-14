> **Historical record, superseded.** The empirical results in these release notes are withdrawn, including every statement that they were computed on real data only; read [CORRECTIONS.md](CORRECTIONS.md) (14 December 2026).

## SOVEREIGN OPS 2.0: v1.0.0

**Domain-Aware Reliability Protocol (DARP)**: complete research framework for mission-critical telemetry analysis with cryptographic provenance.

### All 10 Gates Complete

| Gate | Name | Status |
|------|------|--------|
| G0 | Project Scaffolding | ✅ |
| G1 | Data Sovereignty & Provenance | ✅ |
| G2 | Domain Schemas & Quality Profiling | ✅ |
| G3 | Baseline Detectors & Abstention-Aware Evaluation | ✅ |
| G4 | DARP Pipeline Orchestrator & Decision Engine | ✅ |
| G5 | Confirmatory Statistics (Holm-Bonferroni, Cliff's δ, BCa, Kendall's W) | ✅ |
| G6 | Observability (structured logging, metrics, instrumentation) | ✅ |
| G7 | SEES: Spectral-Entropic Evidence Synthesis (Airy CWT, Rényi entropy, conformal, D-S fusion) | ✅ |
| G8 | ASRD: Adaptive Spectral Regime Detection (spectral tracking, CUSUM, PAM clustering) | ✅ |
| G9 | CDTV: Cross-Domain Transfer Validation (5-pillar structural transfer) | ✅ |

### Key Numbers

- **918 tests** across 38 modules: 100% passing
- **41 source modules**: 12,952 lines
- **99 frozen Pydantic contract types**: `extra="forbid"`, `frozen=True`
- **5-outcome Decision Envelope**: SUPPORTED_ALERT, INVESTIGATE, ABSTAIN, BLOCK, DEGRADED
- **SHA-256 provenance** from source bytes through every decision
- **mypy --strict** across entire codebase
- **CI pipeline**: ruff check, ruff format, mypy, pytest, smoke_http, check_secrets, pip-audit

### Novel Methodology

- **Airy Wavelets (GMW β=3, γ=3)**: optimal time-frequency resolution for CWT, replacing Haar/Morlet
- **SEES Framework**: 4-pillar evidence synthesis: spectral × entropy × conformal × Dempster-Shafer fusion
- **ASRD**: regime-conditioned anomaly scoring with adaptive spectral bandwidth
- **CDTV**: domain-agnostic transfer validation (structural isomorphism, pipeline fidelity, regime transfer, decision boundaries, provenance completeness)

### Domains Validated

- **ESA Anomaly Dataset v2** (DOI: 10.5281/zenodo.15237121): satellite telemetry
- **EDP SCADA v2** (DOI: 10.17632/zjxjnjp3xs.2): power grid monitoring

### Running the Empirical Demo

```bash
uv run --locked python scripts/run_empirical_demo.py
```

Generates synthetic telemetry and runs the full G5→G9 pipeline, producing 26 JSON evidence artefacts with SHA-256 provenance chains.

### License

Apache 2.0: ShockBridge Pulse Research Lab
