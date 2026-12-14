"""DARP validation on real data only: ESA Mission 1, EDP SCADA, US Treasury + NBER.

This script replaces the cross-sector scripts that used generated signals.
It reads only the files written by ``prepare_real_data.py`` and checks each
one against ``MANIFEST.json`` before use.  Every number reported in the
results file comes from this run; nothing is typed by hand.

Protocol (identical for every asset unless stated)
--------------------------------------------------
1. Series at a fixed cadence with gaps kept as NaN
   (ESA, EDP: 10-minute bins; Treasury: trading days).
2. Detector score (a transparent, causal baseline that DARP governs):
   robust z-score of each value against the median and MAD of the trailing
   window W (ESA, EDP: 144 bins = 1 day; Treasury: 252 days).
   Treasury signal: log of the 21-day realised volatility of daily changes
   in the 10-year par yield (percentage points; changes rather than log
   returns because yields approach zero), fixed before the Treasury data
   were analysed and mirroring the earlier NASDAQ signal.  Release 2.2.0
   adds the same signal for the 2-year and 5-year yields and the 10-year
   minus 2-year spread (added after the 10-year results were seen; all four
   share the same NBER recessions).
3. Non-overlapping decision windows (ESA, EDP: 144 bins = 1 day;
   Treasury: 63 trading days).  Window score = maximum point score.
4. Chronological split: the first 30% of each asset's time span calibrates,
   the remaining 70% is the test period.
5. Labels: a window is positive if it contains any ESA ``Anomaly`` point;
   otherwise a window that contains any ``Rare Event`` or ``Communication
   Gap`` point is excluded from calibration and evaluation.  EDP: the 7
   days up to each logged failure are positive.
   Treasury: NBER recession months (month after each peak through the
   trough month) are positive.
6. Conformal threshold q: finite-sample (1 - epsilon) quantile of the
   calibration windows that are nominal, epsilon = 0.05.
7. Spectral evidence: Airy (GMW beta = gamma = 3) divergence of each window
   from the nominal calibration fingerprint, as a Monte Carlo p-value
   against 199 nominal calibration windows (AiryNullModel).  The reference
   fingerprint and the null windows use only calibration stretches with at
   most 20% gap-filled samples, the rule applied to scored test windows.
8. Governance outcome per test window:
     BLOCK_DATA_INTEGRITY            more than 50% of the window missing
     ABSTAIN_INSUFFICIENT_EVIDENCE   20-50% missing
     SUPPORTED_ALERT                 fused p <= 0.01: the Cauchy combination
                                     of the detector's conformal p-value and
                                     the spectral p-value (release 2.2.0;
                                     earlier: score > q and spectral p <= 0.05)
     ABSTAIN_INSUFFICIENT_EVIDENCE   otherwise, if the window median lies
                                     outside the 0.5-99.5 percentile range of
                                     the medians of nominal calibration
                                     windows (operating point never
                                     calibrated); strong fused evidence is
                                     escalated even there
     INVESTIGATE                     score > q or spectral p <= 0.05
     NO_ALERT                        neither (a label of this script; the
                                     DecisionEnvelope contract has no
                                     no-alert outcome)
   This per-window rule is implemented here.  The package's
   decision_engine.make_decision is not used: it decides for a whole dataset
   from labelled evaluation metrics, which a deployment does not have.
9. Threshold portability (no method, only an out-of-sample measurement):
   the false-alarm rate that each asset's threshold produces on every other
   asset's nominal test windows.

Known limitations (stated, not hidden)
--------------------------------------
* Calibration is label-cleaned with the ground-truth labels: calibration
  windows that contain any anomalous or excluded point are dropped (so the
  conformal threshold and the operating-range band come from nominal
  windows only), and anomalous and excluded points are masked in the Airy
  history.  A
  deployment has no such labels.  A label-free calibration would include
  anomalies, which usually raises the threshold
  (fewer false alarms and fewer detections) and contaminates the Airy
  reference, so these results are not those of a label-free deployment.
* EDP: the F99 view leaves about half of the 10-minute bins empty, many
  logged failures (hydraulic, transformer, gearbox) are unrelated to the
  generator-bearing signal, and each turbine has few failures.
* Treasury: one 63-day window per quarter gives few windows and four
  recessions (1990-91 falls in the calibration period).
* AUC intervals use the Hanley-McNeil (1982) standard error, which treats
  windows as independent.  Anomalous windows cluster in events (for ESA,
  66 to 68 windows come from 37 to 39 events), so the true intervals are
  wider than shown.
* ASRD change-point counts are reported next to the count the same CUSUM
  procedure produces on series with no change (AR(1) null fitted to the
  reference block, innovations resampled from its residuals, 500 series),
  with the null's 95% range and a Monte Carlo p-value.  Counts inside that
  range carry no evidence of regime change.
* EDP timestamps: duplicate SCADA timestamps with conflicting values are set
  to missing; exact duplicates are kept once (see prepare_real_data.py).

Usage
-----
uv run python scripts/research/run_darp_real_validation.py --derived data/derived
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from sovereign_ops import __version__  # noqa: E402
from sovereign_ops.contracts import DatasetId  # noqa: E402
from sovereign_ops.g8_contracts import ChangePointSeries  # noqa: E402
from sovereign_ops.regime_classifier import (  # noqa: E402
    build_change_point_series,
    simulate_null_change_point_counts,
)
from sovereign_ops.spectral import (  # noqa: E402
    AiryNullModel,
    build_energy_spectrum,
)

EPSILON = 0.05
DELTA = 0.05
SPECTRAL_ALPHA = 0.05
# Escalation level of the fused evidence, fixed before the rule was evaluated.
FUSED_ALPHA = 0.01
# Missing-data limits of the decision rule.
BLOCK_MISSING = 0.5
ABSTAIN_MISSING = 0.2
CAL_FRACTION = 0.30
N_NULL = 199
SEED = 20261213

ESA_CHANNELS = ("channel_41", "channel_42", "channel_43", "channel_44", "channel_45", "channel_46")
EDP_TURBINES = ("T01", "T06", "T07", "T11")


# ── data ────────────────────────────────────────────────────────────────


@dataclass
class Asset:
    dataset_id: DatasetId
    name: str
    times: list[datetime]
    values: NDArray[np.float64]
    label: NDArray[np.int8]  # 1 anomalous, 0 nominal, -1 excluded
    event_ids: NDArray[np.int64]  # event index per point, -1 if none
    n_events: int
    trailing: int
    window: int
    notes: dict[str, object] = field(default_factory=dict)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def checked(path: Path, manifest: dict[str, str], key: str) -> Path:
    if sha256_file(path) != manifest[key]:
        raise SystemExit(f"{key} does not match MANIFEST.json")
    return path


def read_series(path: Path) -> tuple[list[datetime], NDArray[np.float64]]:
    times: list[datetime] = []
    vals: list[float] = []
    with path.open(encoding="utf-8") as fh:
        reader = csv.reader(fh)
        next(reader)
        for ts, v in reader:
            times.append(datetime.fromisoformat(ts))
            vals.append(float(v) if v else math.nan)
    return times, np.asarray(vals, dtype=np.float64)


def mark_intervals(
    times: list[datetime],
    intervals: list[tuple[datetime, datetime, int, int]],
    bin_seconds: float = 600.0,
) -> tuple[NDArray[np.int8], NDArray[np.int64]]:
    """Label every bin [t, t + bin) that overlaps an interval [start, end].

    intervals: (start, end, value, event_id); later intervals do not erase
    anomalies.  Timestamps are bin starts (10-minute means)."""
    t = np.array([x.timestamp() for x in times])
    label = np.zeros(len(times), dtype=np.int8)
    events = np.full(len(times), -1, dtype=np.int64)
    for start, end, value, eid in intervals:
        lo = int(np.searchsorted(t, start.timestamp() - bin_seconds, side="right"))
        hi = int(np.searchsorted(t, end.timestamp(), side="right"))
        if hi <= lo:
            continue
        if value == 1:
            label[lo:hi] = 1
            events[lo:hi] = eid
        else:
            seg = label[lo:hi]
            seg[seg == 0] = -1
    return label, events


def load_esa(derived: Path, manifest: dict[str, str]) -> list[Asset]:
    rows = list(
        csv.DictReader(checked(derived / "esa" / "labels.csv", manifest, "esa/labels.csv").open())
    )
    assets = []
    for ch in ESA_CHANNELS:
        times, vals = read_series(checked(derived / "esa" / f"{ch}.csv", manifest, f"esa/{ch}.csv"))
        intervals = []
        ids: dict[str, int] = {}
        for r in rows:
            if r["channel"] != ch:
                continue
            start = datetime.fromisoformat(r["start"].replace("Z", "")).replace(tzinfo=None)
            end = datetime.fromisoformat(r["end"].replace("Z", "")).replace(tzinfo=None)
            if r["category"] == "Anomaly":
                eid = ids.setdefault(r["id"], len(ids))
                intervals.append((start, end, 1, eid))
            else:
                intervals.append((start, end, -1, -1))
        # anomalies applied last so exclusions never mask them
        intervals.sort(key=lambda x: x[2])
        label, events = mark_intervals(times, intervals)
        assets.append(Asset("ESA-AD-v2", ch, times, vals, label, events, len(ids), 144, 144))
    return assets


def load_edp(derived: Path, manifest: dict[str, str]) -> list[Asset]:
    rows = list(
        csv.DictReader(
            checked(derived / "edp" / "failures.csv", manifest, "edp/failures.csv").open()
        )
    )
    assets = []
    for t in EDP_TURBINES:
        times, vals = read_series(checked(derived / "edp" / f"{t}.csv", manifest, f"edp/{t}.csv"))
        intervals = []
        n = 0
        for r in rows:
            if r["turbine"] != t:
                continue
            end = datetime.fromisoformat(r["timestamp"])
            intervals.append((end - timedelta(days=7), end, 1, n))
            n += 1
        label, events = mark_intervals(times, intervals)
        assets.append(Asset("EDP-SCADA-v2", t, times, vals, label, events, n, 144, 144))
    return assets


TREASURY_SERIES: dict[str, tuple[str, str]] = {
    # asset name: (series, description)
    "10Y_PAR_YIELD": ("yield_10y", "the 10-year Treasury par yield"),
    "2Y_PAR_YIELD": ("yield_2y", "the 2-year Treasury par yield"),
    "5Y_PAR_YIELD": ("yield_5y", "the 5-year Treasury par yield"),
    "10Y_2Y_SPREAD": ("spread_10y_2y", "the 10-year minus 2-year par-yield spread"),
}


def load_treasury(derived: Path, manifest: dict[str, str], name: str = "10Y_PAR_YIELD") -> Asset:
    """One Treasury asset: log 21-day realised volatility of daily changes."""
    column, description = TREASURY_SERIES[name]
    path = checked(derived / "treasury" / "daily.csv", manifest, "treasury/daily.csv")
    rows = list(csv.DictReader(path.open()))
    times = [datetime.fromisoformat(r["date"]) for r in rows]
    if column == "spread_10y_2y":
        y = np.array([float(r["yield_10y"]) - float(r["yield_2y"]) for r in rows])
    else:
        y = np.array([float(r[column]) for r in rows])
    rec = np.array([int(r["nber_recession"]) for r in rows])
    change = np.diff(y, prepend=np.nan)  # percentage points; yields can be near zero
    rv = np.full(len(y), np.nan)
    for i in range(21, len(y)):
        rv[i] = math.sqrt(252.0) * float(np.std(change[i - 20 : i + 1], ddof=1))
    signal = np.where(rv > 0, np.log(np.where(rv > 0, rv, 1.0)), np.nan)
    label = rec.astype(np.int8)
    events = np.full(len(rec), -1, dtype=np.int64)
    eid = -1
    for i in range(len(rec)):
        if rec[i] == 1:
            if i == 0 or rec[i - 1] == 0:
                eid += 1
            events[i] = eid
    asset = Asset("UST-NBER-v1", name, times, signal, label, events, eid + 1, 252, 63)
    asset.notes = {
        "signal": f"log 21-day realised volatility of daily changes in {description}",
        "labels": "NBER recession months (month after peak through trough month)",
    }
    return asset


def load_treasury_all(derived: Path, manifest: dict[str, str]) -> list[Asset]:
    """The 10-year series (primary) followed by the 2-year, 5-year and spread series.

    All four share the same three NBER recessions, so they are not independent
    confirmations of one another.
    """
    return [load_treasury(derived, manifest, name) for name in TREASURY_SERIES]


# ── scoring ─────────────────────────────────────────────────────────────


def robust_z(
    x: NDArray[np.float64], w: int, floor_reference: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Causal robust z-score against the trailing window (NaN when undefined).

    The scale floor (guarding against a zero MAD) is set from
    ``floor_reference``, the calibration part of the series, so no test-period
    value influences any score.
    """
    out = np.full(len(x), np.nan)
    from numpy.lib.stride_tricks import sliding_window_view

    if len(x) <= w:
        return out
    win = sliding_window_view(x[:-1], w)  # windows ending at t-1
    med = np.nanmedian(win, axis=1)
    mad = np.nanmedian(np.abs(win - med[:, None]), axis=1)
    finite_frac = np.mean(np.isfinite(win), axis=1)
    scale = 1.4826 * mad
    floor = 1e-6 * max(float(np.nanstd(floor_reference)), 1e-12)
    z = np.abs(x[w:] - med) / np.maximum(scale, floor)
    z[finite_frac < 0.5] = np.nan
    out[w:] = z
    return out


