"""G8.3: Change-point detection + entropy-based regime classification.

Implements pillars 2 and 3 of Adaptive Spectral Regime Detection:

**Pillar 2: CUSUM Change-Point Detection:**

Page's CUSUM (Cumulative Sum) control chart (Page, 1954) detects
shifts in the mean of a monitored process.  Applied to the spectral
divergence series from G8.2, it flags candidate regime transitions.  The
in-control average run length (ARL0) has a closed-form approximation only for
independent Gaussian residuals; for real series, compare change-point counts
with :func:`simulate_null_change_point_counts`:

    S⁺_t = max(0, S⁺_{t-1} + (x_t − μ₀ − k))   [upward shift]
    S⁻_t = max(0, S⁻_{t-1} + (μ₀ − k − x_t))   [downward shift]

Alarm fires when S⁺_t > h or S⁻_t > h.

``build_change_point_series`` applies this to AR(1)-prewhitened residuals
standardised on the reference quarter, so k and h are in standard-deviation
units.  Its reported in-control ARL₀ is the two-sided value, half of
Siegmund's one-sided approximation (exp(2kb) − 2kb − 1) / (2k²) with
b = h + 1.166: the expected number of observations between false alarms.

**Pillar 3: Entropy-Signature Regime Classification:**

Each segment between change points is characterised by its Rényi
α-spectrum: the curve H_α(X) for α ∈ (0, ∞) \\ {1}:

    H_α(X) = 1/(1−α) · log₂(∑ᵢ pᵢ^α)

The complexity index C = H₀.₅ / H₂.₀ captures the ratio of
rare-event sensitivity to tail dominance.

Segments are clustered via partition-around-medoids (PAM) in
divergence-metric space using the average silhouette width criterion
to select the optimal number of regimes.

All outputs are DARP-compliant frozen contracts.
"""

from __future__ import annotations

import hashlib
import math
from typing import TYPE_CHECKING, Literal

import numpy as np
from numpy.typing import NDArray
from scipy.signal import lfilter

from sovereign_ops.contracts import DatasetId
from sovereign_ops.g8_contracts import (
    ChangePoint,
    ChangePointSeries,
    CUSUMState,
    RegimeCentroid,
    RegimeClassificationResult,
    RegimeSegment,
    RegimeSignature,
    RegimeTransitionMatrix,
)

if TYPE_CHECKING:
    pass

# ── constants ─────────────────────────────────────────────────────

_DEFAULT_CUSUM_K = 0.5  # allowance / slack
_DEFAULT_CUSUM_H = 4.0  # decision interval
_MIN_SEGMENT_SIZE = 2  # minimum segment for entropy estimation
_REGIME_LABELS = ("nominal", "degraded", "anomalous", "transitional")


# ── 1. CUSUM change-point detection ──────────────────────────────


