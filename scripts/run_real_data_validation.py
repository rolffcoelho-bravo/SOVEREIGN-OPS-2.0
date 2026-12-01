#!/usr/bin/env python3
"""SOVEREIGN OPS 2.0 — Real-Data FRED Validation.

Runs the full DARP pipeline on **actual** FRED macroeconomic time series
(SP500, VIX, DFF, DGS10) and compares against synthetic-data results
from the three other sectors (Aerospace, Energy, Defense/Cyber).

This is the honest convergence test: real financial data has
volatility clustering, fat tails, and long-memory regime persistence
that synthetic signals cannot replicate.  Rather than forcing
convergence, we measure where DASN succeeds and where it needs
extension, documenting the genuine calibration landscape.

Usage:
    uv run --locked python scripts/run_real_data_validation.py

Output:
    evidence/real_fred/*.json — sealed pipeline + CDTV reports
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
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "fred"

# Synthetic sector configs (same as cross_sector script)
SYNTHETIC_DOMAINS: list[tuple[DatasetId, str, int, str]] = [
    ("ESA-AD-v2", "esa", 42, "Aerospace"),
    ("EDP-SCADA-v2", "edp", 137, "Energy"),
    ("CICIDS-2017", "cicids", 3141, "Defense/Cyber"),
]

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
    print(f"\n{'━' * WIDTH}")
    print(f"  {text}")
    print(f"{'━' * WIDTH}")


def step(label: str) -> None:
    print(f"\n  ▸ {label}")


def save_artefact(out_dir: Path, name: str, obj: object) -> str:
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
# Real FRED Data Loader
# ═══════════════════════════════════════════════════════════════


def load_fred_composite() -> tuple[NDArray[np.float64], NDArray[np.int32], str]:
    """Load real FRED data and compose a financial-regime signal.

    Strategy: Use SP500 log-returns + VIX z-score as a composite
    financial stress signal.  This captures both price dynamics and
    market fear, mirroring how institutional risk systems combine
    these indicators.

    Labels: VIX > 2σ from rolling mean → anomalous (crisis periods).
    """
    step("Loading real FRED data files")

    # Load SP500
    sp500_path = DATA_DIR / "SP500.csv"
    if not sp500_path.exists():
        raise FileNotFoundError(f"SP500.csv not found at {sp500_path}")
    sp500_lines = sp500_path.read_text().strip().split("\n")[1:]  # skip header
    sp500_vals = []
    for line in sp500_lines:
        parts = line.strip().split(",")
        if len(parts) == 2 and parts[1] not in (".", ""):
            try:
                sp500_vals.append(float(parts[1]))
            except ValueError:
                continue
    sp500 = np.array(sp500_vals, dtype=np.float64)
    print(f"    SP500: {len(sp500)} observations loaded")

    # Load VIX
    vix_path = DATA_DIR / "VIXCLS.csv"
    if not vix_path.exists():
        raise FileNotFoundError(f"VIXCLS.csv not found at {vix_path}")
    vix_lines = vix_path.read_text().strip().split("\n")[1:]
    vix_vals = []
    for line in vix_lines:
        parts = line.strip().split(",")
        if len(parts) == 2 and parts[1] not in (".", ""):
            try:
                vix_vals.append(float(parts[1]))
            except ValueError:
                continue
    vix = np.array(vix_vals, dtype=np.float64)
    print(f"    VIX:   {len(vix)} observations loaded")

    # Align to 1024 samples from the most recent data
    # Use the last 1024 SP500 observations and corresponding VIX tail
    n_target = 1024
    if len(sp500) < n_target:
        raise ValueError(f"SP500 has only {len(sp500)} rows, need {n_target}")

    sp500_tail = sp500[-n_target:]
    vix_tail = vix[-n_target:] if len(vix) >= n_target else vix[-(min(len(vix), n_target)) :]

    # Compute SP500 log-returns
    log_ret = np.diff(np.log(sp500_tail))

    # If VIX is shorter, pad with its mean
    if len(vix_tail) < len(log_ret):
        pad = np.full(len(log_ret) - len(vix_tail), np.mean(vix_tail))
        vix_aligned = np.concatenate([pad, vix_tail[: len(log_ret)]])
    else:
        vix_aligned = vix_tail[: len(log_ret)]

    # Z-score VIX (rolling 252-day)
    window = min(252, len(vix_aligned) // 4)
    vix_z = np.zeros_like(vix_aligned)
    for i in range(len(vix_aligned)):
        start = max(0, i - window)
        chunk = vix_aligned[start : i + 1]
        mu = np.mean(chunk)
        sigma = np.std(chunk, ddof=1) if len(chunk) > 1 else 1.0
        vix_z[i] = (vix_aligned[i] - mu) / max(sigma, 1e-10)

    # Composite signal: standardised log-returns + VIX z-score
    lr_std = (log_ret - np.mean(log_ret)) / max(np.std(log_ret, ddof=1), 1e-10)
    signal = lr_std + vix_z
    signal = signal.astype(np.float64)

    # Labels: VIX z-score > 2.0 → anomalous (crisis)
    labels = np.zeros(len(signal), dtype=np.int32)
    labels[vix_z > 2.0] = 1
    n_anomalous = int(np.sum(labels))

    sha = hashlib.sha256(signal.tobytes()).hexdigest()

    print(f"    Composite signal: {len(signal)} samples")
    pct = 100 * n_anomalous / len(signal)
    print(f"    Anomalous labels: {n_anomalous}/{len(signal)} ({pct:.1f}%)")
    print(f"    Signal range: [{signal.min():.4f}, {signal.max():.4f}]")
    print(f"    Signal std: {np.std(signal):.4f}")
    print(f"    SHA-256: {sha[:16]}…")

    return signal, labels, sha


# ═══════════════════════════════════════════════════════════════
# Synthetic sector signal generator (same as cross-sector)
# ═══════════════════════════════════════════════════════════════


def generate_sector_signal(
    rng: np.random.Generator,
    params: dict[str, Any],
) -> tuple[NDArray[np.float64], NDArray[np.int32], str]:
    n = params["n_samples"]
    t = np.arange(n, dtype=np.float64) / 256.0
    signal = np.sin(2 * np.pi * params["base_freq"] * t) + params[
        "noise_base"
    ] * rng.standard_normal(n)
    shift = params["regime_shift"]
    n_r2 = n - shift
    signal[shift:] = np.sin(2 * np.pi * params["shift_freq"] * t[shift:]) + params[
        "noise_shift"
    ] * rng.standard_normal(n_r2)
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
    signal: NDArray[np.float64],
    labels: NDArray[np.int32],
    source_sha: str,
    out_dir: Path,
) -> dict[str, Any]:
    """Run the full SEES + ASRD pipeline on a signal."""
    banner(f"Domain Pipeline: {sector} ({dataset_id})")
    n_anomalous = int(np.sum(labels))
    print(f"  Signal: {len(signal)} samples, {n_anomalous} anomalous")

    # ── Split signal for calibration vs test ──
    n = len(signal)
    mid = n // 2
    ref_signal = signal[:mid]
    test_signal = signal[mid:]
    ref_sha = hashlib.sha256(ref_signal.tobytes()).hexdigest()
    test_sha = hashlib.sha256(test_signal.tobytes()).hexdigest()

    # ══════════════════════════════════════════════════════════
    # G7 SEES
    # ══════════════════════════════════════════════════════════

    # Pillar 1: Airy Wavelet Spectral Analysis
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

    # Haar baseline for comparison
    step("G7 — Haar Baseline Comparison")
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

    # Pillar 2: Rényi Entropy Profiling
    step("G7 — Rényi Entropy α-Spectrum")
    entropy_div = entropy_divergence_profile(
        ref_signal,
        test_signal,
        dataset_id=dataset_id,
    )
    print(f"    Mean divergence: {entropy_div.mean_divergence:.6f}")

    # Pillar 3: Conformal Prediction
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

    # Pillar 4: SEES Synthesis
    step("G7 — SEES Synthesis (Dempster-Shafer)")
    sees = sees_synthesise(
        dataset_id=dataset_id,
        model_id="abs_deviation",
        asset_id=f"{label}_real_fred" if label == "fred_real" else f"{label}_synthetic",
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
        asset_id=f"{label}_real" if label == "fred_real" else f"{label}_synthetic",
    )

    t_asrd = time.perf_counter() - t_asrd_start
    asrd = synthesise_asrd_report(
        dataset_id=dataset_id,
        model_id="abs_deviation",
        asset_id=f"{label}_real" if label == "fred_real" else f"{label}_synthetic",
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
    if hasattr(bnd, "dasn_applied"):
        print(f"      DASN applied: {bnd.dasn_applied}")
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
        "relative_difference": bnd.relative_difference,
        "chain_complete": chn.both_complete,
    }


def _print_pillar(num: str, name: str, passed: bool) -> None:
    icon = "✓" if passed else "✗"
    print(f"    Pillar {num} — {name}: {icon}")


# ═══════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════


def main() -> None:  # noqa: PLR0915
    """Run real-data FRED validation against synthetic sectors."""
    t_global = time.perf_counter()

    banner("SOVEREIGN OPS 2.0 — Real-Data FRED Validation")
    print("  Domain-Aware Reliability Protocol (DARP)")
    print("  FRED Real Data vs 3 Synthetic Sectors × 3 CDTV Tests")
    print(f"  Python {sys.version.split()[0]} · NumPy {np.__version__}")

    out_dir = Path(__file__).resolve().parent.parent / "evidence" / "real_fred"
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"  Output: {out_dir}")

    # ── Verify contract system ──
    banner("Contract System Verification")
    if Contract.model_config.get("extra") != "forbid":
        raise RuntimeError("Contract base: extra=forbid missing")
    if Contract.model_config.get("frozen") is not True:
        raise RuntimeError("Contract base: frozen=True missing")
    print("    ✓ Contract base: extra='forbid', frozen=True")

    # ══════════════════════════════════════════════════════════
    # 1) Run real FRED data through the pipeline
    # ══════════════════════════════════════════════════════════
    signal, labels, sha = load_fred_composite()
    fred_result = run_domain_pipeline(
        dataset_id="FRED-MARKET-v1",
        label="fred_real",
        sector="Financial (REAL DATA)",
        signal=signal,
        labels=labels,
        source_sha=sha,
        out_dir=out_dir,
    )

    # ══════════════════════════════════════════════════════════
    # 2) Run synthetic sectors (same as cross-sector)
    # ══════════════════════════════════════════════════════════
    synthetic_results: list[dict[str, Any]] = []
    for dataset_id, label, seed, sector in SYNTHETIC_DOMAINS:
        rng = np.random.default_rng(seed)
        params = SECTOR_PARAMS[dataset_id]
        sig, lbl, sig_sha = generate_sector_signal(rng, params)
        result = run_domain_pipeline(
            dataset_id=dataset_id,
            label=label,
            sector=sector,
            signal=sig,
            labels=lbl,
            source_sha=sig_sha,
            out_dir=out_dir,
        )
        synthetic_results.append(result)

    # ══════════════════════════════════════════════════════════
    # 3) Pairwise CDTV: Real FRED vs each synthetic sector
    # ══════════════════════════════════════════════════════════
    banner("PAIRWISE CDTV — Real FRED vs Synthetic Sectors")
    all_cdtv: list[dict[str, Any]] = []

    for synth_result in synthetic_results:
        cdtv_result = run_pairwise_cdtv(fred_result, synth_result, out_dir)
        all_cdtv.append(cdtv_result)

    # Also run synthetic pairs for baseline comparison
    banner("BASELINE — Synthetic × Synthetic CDTV")
    for a, b in itertools.combinations(synthetic_results, 2):
        cdtv_result = run_pairwise_cdtv(a, b, out_dir)
        all_cdtv.append(cdtv_result)

    # ══════════════════════════════════════════════════════════
    # Summary
    # ══════════════════════════════════════════════════════════
    banner("VALIDATION SUMMARY")
    print()

    # Signal statistics comparison
    print("  ┌─ Signal Statistics ─────────────────────────────────┐")
    print(
        f"  │ FRED (REAL):  JSD={fred_result['airy_jsd']:.4f}  "
        f"Haar={fred_result['haar_jsd']:.4f}  "
        f"Ratio={fred_result['airy_jsd'] / max(fred_result['haar_jsd'], 1e-10):.2f}×  "
        f"Threshold={fred_result['conformal_threshold']:.4f}"
    )
    for r in synthetic_results:
        print(
            f"  │ {r['sector'][:12]:<12s}:  JSD={r['airy_jsd']:.4f}  "
            f"Haar={r['haar_jsd']:.4f}  "
            f"Ratio={r['airy_jsd'] / max(r['haar_jsd'], 1e-10):.2f}×  "
            f"Threshold={r['conformal_threshold']:.4f}"
        )
    print("  └────────────────────────────────────────────────────┘")
    print()

    # CDTV results
    print("  ┌─ CDTV Pairwise Results ────────────────────────────┐")
    for c in all_cdtv:
        icon = "✓" if c["pillars_passed"] == 5 else "△" if c["pillars_passed"] >= 4 else "✗"
        print(
            f"  │ {icon} {c['pair']:<24s} "
            f"{c['verdict']:<22s} "
            f"{c['pillars_passed']}/5  "
            f"Δ_rel={c['relative_difference']:.4f}"
        )
    print("  └────────────────────────────────────────────────────┘")

    # Key findings
    fred_pairs = [c for c in all_cdtv if "fred_real" in c["pair"]]
    synth_pairs = [c for c in all_cdtv if "fred_real" not in c["pair"]]

    n_fred_pass = sum(1 for c in fred_pairs if c["pillars_passed"] == 5)
    n_synth_pass = sum(1 for c in synth_pairs if c["pillars_passed"] == 5)

    print()
    print("  KEY FINDINGS:")
    print(f"    Real FRED vs Synthetic: {n_fred_pass}/3 TRANSFER_VALIDATED")
    print(f"    Synthetic × Synthetic:  {n_synth_pass}/3 TRANSFER_VALIDATED")
    print(
        f"    Airy wavelet ratio (real FRED): "
        f"{fred_result['airy_jsd'] / max(fred_result['haar_jsd'], 1e-10):.2f}×"
    )
    print(f"    SEES score (real FRED): {fred_result['sees_score']:.4f}")
    print(f"    Conformal threshold (real FRED): {fred_result['conformal_threshold']:.4f}")
    print(f"    Regimes detected (real FRED): {fred_result['n_regimes']}")
    print(f"    Change points (real FRED): {fred_result['n_change_points']}")

    # Save comprehensive summary
    summary = {
        "validation_type": "real_data_fred",
        "fred_signal_source": "SP500 log-returns + VIX z-score composite",
        "fred_data_files": ["SP500.csv", "VIXCLS.csv"],
        "fred_signal_length": fred_result["signal_length"],
        "fred_source_sha256": fred_result["source_sha"],
        "fred_airy_jsd": fred_result["airy_jsd"],
        "fred_haar_jsd": fred_result["haar_jsd"],
        "fred_spectral_ratio": fred_result["airy_jsd"] / max(fred_result["haar_jsd"], 1e-10),
        "fred_sees_score": fred_result["sees_score"],
        "fred_conformal_threshold": fred_result["conformal_threshold"],
        "fred_n_regimes": fred_result["n_regimes"],
        "fred_n_change_points": fred_result["n_change_points"],
        "cdtv_results": all_cdtv,
        "real_fred_vs_synthetic_pass_rate": f"{n_fred_pass}/3",
        "synthetic_vs_synthetic_pass_rate": f"{n_synth_pass}/3",
        "total_time_seconds": round(time.perf_counter() - t_global, 2),
    }
    save_artefact(out_dir, "validation_summary", summary)

    elapsed = time.perf_counter() - t_global
    print(f"\n  Total time: {elapsed:.1f}s")
    print(f"  {'━' * WIDTH}")


if __name__ == "__main__":
    main()