def calibration_end_sample(asset: Asset) -> int:
    """First sample after the calibration windows."""
    n_win = len(asset.values) // asset.window
    return int(CAL_FRACTION * n_win) * asset.window


def asset_scores(asset: Asset) -> NDArray[np.float64]:
    """Detector scores for an asset, with the scale floor from calibration data."""
    cal_end = calibration_end_sample(asset)
    return robust_z(asset.values, asset.trailing, asset.values[:cal_end])


def detector_p_value(cal_sorted: NDArray[np.float64], score: float) -> float:
    """Conformal p-value of a window score against nominal calibration scores.

    (1 + #{calibration scores >= score}) / (n + 1); 1 for an undefined score.
    """
    if not math.isfinite(score):
        return 1.0
    n_ge = len(cal_sorted) - int(np.searchsorted(cal_sorted, score, side="left"))
    return (1.0 + n_ge) / (len(cal_sorted) + 1.0)


def cauchy_combination(p_values: list[float]) -> float:
    """Equal-weight Cauchy combination of p-values (Liu and Xie, 2020).

    T = mean(tan((1/2 - p_i) pi)), combined p = 1/2 - arctan(T) / pi.  Its
    tail is close to standard Cauchy under arbitrary dependence when the
    level is small; at alpha = 0.01 it is an approximation, so the realised
    false-alarm rate is measured and reported.
    """
    p = np.clip(np.asarray(p_values, dtype=np.float64), 1e-15, 1.0 - 1e-15)
    t = float(np.mean(np.tan((0.5 - p) * np.pi)))
    return float(min(1.0, max(1e-15, 0.5 - math.atan(t) / math.pi)))