def cusum_detect(
    series: NDArray[np.float64],
    k: float = _DEFAULT_CUSUM_K,
    h: float = _DEFAULT_CUSUM_H,
    mu_0: float | None = None,
) -> tuple[list[CUSUMState], list[ChangePoint]]:
    """Two-sided CUSUM detection on a 1-D series.

    Parameters
    ----------
    series : array
        Monitored process (spectral divergence series).
    k : float
        Allowance / slack parameter.
    h : float
        Decision interval (alarm threshold).
    mu_0 : float or None
        In-control mean.  If None, estimated from the first
        quarter of the series.

    Returns
    -------
    states : list[CUSUMState]
        CUSUM state at each time step.
    change_points : list[ChangePoint]
        Detected alarm locations.
    """
    n = len(series)
    if n == 0:
        return [], []

    # Estimate in-control mean from calibration region
    if mu_0 is None:
        cal_end = max(1, n // 4)
        mu_0 = float(np.mean(series[:cal_end]))

    s_plus = 0.0
    s_minus = 0.0
    last_alarm = -1
    states: list[CUSUMState] = []
    change_points: list[ChangePoint] = []

    for t in range(n):
        x = float(series[t])
        s_plus = max(0.0, s_plus + (x - mu_0 - k))
        s_minus = max(0.0, s_minus + (mu_0 - k - x))

        alarm_p = s_plus > h
        alarm_m = s_minus > h

        states.append(
            CUSUMState(
                step=t,
                observation=x,
                cusum_plus=s_plus,
                cusum_minus=s_minus,
                alarm_plus=alarm_p,
                alarm_minus=alarm_m,
            )
        )

        if alarm_p or alarm_m:
            run_length = t - last_alarm if last_alarm >= 0 else t + 1
            sig = 1.0 - math.exp(-max(s_plus, s_minus) / h)  # heuristic confidence
            sig = max(0.0, min(1.0, sig))

            change_points.append(
                ChangePoint(
                    location=t,
                    direction="increase" if alarm_p else "decrease",
                    cusum_value=max(s_plus, s_minus),
                    threshold=h,
                    run_length=max(1, run_length),
                    significance=sig,
                )
            )
            last_alarm = t
            # Reset after alarm
            if alarm_p:
                s_plus = 0.0
            if alarm_m:
                s_minus = 0.0

    return states, change_points


def _reference_fit(
    x: NDArray[np.float64], cal_end: int
) -> tuple[float, float, float, NDArray[np.float64]]:
    """Mean, AR(1) coefficient, residual standard deviation and standardised
    residuals of the reference block ``x[:cal_end]``."""
    cal = x[:cal_end]
    mu = float(np.mean(cal)) if len(cal) else 0.0
    rho = 0.0
    if len(cal) >= 3 and float(np.var(cal)) > 0.0:
        cc = cal - mu
        rho = float(np.dot(cc[:-1], cc[1:]) / np.dot(cc, cc))
        rho = min(max(rho, 0.0), 0.95)
    resid = (cal[1:] - mu) - rho * (cal[:-1] - mu) if len(cal) >= 2 else np.zeros(1)
    # Standard deviation, not MAD: the CUSUM (k, h) are set for residuals of
    # unit variance, and MAD / 0.6745 understates the spread of heavy-tailed
    # divergence series, which inflates the alarm rate.
    sigma = float(np.std(resid, ddof=1)) if len(resid) > 1 else 1.0
    if not (np.isfinite(sigma) and sigma > 1e-12):
        sigma = 1.0
    return mu, rho, sigma, np.asarray(resid / sigma, dtype=np.float64)


def _reference_length(n: int, reference_fraction: float) -> int:
    if n < 2:
        return n
    return min(n, max(2, int(n * reference_fraction)))


def _warmup_length(k: float, h: float) -> int:
    """Samples used to re-anchor the level after an alarm.

    Twice the approximate run length to detect a shift of 2k standard
    deviations, (h + 1.166) / k, and at least 8 samples (21 for the default
    k = 0.5, h = 4).  A fixed length keeps the number of possible alarms
    proportional to the series length instead of capping it."""
    if k <= 0:
        return 8
    return max(8, round(2.0 * (h + 1.166) / k))


def _cusum_monitor(
    x: NDArray[np.float64],
    k: float,
    h: float,
    cal_end: int,
    mu: float,
    rho: float,
    sigma: float,
) -> tuple[list[tuple[int, Literal["increase", "decrease"], float]], int]:
    """Run the re-anchoring two-sided CUSUM from ``cal_end`` onwards.

    Returns the alarms ``(t, direction, statistic)`` and the number of
    samples actually monitored (samples in post-alarm warm-up blocks are not
    monitored)."""
    n = len(x)
    warmup = _warmup_length(k, h)
    s_plus = 0.0
    s_minus = 0.0
    alarms: list[tuple[int, Literal["increase", "decrease"], float]] = []
    monitored = 0
    t = max(cal_end, 1)
    while t < n:
        z = ((x[t] - mu) - rho * (x[t - 1] - mu)) / sigma
        monitored += 1
        s_plus = max(0.0, s_plus + z - k)
        s_minus = max(0.0, s_minus - z - k)
        if s_plus > h or s_minus > h:
            alarms.append((t, "increase" if s_plus > h else "decrease", max(s_plus, s_minus)))
            s_plus = 0.0
            s_minus = 0.0
            block = x[t + 1 : t + 1 + warmup]
            if len(block):
                mu = float(np.mean(block))
            t = t + 1 + warmup
            continue
        t += 1
    return alarms, monitored


def build_change_point_series(
    series: NDArray[np.float64],
    dataset_id: DatasetId,
    k: float = _DEFAULT_CUSUM_K,
    h: float = _DEFAULT_CUSUM_H,
    reference_fraction: float = 0.25,
) -> ChangePointSeries:
    """Two-sided CUSUM on AR(1)-prewhitened, standardised residuals.

    Parameters
    ----------
    series : array
        Divergence series (any scale), in time order.
    dataset_id : DatasetId
        Source dataset identifier.
    k, h : float
        CUSUM allowance and decision interval in standard-deviation units.
    reference_fraction : float
        Leading fraction of the series used as the in-control reference.

    Procedure
    ---------
    1. The leading ``reference_fraction`` of the series is the in-control
       reference.  Its mean, lag-1 autocorrelation rho (clipped to
       [0, 0.95]) and the standard deviation of its AR(1) residuals are estimated
       from that block only.
    2. Monitoring starts after the reference block; no change point is ever
       reported inside it.  Each monitored value is turned into a
       standardised residual ((x_t - mu) - rho (x_{t-1} - mu)) / sigma_r, so
       serial dependence does not inflate the alarm rate.
    3. After an alarm, the statistics are reset and the level mu is
       re-estimated from the next warm-up block (twice the approximate run
       length to detect a 2k shift, 21 samples for the defaults); those
       samples are not monitored.  One sustained shift therefore produces one
       change point, not an alarm at every later sample.

    The residual scale is the standard deviation of the reference residuals.
    For heavy-tailed or skewed input the in-control run length differs from
    the Gaussian ARL0; compare counts with
    :func:`simulate_null_change_point_counts`, which resamples the real
    residuals.

    Because of the warm-up blocks, ``length / ARL0`` overstates the number
    of false alarms expected under no change.  Use
    :func:`simulate_null_change_point_counts` for the expected count of this
    exact procedure.

    Releases up to 2.1.4 monitored the raw series with (k, h) meant for
    standardised data, which could never alarm on a series bounded by ln 2.
    """
    x = np.asarray(series, dtype=np.float64)
    n = len(x)
    cal_end = _reference_length(n, reference_fraction)
    mu, rho, sigma, _ = _reference_fit(x, cal_end)
    alarms, monitored = _cusum_monitor(x, k, h, cal_end, mu, rho, sigma)

    change_points: list[ChangePoint] = []
    last_alarm = cal_end - 1
    for t, direction, stat in alarms:
        change_points.append(
            ChangePoint(
                location=t,
                direction=direction,
                cusum_value=stat,
                threshold=h,
                run_length=max(1, t - last_alarm),
                significance=max(0.0, min(1.0, 1.0 - math.exp(-stat / h))),
            )
        )
        last_alarm = t

    # Two-sided in-control ARL: half of Siegmund's one-sided approximation
    # ARL0 = (exp(2kb) - 2kb - 1) / (2k^2), b = h + 1.166.
    if k > 0:
        b_s = h + 1.166
        exponent = min(2.0 * k * b_s, 700.0)
        arl_0 = 0.5 * (math.exp(exponent) - exponent - 1.0) / (2.0 * k * k)
    else:
        arl_0 = float("inf")
    arl_0 = min(arl_0, 1e10)

    sha = hashlib.sha256(x.tobytes()).hexdigest()

    return ChangePointSeries(
        dataset_id=dataset_id,
        change_points=tuple(change_points),
        n_detected=len(change_points),
        cusum_k=k,
        cusum_h=h,
        in_control_mean=float(np.mean(x[:cal_end])) if n > 0 else 0.0,
        in_control_std=sigma,
        average_run_length_0=arl_0,
        monitoring_sha256=sha,
        monitoring_start=int(cal_end),
        samples_monitored=int(monitored),
    )


def simulate_null_change_point_counts(
    series: NDArray[np.float64],
    k: float = _DEFAULT_CUSUM_K,
    h: float = _DEFAULT_CUSUM_H,
    reference_fraction: float = 0.25,
    n_sim: int = 200,
    seed: int = 0,
) -> NDArray[np.int64]:
    """Change-point counts of the exact :func:`build_change_point_series`
    procedure on series with no change.

    Each null series has the same length as ``series`` and follows the AR(1)
    model fitted to its reference block, with innovations resampled from the
    reference block's standardised residuals (so skewness and heavy tails of
    the real data are kept).  The whole procedure, including re-estimation
    from the simulated reference and the post-alarm warm-up, is rerun on
    each null series.

    Measured size (scripts/research/cusum_null_calibration.py, output in
    docs/method_checks/cusum_null_calibration.json): on simulated AR(1)
    series with no change, Gaussian or skewed lognormal innovations, rho in
    {0, 0.5, 0.9, 0.98} and lengths 150 and 1000, the Monte Carlo p-value
    (1 + #null >= observed) / (n + 1) rejected 0.7% to 7.3% of series at the
    5% level (150 replications per case, 150 null series each).  It is a
    parametric bootstrap: dependence beyond AR(1) is not reproduced.
    """
    x = np.asarray(series, dtype=np.float64)
    n = len(x)
    cal_end = _reference_length(n, reference_fraction)
    mu, rho, sigma, resid = _reference_fit(x, cal_end)
    resid = resid - float(np.mean(resid)) if len(resid) else np.zeros(1)
    if len(resid) == 0 or not np.any(resid):
        resid = np.array([-1.0, 1.0])
    rng = np.random.default_rng(seed)
    counts = np.zeros(n_sim, dtype=np.int64)
    for i in range(n_sim):
        e = sigma * rng.choice(resid, size=n, replace=True)
        y = mu + np.asarray(lfilter([1.0], [1.0, -rho], e), dtype=np.float64)
        m0, r0, s0, _ = _reference_fit(y, cal_end)
        alarms, _ = _cusum_monitor(y, k, h, cal_end, m0, r0, s0)
        counts[i] = len(alarms)
    return counts


# ── 2. Rényi entropy ─────────────────────────────────────────────


def renyi_entropy(probs: NDArray[np.float64], alpha: float) -> float:
    """Rényi entropy of order α.

    H_α(X) = 1/(1−α) · log₂(∑ᵢ pᵢ^α)

    Special cases:
    - α → 1: Shannon entropy (handled via limit)
    - α = 0: Hartley entropy (log₂ of support size)
    - α → ∞: min-entropy

    Parameters
    ----------
    probs : array
        Probability distribution (must sum to 1).
    alpha : float
        Order parameter (> 0, ≠ 1 for the general formula).

    Returns
    -------
    float
        Rényi entropy in bits.
    """
    p = np.maximum(probs, 1e-15)
    if abs(alpha - 1.0) < 1e-10:
        # Shannon entropy (limit case)
        return float(-np.sum(p * np.log2(p)))
    return float(np.log2(np.sum(p**alpha)) / (1.0 - alpha))


def compute_alpha_spectrum(
    probs: NDArray[np.float64],
    alphas: tuple[float, ...] = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0),
) -> tuple[tuple[float, float], ...]:
    """Compute the full Rényi α-spectrum.

    Returns (α, H_α) pairs characterising the distributional
    complexity at different sensitivity levels.
    """
    return tuple((a, renyi_entropy(probs, a)) for a in alphas)


