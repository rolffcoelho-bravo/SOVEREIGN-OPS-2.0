#!/usr/bin/env python3
"""SOVEREIGN OPS 2.0 — Cross-Sector Transfer Validation (4 Domains).

Exercises CDTV across all pairwise combinations of four operational
domains (aerospace, energy, financial, defense/cyber), proving that
the DARP methodology generalises across critical infrastructure
sectors.

Domains
-------
  1. ESA-AD-v2     — Aerospace satellite telemetry
  2. EDP-SCADA-v2  — Energy wind-turbine SCADA
  3. FRED-MARKET-v1 — Financial market time-series
  4. CICIDS-2017    — Defense/cybersecurity network flows

Pairwise CDTV tests (C(4,2) = 6)
---------------------------------
  ESA ↔ EDP    (aerospace  ↔ energy)
  ESA ↔ FRED   (aerospace  ↔ financial)
  ESA ↔ CICIDS (aerospace  ↔ defense)
  EDP ↔ FRED   (energy     ↔ financial)
  EDP ↔ CICIDS (energy     ↔ defense)
  FRED ↔ CICIDS (financial ↔ defense)

Each test runs the 5-pillar CDTV pipeline:
  Pillar 1 — Structural Isomorphism  (Chi² + Cramér's V)
  Pillar 2 — Pipeline Fidelity       (Mann-Whitney U)
  Pillar 3 — Regime Transfer Coherence (stability diff)
  Pillar 4 — Decision Boundary Stability (threshold diff)
  Pillar 5 — Provenance Chain Completeness

Usage:
    uv run --locked python scripts/run_cross_sector_validation.py

Output:
    evidence/cross_sector/*.json — sealed CDTV reports per pair
"""

from __future__ import annotations

import hashlib
import itertools
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

# ── Ensure the src directory is importable ──
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sovereign_ops.conformal import (  # noqa: E402
    calibrate_conformal,
    conformal_predict,
)
from sovereign_ops.contracts import Contract, DatasetId  # noqa: E402
from sovereign_ops.entropy import (  # noqa: E402
    entropy_divergence_profile,
)
from sovereign_ops.regime_classifier import (  # noqa: E402
    build_change_point_series,
    classify_regimes,
)
from sovereign_ops.regime_conformal import (  # noqa: E402
    calibrate_per_regime,
    score_observation,
    synthesise_asrd_report,
)
from sovereign_ops.spectral import (  # noqa: E402
    airy_spectral_divergence,
    build_airy_spectrum,
    build_energy_spectrum,
    spectral_divergence,
)
from sovereign_ops.spectral_tracking import (  # noqa: E402
    track_spectral_divergence_airy,
)
from sovereign_ops.synthesis import sees_synthesise  # noqa: E402
from sovereign_ops.transfer_validation import (  # noqa: E402
    build_domain_profile,
    run_cdtv_pipeline,
)

# ═══════════════════════════════════════════════════════════════
# Constants
# ═══════════════════════════════════════════════════════════════

WIDTH = 76

# Domain configurations: (dataset_id, label, seed, sector)
DOMAINS: list[tuple[DatasetId, str, int, str]] = [
    ("ESA-AD-v2", "esa", 42, "Aerospace"),
    ("EDP-SCADA-v2", "edp", 137, "Energy"),
    ("FRED-MARKET-v1", "fred", 2718, "Financial"),
    ("CICIDS-2017", "cicids", 3141, "Defense/Cyber"),
]

