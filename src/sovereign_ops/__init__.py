"""ShockBridge Sovereign Ops — Domain-Aware Reliability Protocol (DARP) SDK.

A Python SDK for cross-domain anomaly detection with mathematical
reliability guarantees.  Implements the SEES (Spectral-Entropic
Evidence Synthesis) pipeline — a four-pillar methodology combining
Airy wavelets, Rényi entropy profiling, conformal prediction, and
Dempster-Shafer evidence fusion.

Quick start
-----------
>>> import numpy as np
>>> from sovereign_ops import SEES, SEESConfig
>>>
>>> signal = np.random.randn(2048)
>>> reference = np.random.randn(2048)
>>>
>>> sees = SEES(config=SEESConfig())
>>> report = sees.analyse(signal, reference)
>>> print(report.verdict)         # 'normal' | 'anomalous' | 'uncertain'
>>> print(report.belief_anomaly)  # Dempster-Shafer belief in [0, 1]

Modules
-------
spectral
    Airy Wavelet (GMW β=3, γ=3) continuous wavelet transform and
    Haar wavelet packet transform for spectral analysis.
entropy
    Rényi α-spectrum divergence profiling for distributional
    characterisation.
conformal
    Distribution-free conformal prediction with finite-sample
    coverage guarantees.
synthesis
    Dempster-Shafer evidence fusion and full SEES orchestration.
pipeline
    Single-domain DARP pipeline with cryptographic provenance.
transfer_validation
    Cross-Domain Transfer Validation (CDTV) framework.
asrd_pipeline
    Adaptive Spectral Regime Detection with CUSUM tracking.

License: Apache-2.0
Copyright 2024-2026 Rodolfo Pereira / ShockBridge Pulse
"""

from __future__ import annotations

__version__ = "2.1.0"

# ── Public API surface ────────────────────────────────────────────
# Lazy imports to keep `import sovereign_ops` fast.  Users who only
# need a submodule (e.g. `from sovereign_ops.spectral import ...`)
# pay zero import cost for the rest.


def __getattr__(name: str) -> object:  # noqa: C901
    """Lazy-load top-level public symbols on first access."""
    # -- SEES pipeline (the main entry point) --
    if name == "SEES":
        from sovereign_ops.synthesis import sees_synthesise

        return sees_synthesise
    if name == "SEESConfig":
        from sovereign_ops.g7_contracts import AiryWaveletConfig

        return AiryWaveletConfig
    if name == "SEESReport":
        from sovereign_ops.g7_contracts import SEESReport

        return SEESReport

    # -- Pipeline --
    if name == "run_pipeline":
        from sovereign_ops.pipeline import run_pipeline

        return run_pipeline
    if name == "PipelineResult":
        from sovereign_ops.pipeline import PipelineResult

        return PipelineResult

    # -- Spectral (Airy + Haar) --
    if name == "airy_cwt":
        from sovereign_ops.spectral import airy_cwt

        return airy_cwt
    if name == "haar_wpt":
        from sovereign_ops.spectral import haar_wavelet_packet_decompose

        return haar_wavelet_packet_decompose

    # -- Entropy --
    if name == "renyi_spectrum":
        from sovereign_ops.entropy import build_alpha_spectrum

        return build_alpha_spectrum
    if name == "renyi_divergence":
        from sovereign_ops.entropy import entropy_divergence_profile

        return entropy_divergence_profile

    # -- Conformal --
    if name == "conformal_threshold":
        from sovereign_ops.conformal import calibrate_conformal

        return calibrate_conformal

    # -- Evidence fusion --
    if name == "dempster_combine":
        from sovereign_ops.synthesis import dempster_combine

        return dempster_combine

    # -- Transfer validation --
    if name == "run_cdtv_pipeline":
        from sovereign_ops.transfer_validation import run_cdtv_pipeline

        return run_cdtv_pipeline
    if name == "CDTVConfig":
        from sovereign_ops.g9_contracts import CDTVConfig

        return CDTVConfig

    # -- Contracts --
    if name == "DatasetId":
        from sovereign_ops.contracts import DatasetId

        return DatasetId

    raise AttributeError(f"module 'sovereign_ops' has no attribute {name!r}")


__all__ = [
    # Main entry points
    "SEES",
    "SEESConfig",
    "SEESReport",
    # Pipeline
    "run_pipeline",
    "PipelineResult",
    # Spectral
    "airy_cwt",
    "haar_wpt",
    # Entropy
    "renyi_spectrum",
    "renyi_divergence",
    # Conformal
    "conformal_threshold",
    # Evidence fusion
    "dempster_combine",
    # Transfer validation
    "run_cdtv_pipeline",
    "CDTVConfig",
    # Types
    "DatasetId",
    # Metadata
    "__version__",
]