def complexity_index(probs: NDArray[np.float64]) -> float:
    """Complexity index C = H₀.₅ / H₂.₀.

    Ratio of rare-event sensitivity (α=0.5 emphasises rare events)
    to tail dominance (α=2.0 emphasises frequent events).

    C > 1 implies heavy-tailed / diverse distribution.
    C ≈ 1 implies near-uniform.
    C < 1 is degenerate (not typical in practice).
    """
    h_half = renyi_entropy(probs, 0.5)
    h_two = renyi_entropy(probs, 2.0)
    if abs(h_two) < 1e-12:
        return 0.0
    return h_half / h_two


# ── 3. Regime signature construction ─────────────────────────────


def build_regime_signature(
    signal_segment: NDArray[np.float64],
    segment_start: int,
    segment_end: int,
    source_sha256: str,
    max_level: int = 3,
) -> RegimeSignature:
    """Build a Rényi α-spectrum signature for a signal segment.

    Computes the wavelet packet spectrum and then the full
    α-spectrum + complexity index.
    """
    from sovereign_ops.spectral_tracking import wavelet_packet_spectrum

    spectrum = wavelet_packet_spectrum(signal_segment, max_level=max_level)
    alpha_spec = compute_alpha_spectrum(spectrum)
    shannon = renyi_entropy(spectrum, 1.0)
    ci = complexity_index(spectrum)

    return RegimeSignature(
        segment_start=segment_start,
        segment_end=segment_end,
        n_points=len(signal_segment),
        alpha_entropies=alpha_spec,
        shannon_entropy=shannon,
        complexity_index=ci,
        source_sha256=source_sha256,
    )


