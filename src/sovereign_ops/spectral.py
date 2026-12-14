"""G7 · Multi-Resolution Wavelet Spectral Decomposition.

Implements **two** wavelet analysis engines from first principles
(no external wavelet library):

1. **Haar Wavelet Packet Transform (WPT)**: full binary tree
   decomposition into 2^J time-frequency sub-bands.  Retained for
   backward compatibility and step-change detection.

2. **Airy Wavelet (GMW β=3, γ=3) Continuous Wavelet Transform
   (CWT)**: analytic wavelet with near-optimal Heisenberg
   time-frequency concentration.  The default for high-dimensional
   telemetry data where frequency resolution matters.

GMW Mathematical Foundation
---------------------------
The GMW family (Olhede & Walden, 2002) is defined in the frequency
domain:

    Ψ̂(ω) = a_{β,γ} · ω^β · exp(−ω^γ)   for ω > 0

The special case **β = γ = 3** ("Airy wavelet") yields:
  - Time-bandwidth product P = √(βγ) = 3
  - Peak frequency ω_p = (β/γ)^{1/γ} = 1
  - Near-zero skewness of the demodulated wavelet for gamma = 3
    (Lilly and Olhede, 2009); whether this helps detection is an empirical
    question, answered for real data in results/darp_real_validation.md

The CWT is computed via frequency-domain multiplication:
  W(s, t) = IFFT[ X̂(ω) · √s · Ψ̂*(sω) ]

where s is the scale parameter.  This is O(N log N) per scale.

Energy at scale s:
  E_s = mean of |W(s, t)|² over the samples outside the cone of influence

The normalised energy spectrum across scales provides a continuous,
log-spaced spectral fingerprint.

Divergences are reported as Monte Carlo p-values against nominal history
(``AiryNullModel``), because a raw divergence has no common meaning across
window lengths, scale counts or domains.

References
----------
Olhede, S. C. & Walden, A. T. (2002). Generalized Morse Wavelets.
    IEEE Transactions on Signal Processing, 50(11), 2661-2670.
Lilly, J. M. & Olhede, S. C. (2009). Higher-Order Properties of Analytic
    Wavelets. IEEE Transactions on Signal Processing, 57(1), 146-160.
Lilly, J. M. & Olhede, S. C. (2012). Generalized Morse Wavelets
    as a Superfamily of Analytic Wavelets. IEEE TSP, 60(11), 6036-6041.
Lilly, J. M. (2017). Element analysis: a wavelet-based method for analysing
    time-localized events in noisy time series. Proceedings of the Royal
    Society A, 473(2200), 20160776.

**No live telemetry**: operates on historical arrays only.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from sovereign_ops.contracts import DatasetId
from sovereign_ops.g7_contracts import (
    AiryDivergenceCalibration,
    AiryScaleNode,
    AiryScalogramSpectrum,
    AiryWaveletConfig,
    SpectralDivergenceScore,
    WaveletNode,
    WaveletPacketSpectrum,
)

__all__ = [
    # Haar WPT (legacy)
    "haar_wavelet_packet_decompose",
    "build_energy_spectrum",
    "spectral_divergence",
    # Airy Wavelet CWT (GMW family)
    "airy_wavelet_frequency",
    "airy_cwt",
    "build_airy_spectrum",
    "airy_spectral_divergence",
    "airy_cone_of_influence",
    "airy_divergence_pvalue",
    "AiryNullModel",
    "airy_band_scales",
    "airy_window_energies",
    "airy_trimmed_energies",
    "airy_peak_frequency",
    "airy_max_scale",
]

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_SQRT2_INV: float = 1.0 / math.sqrt(2.0)
_EPS: float = 1e-15  # floor to avoid log(0)


# ---------------------------------------------------------------------------
# Haar wavelet packet transform (from first principles)
# ---------------------------------------------------------------------------


def _haar_low(signal: NDArray[np.float64]) -> NDArray[np.float64]:
    """Apply Haar low-pass filter and downsample by 2.

    h[n] = [1/√2, 1/√2]  →  y[k] = (x[2k] + x[2k+1]) / √2
    """
    n = len(signal)
    # Pad to even length if needed
    if n % 2 != 0:
        signal = np.append(signal, signal[-1])
        n += 1
    return (signal[0:n:2] + signal[1:n:2]) * _SQRT2_INV


def _haar_high(signal: NDArray[np.float64]) -> NDArray[np.float64]:
    """Apply Haar high-pass filter and downsample by 2.

    g[n] = [1/√2, −1/√2]  →  y[k] = (x[2k] − x[2k+1]) / √2
    """
    n = len(signal)
    if n % 2 != 0:
        signal = np.append(signal, signal[-1])
        n += 1
    return (signal[0:n:2] - signal[1:n:2]) * _SQRT2_INV


def haar_wavelet_packet_decompose(
    signal: NDArray[np.float64],
    *,
    depth: int,
) -> dict[tuple[int, int], NDArray[np.float64]]:
    """Full wavelet packet decomposition to the specified depth.

    Parameters
    ----------
    signal:
        1-D array of float64 values (NaNs are replaced by 0).
    depth:
        Decomposition depth (1 ≤ depth ≤ 12).

    Returns
    -------
    Dictionary mapping (level, index) → coefficient array for every
    node in the full binary tree from level 0 to ``depth``.

    Raises
    ------
    ValueError
        If signal is not 1-D or depth is out of range.
    """
    if signal.ndim != 1:
        raise ValueError("Signal must be 1-D")
    if not 1 <= depth <= 12:
        raise ValueError(f"Depth must be in [1, 12], got {depth}")
    if len(signal) < 2:
        raise ValueError("Signal must have at least 2 samples")

    # Replace NaN with 0 (missing data = no energy contribution)
    clean = np.where(np.isnan(signal), 0.0, signal).astype(np.float64)

    # Tree: (level, index) → coefficients
    tree: dict[tuple[int, int], NDArray[np.float64]] = {(0, 0): clean}

    for level in range(1, depth + 1):
        for parent_idx in range(2 ** (level - 1)):
            parent = tree.get((level - 1, parent_idx))
            if parent is None or len(parent) < 2:
                # Leaf reached before target depth: propagate as-is
                tree[(level, 2 * parent_idx)] = parent if parent is not None else np.array([0.0])
                tree[(level, 2 * parent_idx + 1)] = np.array([0.0])
                continue

            # Low-pass (approximation) → left child
            tree[(level, 2 * parent_idx)] = _haar_low(parent)
            # High-pass (detail) → right child
            tree[(level, 2 * parent_idx + 1)] = _haar_high(parent)

    return tree


# ---------------------------------------------------------------------------
# Energy spectrum construction
# ---------------------------------------------------------------------------


def build_energy_spectrum(
    signal: NDArray[np.float64],
    *,
    dataset_id: DatasetId,
    depth: int = 4,
    source_sha256: str,
) -> WaveletPacketSpectrum:
    """Build the normalised wavelet packet energy spectrum.

    Parameters
    ----------
    signal:
        1-D float64 signal array.
    dataset_id:
        Domain identifier.
    depth:
        Wavelet packet decomposition depth (default 4 → 16 sub-bands).
    source_sha256:
        SHA-256 of the source data for provenance.

    Returns
    -------
    WaveletPacketSpectrum contract with energy at each leaf node.
    """
    tree = haar_wavelet_packet_decompose(signal, depth=depth)
    n = max(len(signal), 1)

    # Collect leaf nodes at the target depth
    n_leaves = 2**depth
    nodes: list[WaveletNode] = []
    total_energy = 0.0

    for idx in range(n_leaves):
        coeffs = tree.get((depth, idx))
        if coeffs is None or len(coeffs) == 0:
            energy = 0.0
            count = 0
        else:
            energy = float(np.sum(coeffs**2)) / n
            count = len(coeffs)
        total_energy += energy
        nodes.append(
            WaveletNode(
                level=depth,
                index=idx,
                energy=round(energy, 10),
                coefficient_count=count,
            )
        )

    return WaveletPacketSpectrum(
        dataset_id=dataset_id,
        depth=depth,
        nodes=tuple(nodes),
        total_energy=round(total_energy, 10),
        signal_length=len(signal),
        source_sha256=source_sha256,
    )


# ---------------------------------------------------------------------------
# Spectral divergence scoring
# ---------------------------------------------------------------------------


def _normalise_spectrum(spectrum: WaveletPacketSpectrum) -> NDArray[np.float64]:
    """Extract and normalise the energy vector to a probability distribution."""
    energies = np.array([n.energy for n in spectrum.nodes], dtype=np.float64)
    total = energies.sum()
    if total < _EPS:
        # Uniform distribution when signal has near-zero energy
        return np.full(len(energies), 1.0 / len(energies))
    return energies / total


def spectral_divergence(
    reference: WaveletPacketSpectrum,
    test: WaveletPacketSpectrum,
) -> SpectralDivergenceScore:
    """Compute KL and JS divergence between two wavelet energy spectra.

    Parameters
    ----------
    reference:
        Energy spectrum from the reference (training) signal.
    test:
        Energy spectrum from the test signal.

    Returns
    -------
    SpectralDivergenceScore with both divergence measures, the
    dominant anomaly band, and the maximum per-band energy ratio.

    Raises
    ------
    ValueError
        If spectra have different depths or domains.
    """
    if reference.dataset_id != test.dataset_id:
        raise ValueError("Cross-domain spectral comparison prohibited")
    if reference.depth != test.depth:
        raise ValueError(f"Spectra must have equal depth: {reference.depth} vs {test.depth}")

    p_ref = _normalise_spectrum(reference)
    p_test = _normalise_spectrum(test)
    n_bands = len(p_ref)

    # Floor to avoid log(0)
    p_ref_safe = np.maximum(p_ref, _EPS)
    p_test_safe = np.maximum(p_test, _EPS)

    # KL divergence: D_KL(P_test ‖ P_ref) = Σ P_test · log(P_test / P_ref)
    kl = float(np.sum(p_test_safe * np.log(p_test_safe / p_ref_safe)))

    # Jensen-Shannon divergence: D_JS = ½ D_KL(P‖M) + ½ D_KL(Q‖M)
    m = 0.5 * (p_ref_safe + p_test_safe)
    js = float(
        0.5 * np.sum(p_ref_safe * np.log(p_ref_safe / m))
        + 0.5 * np.sum(p_test_safe * np.log(p_test_safe / m))
    )

    # Find the sub-band with maximum energy ratio change
    ratios = np.where(
        p_ref_safe > _EPS,
        p_test_safe / p_ref_safe,
        np.ones(n_bands),
    )
    max_ratio_band = int(np.argmax(np.abs(np.log(np.maximum(ratios, _EPS)))))
    max_ratio = float(ratios[max_ratio_band])

    # Provenance hashes
    ref_hash = hashlib.sha256(
        json.dumps([float(x) for x in p_ref], separators=(",", ":")).encode()
    ).hexdigest()
    test_hash = hashlib.sha256(
        json.dumps([float(x) for x in p_test], separators=(",", ":")).encode()
    ).hexdigest()

    return SpectralDivergenceScore(
        dataset_id=reference.dataset_id,
        kl_divergence=round(max(kl, 0.0), 10),
        js_divergence=round(max(js, 0.0), 10),
        n_subbands=n_bands,
        max_subband_ratio=round(max_ratio, 10),
        dominant_anomaly_band=max_ratio_band,
        reference_sha256=ref_hash,
        test_sha256=test_hash,
    )


# ═══════════════════════════════════════════════════════════════════
# Airy Wavelet (GMW β=3, γ=3) Continuous Wavelet Transform
# ═══════════════════════════════════════════════════════════════════


def _airy_peak_frequency(beta: float, gamma: float) -> float:
    """Peak frequency ω_p = (β/γ)^{1/γ} of the Airy wavelet."""
    return float((beta / gamma) ** (1.0 / gamma))


def airy_peak_frequency(beta: float = 3.0, gamma: float = 3.0) -> float:
    """Peak frequency omega_p = (beta/gamma)^(1/gamma) in radians per sample at scale 1."""
    return _airy_peak_frequency(beta, gamma)


def airy_max_scale(window_length: int, beta: float = 3.0, gamma: float = 3.0) -> float:
    """Largest scale whose wavelet duration P s / omega_p fits in a quarter of the window.

    Floored at 2; P = sqrt(beta gamma).  The cap used by :class:`AiryNullModel`.
    """
    return max(
        float(window_length) * _airy_peak_frequency(beta, gamma) / (4.0 * math.sqrt(beta * gamma)),
        2.0,
    )


def _airy_normalising_constant(beta: float, gamma: float) -> float:
    """Normalising constant a_{β,γ} so that Ψ̂(ω_p) = 1.

    a_{β,γ} = ω_p^{-β} · exp(ω_p^γ)
    """
    omega_p = _airy_peak_frequency(beta, gamma)
    return float(omega_p ** (-beta) * math.exp(omega_p**gamma))


def airy_wavelet_frequency(
    omega: NDArray[np.float64],
    beta: float = 3.0,
    gamma: float = 3.0,
) -> NDArray[np.float64]:
    """Evaluate the GMW in the frequency domain.

    Ψ̂(ω) = a_{β,γ} · ω^β · exp(−ω^γ)   for ω > 0
    Ψ̂(ω) = 0                              for ω ≤ 0

    Parameters
    ----------
    omega:
        Angular frequency array (radians).
    beta:
        Controls oscillation count.  Default 3.0.
    gamma:
        Controls time-frequency box asymmetry.  Default 3.0.

    Returns
    -------
    Complex-valued frequency-domain wavelet (analytic: zero for ω ≤ 0).
    """
    a = _airy_normalising_constant(beta, gamma)
    psi = np.zeros_like(omega, dtype=np.float64)
    pos = omega > 0
    psi[pos] = a * omega[pos] ** beta * np.exp(-(omega[pos] ** gamma))
    return psi


def airy_cwt(
    signal: NDArray[np.float64],
    scales: NDArray[np.float64],
    beta: float = 3.0,
    gamma: float = 3.0,
    *,
    padding: Literal["reflect", "none"] = "reflect",
) -> NDArray[np.complex128]:
    """Compute the CWT using Generalized Morse Wavelets via FFT.

    W(s, t) = IFFT[ X̂(ω) · √s · Ψ̂*(sω) ]

    Parameters
    ----------
    signal:
        1-D real-valued signal.  NaNs are replaced with 0.
    scales:
        1-D array of CWT scales (> 0).
    beta:
        GMW β parameter (default 3.0: Airy wavelet).
    gamma:
        GMW γ parameter (default 3.0: Airy wavelet).
    padding:
        ``"reflect"`` (default) removes the mean and mirrors the signal at
        both ends before the FFT, so the transform does not wrap the end of
        the signal onto its start.  ``"none"`` reproduces the circular
        transform of releases up to 2.1.4.

    Returns
    -------
    Complex coefficient matrix of shape (n_scales, n_signal).
    Each row is the CWT at that scale across all time points.

    Raises
    ------
    ValueError
        If signal is not 1-D or scales contain non-positive values.
    """
    if signal.ndim != 1:
        raise ValueError("Signal must be 1-D")
    if len(signal) < 2:
        raise ValueError("Signal must have at least 2 samples")
    if np.any(scales <= 0):
        raise ValueError("All scales must be positive")

    # Clean NaN
    clean = np.where(np.isnan(signal), 0.0, signal).astype(np.float64)
    n = len(clean)

    if padding == "reflect":
        centred = clean - float(np.mean(clean))
        work = np.concatenate([centred[::-1], centred, centred[::-1]])
        offset = n
    else:
        work = clean
        offset = 0
    m = len(work)

    # FFT of the (padded) signal
    signal_fft = np.fft.fft(work)

    # Angular frequencies for the FFT
    omega = 2.0 * np.pi * np.fft.fftfreq(m)

    # Allocate output
    coefficients = np.empty((len(scales), n), dtype=np.complex128)

    for i, s in enumerate(scales):
        # Scaled wavelet in frequency domain: √s · Ψ̂(s·ω).  Ψ̂ is real, so
        # its conjugate is itself.
        psi_scaled = math.sqrt(s) * airy_wavelet_frequency(s * omega, beta, gamma)
        coefficients[i, :] = np.fft.ifft(signal_fft * psi_scaled)[offset : offset + n]

    return coefficients


def airy_cone_of_influence(scale: float, beta: float = 3.0, gamma: float = 3.0) -> int:
    """Number of samples at each edge affected by the boundary at ``scale``.

    Uses the wavelet duration P·s/ω_p (Lilly 2017), with P = √(βγ) the
    time-bandwidth product and ω_p the peak frequency.
    """
    p = math.sqrt(beta * gamma)
    return int(math.ceil(p * scale / _airy_peak_frequency(beta, gamma)))


def _make_airy_config(
    beta: float,
    gamma: float,
    n_scales: int,
    min_scale: float,
    max_scale: float,
) -> AiryWaveletConfig:
    """Construct a AiryWaveletConfig contract."""
    omega_p = _airy_peak_frequency(beta, gamma)
    p = math.sqrt(beta * gamma)
    return AiryWaveletConfig(
        beta=beta,
        gamma=gamma,
        n_scales=n_scales,
        min_scale=min_scale,
        max_scale=max_scale,
        time_bandwidth_product=round(p, 10),
        peak_frequency=round(omega_p, 10),
    )


def build_airy_spectrum(
    signal: NDArray[np.float64],
    *,
    dataset_id: DatasetId,
    source_sha256: str,
    beta: float = 3.0,
    gamma: float = 3.0,
    n_scales: int = 32,
    min_scale: float = 1.0,
    max_scale: float | None = None,
) -> AiryScalogramSpectrum:
    """Build the normalised GMW scalogram energy spectrum.

    Computes the CWT at ``n_scales`` logarithmically spaced scales,
    then extracts the energy and mean instantaneous frequency at each
    scale to produce a continuous spectral fingerprint.

    Parameters
    ----------
    signal:
        1-D float64 signal.
    dataset_id:
        Domain identifier.
    source_sha256:
        SHA-256 of the source data for provenance.
    beta:
        GMW β parameter (default 3.0).
    gamma:
        GMW γ parameter (default 3.0).
    n_scales:
        Number of CWT scales (default 32).
    min_scale:
        Minimum scale (default 1.0).
    max_scale:
        Maximum scale.  Default: the largest scale whose wavelet duration
        P·s/ω_p fits in a quarter of the signal, so at least half of every
        row lies outside the cone of influence.

    Returns
    -------
    AiryScalogramSpectrum contract.

    Notes
    -----
    Scale energy is averaged over coefficients outside the cone of
    influence only, so boundary artefacts do not enter the fingerprint.
    Releases up to 2.1.4 used max_scale = n/4 (a wavelet longer than the
    signal) and averaged over all coefficients.
    """
    n = len(signal)
    p_tb = math.sqrt(beta * gamma)
    if max_scale is None:
        fit = float(n) * _airy_peak_frequency(beta, gamma) / (4.0 * p_tb)
        max_scale = max(fit, min_scale + 1.0)

    # Logarithmically spaced scales
    scales = np.logspace(
        np.log10(min_scale),
        np.log10(max_scale),
        n_scales,
        dtype=np.float64,
    )

    # Compute CWT
    coefficients = airy_cwt(signal, scales, beta=beta, gamma=gamma)

    omega_p = _airy_peak_frequency(beta, gamma)
    total_energy = 0.0
    nodes: list[AiryScaleNode] = []

    for i, s in enumerate(scales):
        edge = min(airy_cone_of_influence(float(s), beta, gamma), max((n - 2) // 2, 0))
        row = coefficients[i, edge : n - edge] if n - 2 * edge >= 2 else coefficients[i, :]
        energy = float(np.mean(np.abs(row) ** 2)) if len(row) else 0.0
        total_energy += energy

        # Centre frequency at this scale (relative to sampling rate)
        centre_freq = omega_p / (2.0 * np.pi * s)

        # Mean instantaneous frequency via analytic signal phase derivative
        phase = np.angle(row)
        inst_freq_raw = np.diff(np.unwrap(phase)) / (2.0 * np.pi)
        # Energy-weighted mean (using magnitude as weight)
        weights = np.abs(row[:-1]) ** 2
        w_sum = weights.sum()
        if w_sum > _EPS:
            mean_if = float(np.sum(inst_freq_raw * weights) / w_sum)
        else:
            mean_if = centre_freq

        nodes.append(
            AiryScaleNode(
                scale_index=i,
                scale=round(float(s), 10),
                centre_frequency=round(centre_freq, 10),
                energy=round(energy, 10),
                mean_instantaneous_frequency=round(mean_if, 10),
                coefficient_count=len(row),
            )
        )

    config = _make_airy_config(beta, gamma, n_scales, min_scale, max_scale)

    return AiryScalogramSpectrum(
        dataset_id=dataset_id,
        config=config,
        nodes=tuple(nodes),
        total_energy=round(total_energy, 10),
        signal_length=n,
        source_sha256=source_sha256,
    )


# ---------------------------------------------------------------------------
# GMW Spectral divergence scoring
# ---------------------------------------------------------------------------


def _normalise_airy_spectrum(
    spectrum: AiryScalogramSpectrum,
) -> NDArray[np.float64]:
    """Extract and normalise the scale-energy vector to a distribution."""
    energies = np.array([n.energy for n in spectrum.nodes], dtype=np.float64)
    total = energies.sum()
    if total < _EPS:
        return np.full(len(energies), 1.0 / len(energies))
    return energies / total


def airy_spectral_divergence(
    reference: AiryScalogramSpectrum,
    test: AiryScalogramSpectrum,
) -> SpectralDivergenceScore:
    """Compute KL and JS divergence between two Airy scalogram spectra.

    Produces the same ``SpectralDivergenceScore`` contract as the Haar
    WPT path, so the downstream SEES synthesis pipeline is unchanged.

    Parameters
    ----------
    reference:
        Scalogram spectrum from the reference (training) signal.
    test:
        Scalogram spectrum from the test signal.

    Returns
    -------
    SpectralDivergenceScore: same type as ``spectral_divergence()``,
    ensuring full backward compatibility with the synthesis layer.

    Raises
    ------
    ValueError
        If spectra have different domains or scale counts.
    """
    if reference.dataset_id != test.dataset_id:
        raise ValueError("Cross-domain spectral comparison prohibited")
    if len(reference.nodes) != len(test.nodes):
        raise ValueError(
            f"Spectra must have equal scale count: {len(reference.nodes)} vs {len(test.nodes)}"
        )

    p_ref = _normalise_airy_spectrum(reference)
    p_test = _normalise_airy_spectrum(test)
    n_bands = len(p_ref)

    p_ref_safe = np.maximum(p_ref, _EPS)
    p_test_safe = np.maximum(p_test, _EPS)

    # KL divergence: D_KL(P_test ‖ P_ref)
    kl = float(np.sum(p_test_safe * np.log(p_test_safe / p_ref_safe)))

    # Jensen-Shannon divergence
    m = 0.5 * (p_ref_safe + p_test_safe)
    js = float(
        0.5 * np.sum(p_ref_safe * np.log(p_ref_safe / m))
        + 0.5 * np.sum(p_test_safe * np.log(p_test_safe / m))
    )

    # Dominant anomaly band (scale with largest log-ratio)
    ratios = np.where(
        p_ref_safe > _EPS,
        p_test_safe / p_ref_safe,
        np.ones(n_bands),
    )
    max_ratio_band = int(np.argmax(np.abs(np.log(np.maximum(ratios, _EPS)))))
    max_ratio = float(ratios[max_ratio_band])

    # Provenance hashes
    ref_hash = hashlib.sha256(
        json.dumps([float(x) for x in p_ref], separators=(",", ":")).encode()
    ).hexdigest()
    test_hash = hashlib.sha256(
        json.dumps([float(x) for x in p_test], separators=(",", ":")).encode()
    ).hexdigest()

    return SpectralDivergenceScore(
        dataset_id=reference.dataset_id,
        kl_divergence=round(max(kl, 0.0), 10),
        js_divergence=round(max(js, 0.0), 10),
        n_subbands=n_bands,
        max_subband_ratio=round(max_ratio, 10),
        dominant_anomaly_band=max_ratio_band,
        reference_sha256=ref_hash,
        test_sha256=test_hash,
    )


# ---------------------------------------------------------------------------
# Null calibration of the Airy divergence
# ---------------------------------------------------------------------------


def airy_band_scales(
    n_scales: int,
    beta: float = 3.0,
    gamma: float = 3.0,
    max_scale: float | None = None,
) -> NDArray[np.float64]:
    """Scales whose peak frequencies are the centres of a uniform frequency partition.

    The band [omega_min, pi] (radians per sample, up to Nyquist) is split into
    ``n_scales`` equal bands and the scale for band k peaks at its centre.
    ``omega_min`` is 0, or omega_p / max_scale when ``max_scale`` is given, so
    no band needs a wavelet longer than the window allows.  With
    omega_min = 0 this is the partition of a wavelet packet tree with
    ``n_scales`` leaves.  Returned largest scale (lowest frequency) first.
    """
    if n_scales < 1:
        raise ValueError("n_scales must be positive")
    peak = _airy_peak_frequency(beta, gamma)
    low = 0.0 if max_scale is None else peak / max_scale
    if not 0.0 <= low < np.pi:
        raise ValueError("max_scale is too small for any band below Nyquist")
    centres = low + (np.pi - low) * (np.arange(n_scales, dtype=np.float64) + 0.5) / n_scales
    return np.asarray(peak / centres, dtype=np.float64)


def airy_trimmed_energies(
    coefficients: NDArray[np.complex128],
    scales: NDArray[np.float64],
    beta: float = 3.0,
    gamma: float = 3.0,
) -> NDArray[np.float64]:
    """Mean |W(s, t)|^2 per scale outside the cone of influence.

    ``coefficients`` has one row per scale (as returned by :func:`airy_cwt`);
    when the cone covers a whole row, the full row is used.
    """
    n = coefficients.shape[1]
    out = np.empty(len(scales), dtype=np.float64)
    for i, sc in enumerate(scales):
        edge = min(airy_cone_of_influence(float(sc), beta, gamma), max((n - 2) // 2, 0))
        row = coefficients[i, edge : n - edge] if n - 2 * edge >= 2 else coefficients[i, :]
        out[i] = float(np.mean(np.abs(row) ** 2))
    return out


def _window_energies(
    x: NDArray[np.float64], scales: NDArray[np.float64], beta: float, gamma: float
) -> NDArray[np.float64]:
    """Cone-of-influence-trimmed mean scale energies of one window."""
    coefficients = airy_cwt(np.asarray(x, dtype=np.float64), scales, beta=beta, gamma=gamma)
    return airy_trimmed_energies(coefficients, scales, beta, gamma)


def airy_window_energies(
    x: NDArray[np.float64],
    *,
    n_scales: int = 16,
    beta: float = 3.0,
    gamma: float = 3.0,
) -> NDArray[np.float64]:
    """Full-band Airy scale energies of one window (public helper).

    Scales from :func:`airy_band_scales` with the window-length cap used by
    :class:`AiryNullModel`; energies are cone-of-influence-trimmed means of
    |W(s, t)|^2, largest scale first, not normalised.
    """
    n = len(x)
    max_scale = max(
        float(n) * _airy_peak_frequency(beta, gamma) / (4.0 * math.sqrt(beta * gamma)), 2.0
    )
    scales = airy_band_scales(n_scales, beta, gamma, max_scale=max_scale)
    return _window_energies(np.asarray(x, dtype=np.float64), scales, beta, gamma)


def _js(p_energy: NDArray[np.float64], q_energy: NDArray[np.float64]) -> float:
    p = np.maximum(p_energy / max(float(p_energy.sum()), _EPS), _EPS)
    q = np.maximum(q_energy / max(float(q_energy.sum()), _EPS), _EPS)
    m = 0.5 * (p + q)
    return float(0.5 * np.sum(p * np.log(p / m)) + 0.5 * np.sum(q * np.log(q / m)))


class AiryNullModel:
    """Reference fingerprint and null divergences for one asset.

    Built once from nominal history; scoring a window is then one transform
    and one comparison.  The reference fingerprint uses the first half of the
    history and the null windows the second half.  Windows with non-finite values must be handled by
    the caller (they carry no spectral evidence).

    ``valid`` marks which history samples are observed (not gap-filled).  When
    it is given, reference blocks and null windows are drawn only from
    stretches whose gap-filled fraction is at most ``max_missing_fraction``,
    the same rule the caller should apply to the windows it scores; otherwise
    the null would describe interpolated data rather than the signal.
    """

    def __init__(
        self,
        history: NDArray[np.float64],
        window_length: int,
        *,
        n_null: int = 199,
        seed: int = 0,
        n_scales: int = 16,
        beta: float = 3.0,
        gamma: float = 3.0,
        valid: NDArray[np.bool_] | None = None,
        max_missing_fraction: float = 0.2,
        scale_grid: Literal["full_band", "log"] = "full_band",
    ) -> None:
        ref = np.asarray(history, dtype=np.float64)
        ok = np.ones(len(ref), dtype=bool) if valid is None else np.asarray(valid, dtype=bool)
        if len(ok) != len(ref):
            raise ValueError("valid must have the same length as history")
        if scale_grid not in ("full_band", "log"):
            raise ValueError("scale_grid must be 'full_band' or 'log'")
        if window_length < 8:
            raise ValueError("window_length must be at least 8")
        if len(ref) < 2 * window_length:
            raise ValueError("history must be at least twice the window length")
        if not np.all(np.isfinite(ref)):
            raise ValueError("history must be finite")
        self.window_length = window_length
        self.n_scales = n_scales
        self.beta = beta
        self.gamma = gamma
        self.seed = seed
        self.scale_grid = scale_grid
        self.max_scale = max(
            float(window_length)
            * _airy_peak_frequency(beta, gamma)
            / (4.0 * math.sqrt(beta * gamma)),
            2.0,
        )
        # full_band: peak frequencies at the centres of n_scales equal bands
        # from omega_p / max_scale to Nyquist (close to the partition the Haar
        # packet baseline uses; the lower edge keeps every wavelet within the
        # window-length cap).
        # log: scales 1 .. max_scale, log-spaced (releases up to 2.2.0.dev0);
        # its smallest scale peaks at 1 rad/sample (about 0.16 cycles per
        # sample), so the band from there to Nyquist is barely analysed.
        self.scales = (
            airy_band_scales(n_scales, beta, gamma, max_scale=self.max_scale)
            if scale_grid == "full_band"
            else np.logspace(0.0, np.log10(self.max_scale), n_scales, dtype=np.float64)
        )
        # Out-of-sample null: the fingerprint is built from the first half of
        # the history and the null windows are drawn from the second half, so
        # a null window never contributes to the reference it is compared with.
        half = len(ref) // 2
        reference_part = ref[:half]
        null_part = ref[half:]
        max_missing = int(math.floor(max_missing_fraction * window_length + 1e-9))

        def missing_counts(mask: NDArray[np.bool_]) -> NDArray[np.int64]:
            c = np.concatenate([[0], np.cumsum(~mask)])
            return np.asarray(c[window_length:] - c[:-window_length], dtype=np.int64)

        ref_missing = missing_counts(ok[:half])
        n_blocks = len(reference_part) // window_length
        self.reference_starts = [
            k * window_length
            for k in range(n_blocks)
            if ref_missing[k * window_length] <= max_missing
        ]
        blocks = [reference_part[st : st + window_length] for st in self.reference_starts]
        if not blocks:
            raise ValueError("no reference block meets the missing-data limit")
        self.reference_energy = np.mean([self._energies(b) for b in blocks], axis=0)
        self.n_reference_blocks = len(blocks)
        eligible = np.flatnonzero(missing_counts(ok[half:]) <= max_missing)
        if len(eligible) == 0:
            raise ValueError("no null window meets the missing-data limit")
        self.n_null_candidates = len(eligible)
        rng = np.random.default_rng(seed)
        starts = eligible[rng.integers(0, len(eligible), size=n_null)]
        self.null = np.sort(
            np.array([self.divergence(null_part[st : st + window_length]) for st in starts])
        )

    def _energies(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        return _window_energies(x, self.scales, self.beta, self.gamma)

    def divergence(self, window: NDArray[np.float64]) -> float:
        """Jensen-Shannon divergence (nats) of a window from the reference."""
        if len(window) != self.window_length:
            raise ValueError("window has the wrong length")
        return _js(self.reference_energy, self._energies(window))

    def p_value(self, window: NDArray[np.float64]) -> float:
        """Monte Carlo p-value of a window's divergence under the null."""
        observed = self.divergence(window)
        n_ge = len(self.null) - int(np.searchsorted(self.null, observed, side="left"))
        return (1.0 + n_ge) / (len(self.null) + 1.0)