def conformal_quantile(scores: NDArray[np.float64], eps: float) -> float:
    s = np.sort(scores[np.isfinite(scores)])
    n = len(s)
    k = math.ceil((1 - eps) * (n + 1) - 1e-9)
    return math.inf if k > n else float(s[k - 1])


def interpolate(x: NDArray[np.float64]) -> NDArray[np.float64]:
    y = x.copy()
    bad = ~np.isfinite(y)
    if bad.all():
        return np.zeros_like(y)
    idx = np.arange(len(y))
    y[bad] = np.interp(idx[bad], idx[~bad], y[~bad])
    return y


def auc(pos: NDArray[np.float64], neg: NDArray[np.float64]) -> float | None:
    if len(pos) == 0 or len(neg) == 0:
        return None
    return float(mannwhitneyu(pos, neg).statistic / (len(pos) * len(neg)))


def auc_ci(value: float | None, n_pos: int, n_neg: int) -> list[float] | None:
    """95% interval from the Hanley-McNeil (1982) standard error."""
    if value is None or n_pos == 0 or n_neg == 0:
        return None
    q1 = value / (2.0 - value)
    q2 = 2.0 * value * value / (1.0 + value)
    var = (
        value * (1.0 - value)
        + (n_pos - 1) * (q1 - value * value)
        + (n_neg - 1) * (q2 - value * value)
    ) / (n_pos * n_neg)
    half = 1.96 * math.sqrt(max(var, 0.0))
    return [max(0.0, value - half), min(1.0, value + half)]