# ── 4. PAM clustering ────────────────────────────────────────────


def _signature_distance(s1: RegimeSignature, s2: RegimeSignature) -> float:
    """Euclidean distance in α-entropy space between two signatures."""
    e1 = np.array([h for _, h in s1.alpha_entropies])
    e2 = np.array([h for _, h in s2.alpha_entropies])
    return float(np.sqrt(np.sum((e1 - e2) ** 2)))


def _pam_cluster(
    signatures: list[RegimeSignature],
    k: int,
) -> tuple[list[int], list[int], float]:
    """Partition Around Medoids (PAM) clustering.

    PAM for small n (Kaufman and Rousseeuw, 1990):
    1. BUILD (simplified): start from the first point and add the point
       farthest from the current medoids until k are chosen.
    2. SWAP: evaluate every (medoid, non-medoid) exchange by the total
       dissimilarity of all points to their nearest medoid, apply the best
       improving exchange, and repeat until none improves.  This reaches a
       local optimum of the PAM objective, not necessarily the global one.

    Returns
    -------
    assignments : list[int]
        Cluster assignment for each signature.
    medoid_indices : list[int]
        Indices of the medoid signatures.
    silhouette : float
        Average silhouette width.
    """
    n = len(signatures)
    if n <= k:
        return list(range(n)), list(range(n)), 0.0

    # Distance matrix
    dist = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d = _signature_distance(signatures[i], signatures[j])
            dist[i, j] = d
            dist[j, i] = d

    # Initialise: pick the first point, then greedily pick farthest
    medoids = [0]
    for _ in range(1, k):
        min_dists = dist[:, medoids].min(axis=1)
        next_m = int(np.argmax(min_dists))
        if next_m not in medoids:
            medoids.append(next_m)
        else:
            # Fallback: pick any unselected point
            for idx in range(n):
                if idx not in medoids:
                    medoids.append(idx)
                    break

    # PAM SWAP phase (Kaufman and Rousseeuw, 1990): evaluate every
    # (medoid, non-medoid) exchange by the total cost of the whole
    # configuration (each point to its nearest medoid) and apply the best
    # improving exchange, until none improves.
    def total_cost(meds: list[int]) -> float:
        return float(dist[:, meds].min(axis=1).sum())

    best_total = total_cost(medoids)
    for _iteration in range(100):
        best_swap: tuple[int, int] | None = None
        for mi in range(k):
            for candidate in range(n):
                if candidate in medoids:
                    continue
                trial = list(medoids)
                trial[mi] = candidate
                cost = total_cost(trial)
                if cost < best_total - 1e-12:
                    best_total = cost
                    best_swap = (mi, candidate)
        if best_swap is None:
            break
        medoids[best_swap[0]] = best_swap[1]

    # Final assignment
    assignments = [int(np.argmin([dist[i, m] for m in medoids])) for i in range(n)]

    # Silhouette
    silhouette = _compute_silhouette(dist, assignments, k)

    return assignments, medoids, silhouette