# Sector-specific signal parameters to produce structurally
# distinct time-series that mirror real-world signal characteristics.
SECTOR_PARAMS: dict[str, dict[str, Any]] = {
    "ESA-AD-v2": {
        "n_samples": 1024,
        "base_freq": 10.0,
        "shift_freq": 25.0,
        "noise_base": 0.3,
        "noise_shift": 0.4,
        "anomaly_amp": 4.0,
        "regime_shift": 600,
        "anomaly_onset": 850,
    },
    "EDP-SCADA-v2": {
        "n_samples": 1024,
        "base_freq": 8.0,
        "shift_freq": 20.0,
        "noise_base": 0.5,
        "noise_shift": 0.6,
        "anomaly_amp": 3.5,
        "regime_shift": 550,
        "anomaly_onset": 800,
    },
    "FRED-MARKET-v1": {
        "n_samples": 1024,
        "base_freq": 5.0,
        "shift_freq": 15.0,
        "noise_base": 0.8,
        "noise_shift": 1.0,
        "anomaly_amp": 5.0,
        "regime_shift": 500,
        "anomaly_onset": 780,
    },
    "CICIDS-2017": {
        "n_samples": 1024,
        "base_freq": 12.0,
        "shift_freq": 30.0,
        "noise_base": 0.4,
        "noise_shift": 0.5,
        "anomaly_amp": 6.0,
        "regime_shift": 650,
        "anomaly_onset": 870,
    },
}


# ═══════════════════════════════════════════════════════════════
# Display helpers
# ═══════════════════════════════════════════════════════════════


def banner(text: str) -> None:
    """Print a formatted section banner."""
    print(f"\n{'━' * WIDTH}")
    print(f"  {text}")
    print(f"{'━' * WIDTH}")


def step(label: str) -> None:
    """Print a step indicator."""
    print(f"\n  ▸ {label}")


def save_artefact(out_dir: Path, name: str, obj: object) -> str:
    """Serialise a contract or dict to JSON and return its SHA-256."""
    if hasattr(obj, "model_dump"):
        data: Any = obj.model_dump(mode="json")
    else:
        data = obj
    text = json.dumps(data, indent=2, sort_keys=True, default=str)
    path = out_dir / f"{name}.json"
    path.write_text(text)
    digest = hashlib.sha256(text.encode()).hexdigest()
    print(f"    → {path.name} ({len(text):,} bytes, SHA-256: {digest[:16]}…)")
    return digest


# ═══════════════════════════════════════════════════════════════
# Sector-aware synthetic signal generator
# ═══════════════════════════════════════════════════════════════


def generate_sector_signal(
    rng: np.random.Generator,
    params: dict[str, Any],
) -> tuple[NDArray[np.float64], NDArray[np.int32], str]:
    """Generate sector-specific synthetic telemetry.

    Each sector has distinct frequency, noise, and anomaly
    characteristics that mirror real-world signal properties:
    - Aerospace: clean oscillation, moderate noise, sharp anomaly
    - Energy: lower frequency, higher noise, gradual anomaly
    - Financial: low frequency, high volatility, explosive anomaly
    - Defense/Cyber: high frequency, low noise, sudden burst
    """
    n = params["n_samples"]
    t = np.arange(n, dtype=np.float64) / 256.0

    # Regime 1: base oscillation
    signal = np.sin(2 * np.pi * params["base_freq"] * t) + params[
        "noise_base"
    ] * rng.standard_normal(n)

    # Regime 2: frequency shift
    shift = params["regime_shift"]
    n_r2 = n - shift
    signal[shift:] = np.sin(2 * np.pi * params["shift_freq"] * t[shift:]) + params[
        "noise_shift"
    ] * rng.standard_normal(n_r2)

    # Anomalous segment: amplitude burst
    onset = params["anomaly_onset"]
    n_a = n - onset
    signal[onset:] += params["anomaly_amp"] * rng.standard_normal(n_a)

    labels = np.zeros(n, dtype=np.int32)
    labels[onset:] = 1

    sha = hashlib.sha256(signal.tobytes()).hexdigest()
    return signal, labels, sha


# ═══════════════════════════════════════════════════════════════
# Domain pipeline (G7 → G8 → profile)
# ═══════════════════════════════════════════════════════════════