def rate(num: int, den: int) -> float | None:
    return None if den == 0 else num / den


@dataclass
class Windows:
    start: NDArray[np.int64]
    score: NDArray[np.float64]
    missing: NDArray[np.float64]
    median: NDArray[np.float64]
    label: NDArray[np.int8]  # 1 any anomaly, 0 nominal, -1 any excluded point
    events: list[set[int]]


def make_windows(asset: Asset, scores: NDArray[np.float64]) -> Windows:
    w = asset.window
    n = len(asset.values) // w
    starts = np.arange(n) * w
    sc, miss, med, lab, ev = [], [], [], [], []
    for s in starts:
        v = asset.values[s : s + w]
        z = scores[s : s + w]
        lb = asset.label[s : s + w]
        sc.append(float(np.nanmax(z)) if np.isfinite(z).any() else math.nan)
        miss.append(float(np.mean(~np.isfinite(v))))
        med.append(float(np.nanmedian(v)) if np.isfinite(v).any() else math.nan)
        if (lb == 1).any():
            lab.append(1)
        elif (lb == -1).any():
            # any excluded point (ESA Rare Event / Communication Gap) removes
            # the window from calibration and evaluation
            lab.append(-1)
        else:
            lab.append(0)
        e = asset.event_ids[s : s + w]
        ev.append({int(x) for x in e[e >= 0]})
    return Windows(
        starts,
        np.array(sc),
        np.array(miss),
        np.array(med),
        np.array(lab, dtype=np.int8),
        ev,
    )