def _compute_silhouette(
    dist: NDArray[np.float64],
    assignments: list[int],
    k: int,
) -> float:
    """Average silhouette width."""
    n = len(assignments)
    if k <= 1 or n <= 1:
        return 0.0

    sils: list[float] = []
    for i in range(n):
        ci = assignments[i]
        # a(i) = mean distance to same-cluster points
        same = [j for j in range(n) if assignments[j] == ci and j != i]
        if not same:
            sils.append(0.0)
            continue
        a_i = float(np.mean([dist[i, j] for j in same]))

        # b(i) = min mean distance to other clusters
        b_i = float("inf")
        for ck in range(k):
            if ck == ci:
                continue
            others = [j for j in range(n) if assignments[j] == ck]
            if others:
                mean_d = float(np.mean([dist[i, j] for j in others]))
                b_i = min(b_i, mean_d)

        if b_i == float("inf"):
            sils.append(0.0)
        else:
            sils.append((b_i - a_i) / max(a_i, b_i, 1e-12))

    return float(np.mean(sils))


# ── 5. Full regime classification ────────────────────────────────


def _assign_regime_label(
    centroid_complexity: float,
    all_complexities: list[float],
) -> str:
    """Assign a regime label from the rank of the centroid's complexity.

    With frac = rank / (number of centroids - 1):
    nominal:       frac <= 0.25 (least complex)
    degraded:      0.25 < frac <= 0.50
    anomalous:     0.50 < frac <= 0.75
    transitional:  frac > 0.75 (most complex)
    The labels are names for complexity bands, not validated states.
    """
    if not all_complexities:
        return "nominal"
    sorted_c = sorted(all_complexities)
    rank = sorted_c.index(centroid_complexity) if centroid_complexity in sorted_c else 0
    frac = rank / max(len(sorted_c) - 1, 1)
    if frac <= 0.25:
        return "nominal"
    elif frac <= 0.50:
        return "degraded"
    elif frac <= 0.75:
        return "anomalous"
    else:
        return "transitional"