def airy_divergence_pvalue(
    reference_history: NDArray[np.float64],
    test_window: NDArray[np.float64],
    *,
    dataset_id: DatasetId,
    n_null: int = 99,
    seed: int = 0,
    n_scales: int = 16,
    beta: float = 3.0,
    gamma: float = 3.0,
    valid: NDArray[np.bool_] | None = None,
    max_missing_fraction: float = 0.2,
    scale_grid: Literal["full_band", "log"] = "full_band",
) -> AiryDivergenceCalibration:
    """Calibrate an Airy divergence against windows of nominal history.

    A raw Jensen-Shannon divergence depends on the number of scales, the
    window length and the noise level, so it cannot be compared across
    domains or against another transform.  This function returns a Monte
    Carlo p-value: how unusual the test window's divergence is relative to
    windows of the same length taken from the nominal reference history.

    Parameters
    ----------
    reference_history:
        Nominal history, at least twice as long as ``test_window``.
    test_window:
        Window to score.
    dataset_id:
        Domain identifier.
    n_null:
        Number of historical windows drawn for the null distribution.
    seed:
        Seed for the window draws (recorded in the contract).
    n_scales, beta, gamma:
        Scalogram settings, shared by reference, null and test.
    valid, max_missing_fraction:
        Observed-sample mask of ``reference_history`` and the largest
        gap-filled fraction allowed in a reference block or null window
        (passed to :class:`AiryNullModel`).  Without ``valid`` every sample
        counts as observed, so gap-filled history must be marked by the
        caller.
    scale_grid:
        ``"full_band"`` (default): scales centred on equal frequency bands
        up to Nyquist; ``"log"``: the log-spaced grid of earlier releases.

    Returns
    -------
    AiryDivergenceCalibration contract.
    """
    test = np.asarray(test_window, dtype=np.float64)
    length = len(test)
    if length < 8:
        raise ValueError("Test window must have at least 8 samples")
    if len(reference_history) < 2 * length:
        raise ValueError("Reference history must be at least twice the window length")
    if n_null < 1:
        raise ValueError("n_null must be positive")
    model = AiryNullModel(
        np.asarray(reference_history, dtype=np.float64),
        length,
        n_null=n_null,
        seed=seed,
        n_scales=n_scales,
        beta=beta,
        gamma=gamma,
        valid=valid,
        max_missing_fraction=max_missing_fraction,
        scale_grid=scale_grid,
    )
    observed = model.divergence(test)
    return AiryDivergenceCalibration(
        dataset_id=dataset_id,
        observed_js_divergence=round(float(observed), 10),
        null_median_js_divergence=round(float(np.median(model.null)), 10),
        p_value=round(model.p_value(test), 10),
        n_null=n_null,
        window_length=length,
        reference_length=len(reference_history),
        seed=seed,
        scale_grid=scale_grid,
    )