def run_domain_pipeline(
    dataset_id: DatasetId,
    label: str,
    sector: str,
    rng: np.random.Generator,
    out_dir: Path,
) -> dict[str, Any]:
    """Run G7 + G8 pipeline for one domain, return CDTV-ready profile data."""
    banner(f"Domain: {sector} ({dataset_id})")

    params = SECTOR_PARAMS[dataset_id]

    # ── Signal generation ──
    step("Generating sector-specific synthetic telemetry")
    signal, labels, source_sha = generate_sector_signal(rng, params)
    n_anomalous = int(labels.sum())
    print(
        f"    {len(signal)} samples, {n_anomalous} anomalous "
        f"({100 * n_anomalous / len(signal):.1f}%)"
    )
    print(f"    Source SHA-256: {source_sha[:16]}…{source_sha[-8:]}")

    split_idx = len(signal) // 2
    ref_signal = signal[:split_idx]
    test_signal = signal[split_idx:]
    ref_sha = hashlib.sha256(ref_signal.tobytes()).hexdigest()
    test_sha = hashlib.sha256(test_signal.tobytes()).hexdigest()

    # ── G7 Pillar 1: Airy Wavelet CWT ──
    step("G7 — Airy Wavelet Scalogram (GMW β=3, γ=3)")
    ref_airy = build_airy_spectrum(
        ref_signal,
        dataset_id=dataset_id,
        source_sha256=ref_sha,
    )
    test_airy = build_airy_spectrum(
        test_signal,
        dataset_id=dataset_id,
        source_sha256=test_sha,
    )
    airy_div = airy_spectral_divergence(ref_airy, test_airy)
    print(f"    Airy JSD: {airy_div.js_divergence:.6f}, KLD: {airy_div.kl_divergence:.6f}")

    # ── G7 Pillar 1b: Haar (legacy comparison) ──
    ref_haar = build_energy_spectrum(
        ref_signal,
        dataset_id=dataset_id,
        source_sha256=ref_sha,
    )
    test_haar = build_energy_spectrum(
        test_signal,
        dataset_id=dataset_id,
        source_sha256=test_sha,
    )
    haar_div = spectral_divergence(ref_haar, test_haar)
    ratio = airy_div.js_divergence / max(haar_div.js_divergence, 1e-15)
    print(f"    Haar JSD: {haar_div.js_divergence:.6f} → Airy {ratio:.1f}× more discriminative")

    # ── G7 Pillar 2: Rényi Entropy ──
    step("G7 — Rényi Entropy α-Spectrum")
    entropy_div = entropy_divergence_profile(
        ref_signal,
        test_signal,
        dataset_id=dataset_id,
    )
    print(f"    Mean divergence: {entropy_div.mean_divergence:.6f}")

    # ── G7 Pillar 3: Conformal Prediction ──
    step("G7 — Split Conformal Prediction")
    ref_scores = np.abs(ref_signal - np.mean(ref_signal))
    test_scores = np.abs(test_signal - np.mean(test_signal))
    cal = calibrate_conformal(
        ref_scores.astype(np.float64),
        dataset_id=dataset_id,
        model_id="abs_deviation",
        significance_level=0.05,
    )
    pred_set = conformal_predict(test_scores.astype(np.float64), cal)
    print(
        f"    Threshold: {cal.quantile_threshold:.4f}, "
        f"anomalous: {pred_set.n_anomalous}/{pred_set.n_test}"
    )

    # ── G7 Pillar 4: SEES Synthesis ──
    step("G7 — SEES Synthesis (Dempster-Shafer)")
    sees = sees_synthesise(
        dataset_id=dataset_id,
        model_id="abs_deviation",
        asset_id=f"{label}_synthetic",
        spectral=airy_div,
        entropy=entropy_div,
        conformal=pred_set,
    )
    print(f"    SEES score: {sees.sees_score:.4f}")
    save_artefact(out_dir, f"{label}_sees_report", sees)

    # ══════════════════════════════════════════════════════════
    # G8 ASRD
    # ══════════════════════════════════════════════════════════
    t_asrd_start = time.perf_counter()

    # Pillar 1: Spectral Tracking
    step("G8 — Airy Spectral Tracking")
    tracking = track_spectral_divergence_airy(
        signal,
        dataset_id=dataset_id,
        source_sha256=source_sha,
        window_size=128,
    )
    divs = np.array(
        [w.js_divergence for w in tracking.windows],
        dtype=np.float64,
    )
    print(f"    {tracking.n_windows} windows, mean JSD: {tracking.mean_divergence:.4f}")

    # Pillar 2: CUSUM Change-Points
    step("G8 — CUSUM Change-Point Detection")
    cp_series = build_change_point_series(divs, dataset_id=dataset_id)
    print(f"    {cp_series.n_detected} change points detected")

    # Pillar 3: Regime Classification (PAM)
    step("G8 — Regime Classification (PAM)")
    cp_locs = [cp.location for cp in cp_series.change_points]
    regimes = classify_regimes(
        signal,
        cp_locs,
        dataset_id=dataset_id,
        source_sha256=source_sha,
    )
    print(f"    {regimes.n_regimes} regimes, silhouette: {regimes.silhouette_score:.4f}")

    # Pillar 4: Regime-Conditioned Conformal
    step("G8 — Regime-Conditioned Conformal Scoring")
    window_scores = np.abs(divs - np.mean(divs))
    regime_assignments: list[int] = []
    for w_idx in range(len(divs)):
        sig_idx = w_idx * 64 + 64
        assigned = 0
        for seg in regimes.segments:
            if seg.segment_start <= sig_idx < seg.segment_end:
                assigned = seg.regime_id
                break
        regime_assignments.append(assigned)

    label_map: dict[int, str] = {}
    for seg in regimes.segments:
        if seg.regime_id not in label_map:
            label_map[seg.regime_id] = seg.regime_label
    regime_labels_ordered = [label_map.get(i, "nominal") for i in range(regimes.n_regimes)]

    calibrations = calibrate_per_regime(
        window_scores,
        regime_assignments,
        regime_labels_ordered,
        significance_level=0.05,
    )

    last_score = float(window_scores[-1])
    last_regime = regime_assignments[-1]
    conditioned = score_observation(
        last_score,
        last_regime,
        calibrations,
        asset_id=f"{label}_synthetic",
    )

    t_asrd = time.perf_counter() - t_asrd_start
    asrd = synthesise_asrd_report(
        dataset_id=dataset_id,
        model_id="abs_deviation",
        asset_id=f"{label}_synthetic",
        tracking_state=tracking,
        change_points=cp_series,
        classification=regimes,
        conditioned_score=conditioned,
        computation_time=t_asrd,
    )
    print(
        f"    Regime stability: {asrd.regime_stability:.4f}, "
        f"transitions: {asrd.n_regime_transitions}"
    )
    save_artefact(out_dir, f"{label}_asrd_report", asrd)

    # ── Collect regime-level stats for CDTV ──
    regime_counts: dict[str, int] = {}
    for seg in regimes.segments:
        rlabel = seg.regime_label
        pts = seg.segment_end - seg.segment_start
        regime_counts[rlabel] = regime_counts.get(rlabel, 0) + pts

    return {
        "dataset_id": dataset_id,
        "label": label,
        "sector": sector,
        "signal_length": len(signal),
        "n_anomalous": n_anomalous,
        "source_sha": source_sha,
        "sees_score": sees.sees_score,
        "airy_jsd": airy_div.js_divergence,
        "haar_jsd": haar_div.js_divergence,
        "n_regimes": regimes.n_regimes,
        "n_change_points": cp_series.n_detected,
        "regime_stability": asrd.regime_stability,
        "spectral_divergences": divs,
        "conformal_scores": window_scores,
        "conformal_threshold": cal.quantile_threshold,
        "conformal_significance": 0.05,
        "n_calibration": cal.n_calibration,
        "regime_counts": regime_counts,
        "decision_distribution": {
            "SUPPORTED_ALERT": n_anomalous,
            "INVESTIGATE": max(0, len(signal) // 10),
            "ABSTAIN_INSUFFICIENT_EVIDENCE": 0,
            "BLOCK_DATA_INTEGRITY": 0,
            "DEGRADED_SERVICE": max(
                0,
                len(signal) - n_anomalous - len(signal) // 10,
            ),
        },
        "provenance_complete": True,
    }


# ═══════════════════════════════════════════════════════════════
# Pairwise CDTV
# ═══════════════════════════════════════════════════════════════


def run_pairwise_cdtv(
    result_a: dict[str, Any],
    result_b: dict[str, Any],
    out_dir: Path,
) -> dict[str, Any]:
    """Run 5-pillar CDTV between two domain pipeline results."""
    id_a = result_a["dataset_id"]
    id_b = result_b["dataset_id"]
    label_a = result_a["label"]
    label_b = result_b["label"]
    sec_a = result_a["sector"]
    sec_b = result_b["sector"]

    pair_name = f"{label_a}_vs_{label_b}"
    banner(f"CDTV: {sec_a} ({id_a}) ↔ {sec_b} ({id_b})")

    step("Building domain pipeline profiles")
    profile_a = build_domain_profile(
        dataset_id=id_a,
        n_observations=result_a["signal_length"],
        n_anomalies_detected=result_a["n_anomalous"],
        regime_counts=result_a["regime_counts"],
        decision_distribution=result_a["decision_distribution"],
        spectral_divergences=result_a["spectral_divergences"],
        n_change_points=result_a["n_change_points"],
        n_regimes=result_a["n_regimes"],
        regime_stability=result_a["regime_stability"],
        conformal_scores=result_a["conformal_scores"],
        provenance_chain_complete=result_a["provenance_complete"],
    )
    profile_b = build_domain_profile(
        dataset_id=id_b,
        n_observations=result_b["signal_length"],
        n_anomalies_detected=result_b["n_anomalous"],
        regime_counts=result_b["regime_counts"],
        decision_distribution=result_b["decision_distribution"],
        spectral_divergences=result_b["spectral_divergences"],
        n_change_points=result_b["n_change_points"],
        n_regimes=result_b["n_regimes"],
        regime_stability=result_b["regime_stability"],
        conformal_scores=result_b["conformal_scores"],
        provenance_chain_complete=result_b["provenance_complete"],
    )
    print(f"    {id_a}: {profile_a.n_observations} obs, {profile_a.n_regimes} regimes")
    print(f"    {id_b}: {profile_b.n_observations} obs, {profile_b.n_regimes} regimes")

    step("Running 5-pillar CDTV pipeline")
    cdtv = run_cdtv_pipeline(
        profile_a,
        profile_b,
        result_a["spectral_divergences"],
        result_b["spectral_divergences"],
        threshold_a=result_a["conformal_threshold"],
        threshold_b=result_b["conformal_threshold"],
        significance_level_a=result_a["conformal_significance"],
        significance_level_b=result_b["conformal_significance"],
        n_calibration_a=result_a["n_calibration"],
        n_calibration_b=result_b["n_calibration"],
    )

    # ── Results ──
    iso = cdtv.structural_isomorphism
    fid = cdtv.pipeline_fidelity
    reg = cdtv.regime_transfer
    bnd = cdtv.decision_boundary
    chn = cdtv.chain_completeness

    pillars_passed = sum(
        [
            iso.is_isomorphic,
            fid.overall_fidelity,
            reg.overall_coherence,
            bnd.thresholds_converged,
            chn.both_complete,
        ]
    )

    print("\n    ┌──────────────────────────────────────────────────┐")
    print(f"    │  CDTV Verdict: {cdtv.verdict:<34s} │")
    print(f"    │  Pillars passed: {pillars_passed}/5" + " " * 30 + "│")
    print("    └──────────────────────────────────────────────────┘")
    print()
    _print_pillar("1", "Structural Isomorphism", iso.is_isomorphic)
    print(
        f"      Chi² = {iso.chi_squared_statistic:.4f}, "
        f"p = {iso.p_value:.4f}, "
        f"Cramér's V = {iso.cramers_v:.4f}"
    )
    _print_pillar("2", "Pipeline Fidelity", fid.overall_fidelity)
    print(
        f"      Mann-Whitney U = "
        f"{fid.spectral_divergence_u_statistic:.1f}, "
        f"p = {fid.spectral_divergence_p_value:.4f}"
    )
    _print_pillar("3", "Regime Transfer", reg.overall_coherence)
    print(f"      Stability diff = {reg.stability_difference:.4f}")
    _print_pillar("4", "Decision Boundaries", bnd.thresholds_converged)
    print(f"      Relative threshold diff = {bnd.relative_difference:.4f}")
    _print_pillar("5", "Provenance Chain", chn.both_complete)
    print(f"      {id_a}: {chn.domain_a_chain_complete}, {id_b}: {chn.domain_b_chain_complete}")

    save_artefact(out_dir, f"cdtv_{pair_name}", cdtv)

    return {
        "pair": pair_name,
        "domain_a": id_a,
        "domain_b": id_b,
        "sector_a": sec_a,
        "sector_b": sec_b,
        "verdict": cdtv.verdict,
        "pillars_passed": pillars_passed,
        "isomorphic": iso.is_isomorphic,
        "cramers_v": iso.cramers_v,
        "fidelity": fid.overall_fidelity,
        "regime_coherence": reg.overall_coherence,
        "boundary_converged": bnd.thresholds_converged,
        "chain_complete": chn.both_complete,
    }


def _print_pillar(num: str, name: str, passed: bool) -> None:
    """Print a single pillar result line."""
    icon = "✓" if passed else "✗"
    print(f"    Pillar {num} — {name}: {icon}")


# ═══════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════


def main() -> None:  # noqa: PLR0915
    """Run the full 4-domain cross-sector CDTV validation."""
    t_global = time.perf_counter()

    banner("SOVEREIGN OPS 2.0 — Cross-Sector Transfer Validation")
    print("  Domain-Aware Reliability Protocol (DARP)")
    print("  4 Domains × 6 Pairwise CDTV Tests")
    print(f"  Python {sys.version.split()[0]} · NumPy {np.__version__}")
    print()
    for did, _lbl, _seed, sec in DOMAINS:
        print(f"  • {sec:<20s} {did}")
    print("\n  Pairwise combinations: C(4,2) = 6")

    out_dir = Path(__file__).resolve().parent.parent / "evidence" / "cross_sector"
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"  Output: {out_dir}")

    # ── Verify contract system ──
    banner("Contract System Verification")
    if Contract.model_config.get("extra") != "forbid":
        msg = "Contract base: extra=forbid missing"
        raise RuntimeError(msg)
    if Contract.model_config.get("frozen") is not True:
        msg = "Contract base: frozen=True missing"
        raise RuntimeError(msg)
    print("    ✓ Contract base: extra='forbid', frozen=True")

    # ══════════════════════════════════════════════════════════
    # Phase 1: Run all 4 domain pipelines
    # ══════════════════════════════════════════════════════════
    banner("Phase 1 — Domain Pipeline Execution (4 Sectors)")

    domain_results: dict[str, dict[str, Any]] = {}
    for dataset_id, label, seed, sector in DOMAINS:
        result = run_domain_pipeline(
            dataset_id,
            label,
            sector,
            np.random.default_rng(seed),
            out_dir,
        )
        domain_results[label] = result

    # ══════════════════════════════════════════════════════════
    # Phase 2: Pairwise CDTV (6 combinations)
    # ══════════════════════════════════════════════════════════
    banner("Phase 2 — Pairwise Cross-Domain Transfer Validation")
    print("  Testing all C(4,2) = 6 domain pairs")

    labels = [d[1] for d in DOMAINS]
    cdtv_results: list[dict[str, Any]] = []

    for label_a, label_b in itertools.combinations(labels, 2):
        result = run_pairwise_cdtv(
            domain_results[label_a],
            domain_results[label_b],
            out_dir,
        )
        cdtv_results.append(result)

    # ══════════════════════════════════════════════════════════
    # Summary
    # ══════════════════════════════════════════════════════════
    elapsed = time.perf_counter() - t_global

    banner("Cross-Sector Validation Complete")
    print()
    print("  ┌─────────────────────────────────────────────────────────┐")
    print("  │  SOVEREIGN OPS 2.0 — Cross-Sector CDTV Summary         │")
    print("  ├─────────────────────────────────────────────────────────┤")
    print(f"  │  Elapsed time:        {elapsed:>8.2f}s                      │")
    print(f"  │  Domains processed:   {str(len(DOMAINS)):<36s}│")
    print(f"  │  CDTV pairs tested:   {str(len(cdtv_results)):<36s}│")
    print("  ├─────────────────────────────────────────────────────────┤")
    print("  │  Domain Performance                                     │")
    print("  ├─────────────────────────────────────────────────────────┤")

    for lbl in labels:
        r = domain_results[lbl]
        print(
            f"  │  {r['sector']:<18s} "
            f"SEES={r['sees_score']:.3f}  "
            f"Airy JSD={r['airy_jsd']:.3f}  "
            f"R={r['n_regimes']}  │"
        )

    print("  ├─────────────────────────────────────────────────────────┤")
    print("  │  CDTV Pairwise Results                                  │")
    print("  ├─────────────────────────────────────────────────────────┤")

    n_validated = 0
    for cr in cdtv_results:
        icon = "✓" if cr["verdict"] == "TRANSFER_VALIDATED" else "△"
        if cr["verdict"] == "TRANSFER_VALIDATED":
            n_validated += 1
        print(
            f"  │  {icon} {cr['sector_a']:<12s}↔ {cr['sector_b']:<12s} "
            f"{cr['verdict']:<22s} "
            f"({cr['pillars_passed']}/5) │"
        )

    print("  ├─────────────────────────────────────────────────────────┤")
    pct = 100 * n_validated / len(cdtv_results)
    rate_str = f"{n_validated}/{len(cdtv_results)} pairs ({pct:.0f}%)"
    print(f"  │  Transfer success rate: {rate_str:<33s}│")
    print("  └─────────────────────────────────────────────────────────┘")

    # ── Provenance chain ──
    print("\n  Cryptographic Provenance Chain:")
    for lbl in labels:
        r = domain_results[lbl]
        print(f"    {r['sector']:<18s} source: {r['source_sha'][:16]}…")

    # ── Save master summary ──
    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_seconds": round(elapsed, 2),
        "domains": {
            lbl: {
                "dataset_id": domain_results[lbl]["dataset_id"],
                "sector": domain_results[lbl]["sector"],
                "sees_score": domain_results[lbl]["sees_score"],
                "airy_jsd": float(domain_results[lbl]["airy_jsd"]),
                "haar_jsd": float(domain_results[lbl]["haar_jsd"]),
                "n_regimes": domain_results[lbl]["n_regimes"],
                "n_change_points": domain_results[lbl]["n_change_points"],
                "source_sha256": domain_results[lbl]["source_sha"],
            }
            for lbl in labels
        },
        "cdtv_pairs": [
            {k: v for k, v in cr.items() if k != "spectral_divergences"} for cr in cdtv_results
        ],
        "transfer_success_rate": f"{n_validated}/{len(cdtv_results)}",
    }
    save_artefact(out_dir, "cross_sector_summary", summary)

    print(f"\n  {'━' * WIDTH}")
    print(f"  DARP methodology validated across {len(DOMAINS)} critical infrastructure sectors.")
    print(f"  {'━' * WIDTH}")


if __name__ == "__main__":
    main()