def classify_regimes(
    signal: NDArray[np.float64],
    change_point_locations: list[int],
    dataset_id: DatasetId,
    source_sha256: str,
    max_regimes: int = 4,
    max_level: int = 3,
) -> RegimeClassificationResult:
    """Full regime classification pipeline.

    1. Segments the signal at change-point locations.
    2. Builds a Rényi α-spectrum signature per segment.
    3. Clusters segments via PAM.
    4. Builds the transition matrix.

    Parameters
    ----------
    signal : array
        Original time-series.
    change_point_locations : list[int]
        Change-point indices from CUSUM detection.
    dataset_id : DatasetId
        Source dataset identifier.
    source_sha256 : str
        SHA-256 of the source data.
    max_regimes : int
        Maximum number of regimes to consider.
    max_level : int
        Wavelet decomposition depth.

    Returns
    -------
    RegimeClassificationResult
        Complete DARP-compliant regime classification.
    """
    n = len(signal)

    # Build segment boundaries
    boundaries = sorted(set([0] + change_point_locations + [n]))
    segments_raw: list[tuple[int, int]] = []
    for i in range(len(boundaries) - 1):
        s, e = boundaries[i], boundaries[i + 1]
        if e - s >= _MIN_SEGMENT_SIZE:
            segments_raw.append((s, e))

    if not segments_raw:
        segments_raw = [(0, n)]

    # Build signatures
    signatures: list[RegimeSignature] = []
    for s, e in segments_raw:
        sig = build_regime_signature(signal[s:e], s, e, source_sha256, max_level=max_level)
        signatures.append(sig)

    # Find optimal k via silhouette
    best_k = 1
    best_sil = -1.0
    best_assignments: list[int] = [0] * len(signatures)
    best_medoids: list[int] = [0]

    for k in range(1, min(max_regimes + 1, len(signatures) + 1)):
        assignments, medoids, sil = _pam_cluster(signatures, k)
        if k == 1:
            best_assignments = assignments
            best_medoids = medoids
            best_sil = 0.0
        elif sil > best_sil:
            best_k = k
            best_sil = sil
            best_assignments = assignments
            best_medoids = medoids

    # Build centroids and assign labels
    complexities = [signatures[m].complexity_index for m in best_medoids]
    centroids: list[RegimeCentroid] = []
    for ci, mi in enumerate(best_medoids):
        label = _assign_regime_label(signatures[mi].complexity_index, complexities)
        members = [j for j, a in enumerate(best_assignments) if a == ci]
        intra_div = (
            float(np.mean([_signature_distance(signatures[j], signatures[mi]) for j in members]))
            if members
            else 0.0
        )

        centroids.append(
            RegimeCentroid(
                regime_id=ci,
                regime_label=label,  # type: ignore[arg-type]
                centroid_entropies=signatures[mi].alpha_entropies,
                centroid_complexity=signatures[mi].complexity_index,
                n_members=len(members),
                intra_cluster_divergence=intra_div,
            )
        )

    # Build regime segments
    regime_segments: list[RegimeSegment] = []
    for sig, cluster_id in zip(signatures, best_assignments, strict=True):
        centroid = centroids[cluster_id]
        dist_to_c = _signature_distance(sig, signatures[best_medoids[cluster_id]])

        regime_segments.append(
            RegimeSegment(
                segment_start=sig.segment_start,
                segment_end=sig.segment_end,
                regime_id=centroid.regime_id,
                regime_label=centroid.regime_label,
                distance_to_centroid=dist_to_c,
                signature=sig,
            )
        )

    # Transition matrix
    transition_matrix = _build_transition_matrix(
        [rs.regime_id for rs in regime_segments],
        best_k,
        dataset_id,
    )

    cls_sha = hashlib.sha256("|".join(s.source_sha256 for s in signatures).encode()).hexdigest()

    return RegimeClassificationResult(
        dataset_id=dataset_id,
        segments=tuple(regime_segments),
        centroids=tuple(centroids),
        transition_matrix=transition_matrix,
        n_regimes=best_k,
        silhouette_score=best_sil,
        n_total_points=n,
        classification_sha256=cls_sha,
    )