def evaluate_asset(asset: Asset) -> tuple[dict[str, object], dict[str, object]]:
    scores = asset_scores(asset)
    win = make_windows(asset, scores)
    n_win = len(win.start)
    n_cal = int(CAL_FRACTION * n_win)
    cal = np.arange(n_win) < n_cal
    test = ~cal

    cal_nominal = cal & (win.label == 0) & np.isfinite(win.score) & (win.missing <= ABSTAIN_MISSING)
    q = conformal_quantile(win.score[cal_nominal], EPSILON)

    # Spectral null model on calibration nominal history
    cal_end = int(win.start[n_cal - 1] + asset.window) if n_cal > 0 else 0
    hist_mask = np.zeros(len(asset.values), dtype=bool)
    hist_mask[:cal_end] = True
    hist_mask &= asset.label == 0
    observed = (hist_mask & np.isfinite(asset.values))[:cal_end]
    history = interpolate(np.where(observed, asset.values[:cal_end], np.nan))
    # Reference blocks and null windows obey the same <= 20% gap-filled rule
    # as the test windows that receive a p-value.
    model = AiryNullModel(
        history,
        asset.window,
        n_null=N_NULL,
        seed=SEED,
        valid=observed,
        max_missing_fraction=ABSTAIN_MISSING,
    )

    # Haar reference: average energy of nominal calibration windows
    def haar_energy(x: NDArray[np.float64]) -> NDArray[np.float64]:
        spec = build_energy_spectrum(
            x - float(np.mean(x)), dataset_id=asset.dataset_id, source_sha256="0" * 64, depth=4
        )
        e = np.array([node.energy for node in spec.nodes], dtype=np.float64)
        return e / max(float(e.sum()), 1e-15)

    def js(p: NDArray[np.float64], r: NDArray[np.float64]) -> float:
        p = np.maximum(p, 1e-15)
        r = np.maximum(r, 1e-15)
        m = 0.5 * (p + r)
        return float(0.5 * np.sum(p * np.log(p / m)) + 0.5 * np.sum(r * np.log(r / m)))

    # Same reference blocks as the Airy fingerprint (identical sample ranges).
    haar_ref = np.mean(
        [haar_energy(history[st : st + asset.window]) for st in model.reference_starts], axis=0
    )
    lo_band, hi_band = np.nanpercentile(win.median[cal_nominal], [0.5, 99.5])

    outcomes: list[str] = []
    pvals = np.full(n_win, np.nan)
    fused = np.full(n_win, np.nan)
    cal_sorted = np.sort(win.score[cal_nominal])
    airy_div = np.full(n_win, np.nan)
    haar_div = np.full(n_win, np.nan)
    for i in range(n_win):
        if not test[i]:
            continue
        seg = asset.values[win.start[i] : win.start[i] + asset.window]
        if win.missing[i] > BLOCK_MISSING:
            outcomes.append("BLOCK_DATA_INTEGRITY")
            continue
        x = interpolate(seg)
        if win.missing[i] <= ABSTAIN_MISSING:
            airy_div[i] = model.divergence(x)
            pvals[i] = model.p_value(x)
            haar_div[i] = js(haar_energy(x), haar_ref)
        if win.missing[i] > ABSTAIN_MISSING:
            outcomes.append("ABSTAIN_INSUFFICIENT_EVIDENCE")
            continue
        p_det = detector_p_value(cal_sorted, float(win.score[i]))
        fused[i] = cauchy_combination([p_det, float(pvals[i])])
        det = bool(win.score[i] > q)
        spec = bool(pvals[i] <= SPECTRAL_ALPHA)
        if fused[i] <= FUSED_ALPHA:
            outcomes.append("SUPPORTED_ALERT")
        elif not (lo_band <= win.median[i] <= hi_band):
            outcomes.append("ABSTAIN_INSUFFICIENT_EVIDENCE")
        else:
            outcomes.append("INVESTIGATE" if det or spec else "NO_ALERT")

    t_idx = np.flatnonzero(test)
    out = np.array(outcomes)
    lab = win.label[t_idx]
    evaluable = lab >= 0

    def confusion(alarm: NDArray[np.bool_], mask: NDArray[np.bool_]) -> dict[str, object]:
        pos = (lab == 1) & mask
        neg = (lab == 0) & mask
        tp = int(np.sum(alarm & pos))
        fp = int(np.sum(alarm & neg))
        return {
            "alarms": int(np.sum(alarm & mask)),
            "precision": rate(tp, tp + fp),
            "window_recall": rate(tp, int(pos.sum())),
            "false_alarm_rate": rate(fp, int(neg.sum())),
        }

    # All three rows are scored on the same windows: every labelled test
    # window.  A window without a finite score, or one that DARP abstains on
    # or blocks, counts as "no alert".
    raw_alarm = np.nan_to_num(win.score[t_idx], nan=-np.inf) > q
    raw_mask = evaluable
    supported = out == "SUPPORTED_ALERT"
    flagged = np.isin(out, ["SUPPORTED_ALERT", "INVESTIGATE"])
    # Evaluation-only reference (uses test labels): the detector alone with
    # its threshold moved so that it makes as many false alarms on the nominal
    # test windows as the supported-alert rule; the detector's best possible
    # recall at the rule's false-alarm rate.
    test_scores = np.nan_to_num(win.score[t_idx], nan=-np.inf)
    n_fp = int(np.sum(supported & evaluable & (lab == 0)))
    neg_scores = np.sort(test_scores[evaluable & (lab == 0)])[::-1]
    matched_thr = neg_scores[n_fp] if n_fp < len(neg_scores) else -np.inf
    matched_alarm = test_scores > matched_thr

    def event_recall(alarm: NDArray[np.bool_]) -> float | None:
        if asset.n_events == 0:
            return None
        caught: set[int] = set()
        test_events: set[int] = set()
        for j, i in enumerate(t_idx):
            test_events |= win.events[i]
            if alarm[j]:
                caught |= win.events[i]
        return rate(len(caught), len(test_events)) if test_events else None

    pos_ok = (lab == 1) & np.isfinite(airy_div[t_idx]) & np.isfinite(haar_div[t_idx])
    neg_ok = (lab == 0) & np.isfinite(airy_div[t_idx]) & np.isfinite(haar_div[t_idx])

    test_div = airy_div[t_idx]
    test_div = test_div[np.isfinite(test_div)]
    cps = (
        build_change_point_series(test_div, dataset_id=asset.dataset_id)
        if len(test_div) >= 8
        else None
    )

    result: dict[str, object] = {
        "dataset_id": asset.dataset_id,
        "asset": asset.name,
        "notes": asset.notes,
        "span": [asset.times[0].isoformat(), asset.times[-1].isoformat()],
        "calibration_end": asset.times[min(cal_end, len(asset.times) - 1)].isoformat(),
        "window_length": asset.window,
        "windows": {
            "calibration": int(n_cal),
            "calibration_nominal_used": int(cal_nominal.sum()),
            "test": int(test.sum()),
        },
        "test_labels": {
            "anomalous": int(np.sum(lab == 1)),
            "nominal": int(np.sum(lab == 0)),
            "excluded": int(np.sum(lab == -1)),
            "events_total": asset.n_events,
            "events_in_test": len(set().union(*[win.events[i] for i in t_idx]))
            if len(t_idx)
            else 0,
        },
        "threshold": q,
        "outcomes": {
            k: int(np.sum(out == k))
            for k in (
                "SUPPORTED_ALERT",
                "INVESTIGATE",
                "NO_ALERT",
                "ABSTAIN_INSUFFICIENT_EVIDENCE",
                "BLOCK_DATA_INTEGRITY",
            )
        },
        "raw_detector": {
            **confusion(raw_alarm, raw_mask),
            "event_recall": event_recall(raw_alarm & raw_mask),
        },
        "darp_supported_alert": {
            **confusion(supported, evaluable),
            "event_recall": event_recall(supported),
        },
        "detector_at_supported_alert_false_alarm_rate": {
            **confusion(matched_alarm, evaluable),
            "event_recall": event_recall(matched_alarm & evaluable),
        },
        "darp_alert_or_investigate": {
            **confusion(flagged, evaluable),
            "event_recall": event_recall(flagged),
        },
        "spectral_auc": {
            "airy": (airy_auc := auc(airy_div[t_idx][pos_ok], airy_div[t_idx][neg_ok])),
            "haar": (haar_auc := auc(haar_div[t_idx][pos_ok], haar_div[t_idx][neg_ok])),
            "airy_ci95": auc_ci(airy_auc, int(pos_ok.sum()), int(neg_ok.sum())),
            "haar_ci95": auc_ci(haar_auc, int(pos_ok.sum()), int(neg_ok.sum())),
            "n_anomalous": int(pos_ok.sum()),
            "n_nominal": int(neg_ok.sum()),
        },
        "spectral_nominal_rejection_rate": rate(
            int(np.sum(pvals[t_idx][lab == 0] <= SPECTRAL_ALPHA)),
            int(np.sum(np.isfinite(pvals[t_idx]) & (lab == 0))),
        ),
        "asrd_change_points": None if cps is None else cps.n_detected,
        "asrd_series_length": int(len(test_div)),
        "asrd_samples_monitored": None if cps is None else cps.samples_monitored,
        **asrd_null_summary(test_div, cps),
    }
    transfer_inputs = {
        "threshold": q,
        "cal_nominal_scores": win.score[cal_nominal],
        "test_nominal_scores": win.score[t_idx][(lab == 0) & np.isfinite(win.score[t_idx])],
        "test_anomalous_scores": win.score[t_idx][(lab == 1) & np.isfinite(win.score[t_idx])],
    }
    return result, transfer_inputs


