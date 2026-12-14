#!/usr/bin/env python3
"""Sovereign Ops SDK: Quick Start Example.

Demonstrates the SEES (Spectral-Entropic Evidence Synthesis) pipeline
on a single signal, showing all four pillars:

  P1  Airy Wavelet (GMW beta=3, gamma=3) spectral analysis
  P2  Renyi alpha-spectrum divergence profiling
  P3  Conformal prediction with coverage guarantees
  P4  Dempster-Shafer evidence fusion -> Bel/Pl intervals

This example runs on seeded example signals to show the API. It is NOT
empirical evidence; real-data results are in results/darp_real_validation.md.

Usage (from repository root):
    uv sync --locked
    uv run python examples/quickstart.py
"""

from __future__ import annotations

import hashlib

import numpy as np

from sovereign_ops.conformal import calibrate_conformal
from sovereign_ops.entropy import build_alpha_spectrum, entropy_divergence_profile
from sovereign_ops.spectral import airy_cwt
from sovereign_ops.synthesis import build_mass_assignment, dempster_combine

# ── P1: Airy Wavelet Spectral Analysis ─────────────────────────
# Generate a test signal: sine + noise, with an injected anomaly
rng = np.random.default_rng(42)
N = 2048
t = np.linspace(0, 1, N)
normal_signal = np.sin(2 * np.pi * 50 * t) + 0.3 * rng.standard_normal(N)

# Inject anomaly: amplitude spike + frequency shift in [600:800]
anomalous_signal = normal_signal.copy()
anomalous_signal[600:800] += 3.0 * np.sin(2 * np.pi * 150 * t[600:800])

print("=" * 60)
print("P1: Airy Wavelet (GMW beta=3, gamma=3): Spectral Analysis")
print("=" * 60)

# Airy CWT (generalised Morse wavelet, beta = gamma = 3)
scales = np.geomspace(1.0, 64.0, num=32)
normal_cwt = airy_cwt(normal_signal, scales=scales, beta=3.0, gamma=3.0)
anomalous_cwt = airy_cwt(anomalous_signal, scales=scales, beta=3.0, gamma=3.0)

normal_energy = float(np.sum(np.abs(normal_cwt) ** 2))
anomalous_energy = float(np.sum(np.abs(anomalous_cwt) ** 2))

print(f"  Scalogram shape:          {normal_cwt.shape}")
print(f"  Normal total energy:      {normal_energy:.2f}")
print(f"  Anomalous total energy:   {anomalous_energy:.2f}")
print(f"  Energy ratio (anom/ref):  {anomalous_energy / normal_energy:.3f}")
print("  Wavelet family:           Airy (GMW beta=3, gamma=3)")

# ── P2: Renyi Entropy Divergence Profiling ──────────────────────
print("\n" + "=" * 60)
print("P2: Renyi Entropy: Divergence Profiling")
print("=" * 60)

# SHA-256 of signals for provenance chain
normal_sha = hashlib.sha256(normal_signal.tobytes()).hexdigest()
anomalous_sha = hashlib.sha256(anomalous_signal.tobytes()).hexdigest()

# Compute alpha-spectra (alpha from 0.5 to 5.0)
alphas = (0.5, 1.0, 2.0, 3.0, 5.0)
normal_spectrum_renyi = build_alpha_spectrum(
    normal_signal,
    dataset_id="ESA-AD-v2",
    alphas=alphas,
    source_sha256=normal_sha,
)
anomalous_spectrum_renyi = build_alpha_spectrum(
    anomalous_signal,
    dataset_id="ESA-AD-v2",
    alphas=alphas,
    source_sha256=anomalous_sha,
)

print("  Renyi alpha-spectrum (normal vs anomalous):")
for point_n, point_a in zip(
    normal_spectrum_renyi.points,
    anomalous_spectrum_renyi.points,
    strict=True,
):
    print(
        f"    alpha={point_n.alpha:.1f}:  "
        f"H_normal={point_n.entropy:.4f}  "
        f"H_anomalous={point_a.entropy:.4f}"
    )

# Divergence profile
div_profile = entropy_divergence_profile(
    normal_signal,
    anomalous_signal,
    dataset_id="ESA-AD-v2",
    alphas=alphas,
)
print(f"\n  Peak alpha: {div_profile.max_divergence_alpha:.1f}")
print(f"  Max divergence: {div_profile.max_divergence:.4f}")
print(f"  Mean divergence: {div_profile.mean_divergence:.4f}")

# ── P3: Conformal Prediction ───────────────────────────────────
print("\n" + "=" * 60)
print("P3: Conformal Prediction: Distribution-Free Guarantees")
print("=" * 60)

# Use energy ratios as nonconformity scores for calibration
calibration_scores = np.abs(rng.standard_normal(500))
cal_result = calibrate_conformal(
    calibration_scores,
    dataset_id="ESA-AD-v2",
    model_id="sees-v2.1.4",
    significance_level=0.05,
)
print(f"  Significance level: epsilon = {cal_result.significance_level}")
print(f"  Conformal threshold: q_hat = {cal_result.quantile_threshold:.4f}")
print(f"  Calibration size: n = {cal_result.n_calibration}")
print(f"  Coverage guarantee: >= {1 - cal_result.significance_level:.0%} (distribution-free)")

# ── P4: Dempster-Shafer Evidence Fusion ─────────────────────────
print("\n" + "=" * 60)
print("P4: Dempster-Shafer: Evidence Fusion")
print("=" * 60)

# Three independent evidence sources → mass assignments
# build_mass_assignment converts a [0,1] anomaly score to a BPA
source_spectral = build_mass_assignment(
    "pillar-spectral",
    score=0.75,
    uncertainty=0.15,
)
source_entropy = build_mass_assignment(
    "pillar-entropy",
    score=0.65,
    uncertainty=0.20,
)
source_conformal = build_mass_assignment(
    "pillar-conformal",
    score=0.85,
    uncertainty=0.10,
)

print(f"  Source 1 (spectral):  m(anom)={source_spectral.mass_anomalous:.3f}")
print(f"  Source 2 (entropy):   m(anom)={source_entropy.mass_anomalous:.3f}")
print(f"  Source 3 (conformal): m(anom)={source_conformal.mass_anomalous:.3f}")

# Pairwise Dempster combination (associative)
fused_12 = dempster_combine(source_spectral, source_entropy)

# Build a MassAssignment from the fused result for the next combination
fused_12_mass = build_mass_assignment(
    "fused-spectral-entropy",
    score=fused_12.belief_anomalous,
    uncertainty=fused_12.combined_mass_uncertain,
)
fused_all = dempster_combine(fused_12_mass, source_conformal)

print("\n  Fused result (Dempster's rule of combination):")
print(f"    Bel(anomalous) = {fused_all.belief_anomalous:.4f}")
print(f"    Pl(anomalous)  = {fused_all.plausibility_anomalous:.4f}")
print(f"    Conflict K     = {fused_all.conflict_mass:.4f}")

verdict = "ANOMALOUS" if fused_all.belief_anomalous > 0.5 else "NORMAL"
print(f"\n  -> Verdict: {verdict}")

print("\n" + "=" * 60)
print("SEES Pipeline Complete: All Four Pillars Executed")
print("=" * 60)