def _build_transition_matrix(
    regime_sequence: list[int],
    n_regimes: int,
    dataset_id: DatasetId,
) -> RegimeTransitionMatrix:
    """Build empirical transition probability matrix."""
    counts = [[0] * n_regimes for _ in range(n_regimes)]
    n_transitions = 0
    for i in range(len(regime_sequence) - 1):
        fr, to = regime_sequence[i], regime_sequence[i + 1]
        if 0 <= fr < n_regimes and 0 <= to < n_regimes:
            counts[fr][to] += 1
            n_transitions += 1

    # Normalise to probabilities (row-stochastic)
    probs = []
    for row in counts:
        total = sum(row)
        if total > 0:
            probs.append(tuple(c / total for c in row))
        else:
            # Uniform if no transitions observed from this state
            probs.append(tuple(1.0 / n_regimes for _ in row))

    # Stationary distribution via eigenvalue
    p_matrix = np.array(probs)
    try:
        eigenvalues, eigenvectors = np.linalg.eig(p_matrix.T)
        # Find eigenvalue closest to 1
        idx_1 = int(np.argmin(np.abs(eigenvalues - 1.0)))
        pi = np.real(eigenvectors[:, idx_1])
        pi = np.abs(pi) / np.abs(pi).sum()
        stat_dist = tuple(float(x) for x in pi)
    except np.linalg.LinAlgError:
        stat_dist = tuple(1.0 / n_regimes for _ in range(n_regimes))

    # Stationarity index: 1 − |λ₂|/|λ₁|
    try:
        evals = sorted(np.abs(eigenvalues), reverse=True)
        if len(evals) >= 2 and evals[0] > 1e-12:
            stat_idx = 1.0 - evals[1] / evals[0]
        else:
            stat_idx = 1.0
    except Exception:
        stat_idx = 0.5

    return RegimeTransitionMatrix(
        dataset_id=dataset_id,
        n_regimes=n_regimes,
        transition_counts=tuple(tuple(row) for row in counts),
        transition_probabilities=tuple(probs),
        stationary_distribution=stat_dist,
        stationarity_index=max(0.0, min(1.0, stat_idx)),
        n_transitions=n_transitions,
    )