ASRD_NULL_SIMULATIONS = 500


def asrd_null_summary(
    series: NDArray[np.float64], cps: ChangePointSeries | None
) -> dict[str, object]:
    """Expected change-point count of the same CUSUM procedure with no change."""
    if cps is None:
        return {
            "asrd_null_mean": None,
            "asrd_null_95_range": None,
            "asrd_p_value_excess": None,
        }
    null = simulate_null_change_point_counts(series, n_sim=ASRD_NULL_SIMULATIONS, seed=SEED)
    obs = cps.n_detected
    return {
        "asrd_null_mean": round(float(np.mean(null)), 2),
        "asrd_null_95_range": [
            int(np.percentile(null, 2.5, method="lower")),
            int(np.percentile(null, 97.5, method="higher")),
        ],
        "asrd_p_value_excess": round((1 + int(np.sum(null >= obs))) / (len(null) + 1), 4),
    }


def portability(
    source: tuple[str, str],
    target: tuple[str, str],
    inputs: dict[tuple[str, str], dict[str, object]],
) -> dict[str, object]:
    """Realised false-alarm rate of the source threshold on the target."""
    q = float(inputs[source]["threshold"])  # type: ignore[arg-type]
    realised = np.asarray(inputs[target]["test_nominal_scores"])
    far = float(np.mean(realised > q)) if len(realised) else None
    return {
        "source": f"{source[0]}:{source[1]}",
        "target": f"{target[0]}:{target[1]}",
        "threshold": q,
        "target_nominal_test_windows": int(len(realised)),
        "realised_false_alarm_rate": far,
        "within_epsilon_plus_delta": None if far is None else far <= EPSILON + DELTA,
    }


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "darp_real_validation.json")
    args = ap.parse_args()
    manifest = json.loads((args.derived / "MANIFEST.json").read_text())

    assets = (
        load_esa(args.derived, manifest)
        + load_edp(args.derived, manifest)
        + load_treasury_all(args.derived, manifest)
    )
    per_asset = []
    inputs: dict[tuple[str, str], dict[str, object]] = {}
    for a in assets:
        res, ti = evaluate_asset(a)
        per_asset.append(res)
        inputs[(a.dataset_id, a.name)] = ti
        print(f"{a.dataset_id}:{a.name} done, threshold {res['threshold']:.3f}")

    esa0 = ("ESA-AD-v2", "channel_41")
    edp0 = ("EDP-SCADA-v2", "T01")
    fin0 = ("UST-NBER-v1", "10Y_PAR_YIELD")
    pairs = [(esa0, ("ESA-AD-v2", c)) for c in ESA_CHANNELS[1:]]
    pairs += [(edp0, ("EDP-SCADA-v2", t)) for t in EDP_TURBINES[1:]]
    pairs += [(a, b) for a in (esa0, edp0, fin0) for b in (esa0, edp0, fin0) if a != b]
    portability_rows = [portability(s, t, inputs) for s, t in pairs]

    results = {
        "generated_by": "scripts/research/run_darp_real_validation.py",
        "package_version": __version__,
        "release_status": "pre-release of 2.2.0 (branch fix/real-data-integrity)",
        "calibration_note": "label-cleaned calibration; see the script docstring",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "seed": SEED,
        "parameters": {
            "epsilon": EPSILON,
            "delta": DELTA,
            "spectral_alpha": SPECTRAL_ALPHA,
            "fused_alpha": FUSED_ALPHA,
            "block_missing_fraction": BLOCK_MISSING,
            "abstain_missing_fraction": ABSTAIN_MISSING,
            "calibration_fraction": CAL_FRACTION,
            "n_null": N_NULL,
            "airy": {"beta": 3.0, "gamma": 3.0, "n_scales": 16},
        },
        "data_manifest": manifest,
        "synthetic_data_used": False,
        "assets": per_asset,
        "threshold_portability": portability_rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2, default=float) + "\n")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
