"""Render results/darp_real_validation.json into Markdown tables.

Writes results/darp_real_validation.md and replaces the block between the
REAL-RESULTS markers in README.md, so every published number comes from the
results file and none is typed by hand.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "darp_real_validation.json"
START = "<!-- REAL-RESULTS:START -->"
END = "<!-- REAL-RESULTS:END -->"


def fmt(v: object, digits: int = 3) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


DETECTION_HEADER = (
    "| Asset | Test windows (anomalous / nominal) | Events in test | Raw detector "
    "| DARP supported alert | Detector at the same false-alarm rate (hindsight) "
    "| DARP alert or investigate | Abstained or blocked |"
)
SPECTRAL_TITLE = (
    "**Spectral evidence on real telemetry** (window-level AUC, anomalous vs nominal; "
    "nominal rejection rate of the Airy p-value at alpha = {alpha}). The intervals treat "
    "windows as independent; anomalous windows cluster in events, so true intervals are wider."
)
PORTABILITY_TITLE = (
    "**Threshold portability** (false-alarm rate of the source threshold on the "
    "target's nominal test windows that have a detector score; tolerance epsilon + delta)"
)


def asrd(a: dict[str, Any]) -> str:
    if a["asrd_change_points"] is None:
        return "n/a"
    lo, hi = a["asrd_null_95_range"]
    return (
        f"{a['asrd_change_points']} (null {fmt(a['asrd_null_mean'], 1)}, {lo} to {hi}; "
        f"p = {fmt(a['asrd_p_value_excess'], 3)})"
    )


ASRD_NOTE = (
    "ASRD counts are compared with the same CUSUM procedure run on 500 series with no "
    "change (AR(1) fitted to the reference block, innovations resampled from its residuals); "
    "p is the Monte Carlo probability of at least as many change points under that null."
)


def render(r: dict[str, Any]) -> str:
    assets: list[dict[str, Any]] = r["assets"]
    out: list[str] = []
    p: dict[str, Any] = r["parameters"]
    out.append(
        f"Protocol: chronological split ({int(100 * p['calibration_fraction'])}% calibration), "
        f"conformal epsilon = {p['epsilon']}, spectral alpha = {p['spectral_alpha']}, "
        f"{p['n_null']} null windows, seed {r['seed']}, {r['release_status']}. "
        f"Synthetic data used: {fmt(r['synthetic_data_used'])}. "
        "Calibration windows are cleaned with the ground-truth labels, which a deployment "
        "cannot do: a label-free calibration would include anomalies, which usually raises "
        "the threshold (fewer false alarms and fewer detections) and contaminates the Airy "
        "reference, so these figures are not those of a label-free deployment."
    )
    out.append("")
    out.append(
        "**Detection quality on test windows** "
        "(precision / window recall / false-alarm rate / event recall). Every column is "
        "computed on all labelled test windows; a window that DARP abstains on or blocks, "
        "or that has no detector score, counts as no alert. The DARP columns apply the "
        "per-window governance rule in `scripts/research/run_darp_real_validation.py`, "
        f"applied in this order: block when more than {p['block_missing_fraction']:.0%} of the "
        f"window is missing; abstain when more than {p['abstain_missing_fraction']:.0%} is "
        "missing; supported alert when the Cauchy combination of the detector's conformal "
        f"p-value and the Airy p-value is at most {p['fused_alpha']:.0%}; abstain when the "
        "window median is outside the calibrated operating range; investigate when the "
        "detector or the Airy p-value fires (including both firing with a fused p-value "
        f"above {p['fused_alpha']:.0%}); otherwise no alert. "
        "The hindsight column moves the detector's "
        "threshold, using the test labels, until it makes as many false alarms as the "
        "supported alert; a "
        "deployment cannot do this. The package's `decision_engine.make_decision` is not "
        "used here: it decides "
        "for a whole dataset from labelled evaluation metrics, which a deployment does not have."
    )
    out.append("")
    out.append(DETECTION_HEADER)
    out.append("|---|---|---|---|---|---|---|---|")
    for a in assets:
        t = a["test_labels"]
        o = a["outcomes"]

        def cell(d: dict[str, Any]) -> str:
            keys = ("precision", "window_recall", "false_alarm_rate", "event_recall")
            return " / ".join(fmt(d[k]) for k in keys)

        held = o["ABSTAIN_INSUFFICIENT_EVIDENCE"] + o["BLOCK_DATA_INTEGRITY"]
        total = sum(o.values())
        out.append(
            f"| {a['dataset_id']}: {a['asset']} "
            f"| {t['anomalous']} / {t['nominal']} | {t['events_in_test']} | "
            f"{cell(a['raw_detector'])} | {cell(a['darp_supported_alert'])} | "
            f"{cell(a['detector_at_supported_alert_false_alarm_rate'])} | "
            f"{cell(a['darp_alert_or_investigate'])} | {held} of {total} |"
        )
    out.append("")
    out.append(SPECTRAL_TITLE.format(alpha=p["spectral_alpha"]))
    out.append("")
    out.append(
        "| Asset | Anomalous / nominal windows | Airy AUC (95% CI) | Haar AUC (95% CI) "
        "| Airy nominal rejection rate "
        "| ASRD change points (no-change null: mean, 95% range; p) |"
    )
    out.append("|---|---|---|---|---|---|")
    for a in assets:
        s = a["spectral_auc"]

        def ci(v: list[float] | None) -> str:
            return "" if v is None else f" ({v[0]:.2f} to {v[1]:.2f})"

        out.append(
            f"| {a['dataset_id']}: {a['asset']} | {s['n_anomalous']} / {s['n_nominal']} "
            f"| {fmt(s['airy'])}{ci(s['airy_ci95'])} | {fmt(s['haar'])}{ci(s['haar_ci95'])} | "
            f"{fmt(a['spectral_nominal_rejection_rate'])} | {asrd(a)} |"
        )
    out.append("")
    out.append(ASRD_NOTE)
    out.append("")
    out.append(PORTABILITY_TITLE)
    out.append("")
    out.append(
        "| Source | Target | Nominal test windows | Realised false-alarm rate | Within tolerance |"
    )
    out.append("|---|---|---|---|---|")
    rows: list[dict[str, Any]] = r["threshold_portability"]
    for c in rows:
        out.append(
            f"| {c['source']} | {c['target']} | {c['target_nominal_test_windows']} | "
            f"{fmt(c['realised_false_alarm_rate'])} | {fmt(c['within_epsilon_plus_delta'])} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    r = json.loads(RESULTS.read_text())
    md = render(r)
    (ROOT / "results" / "darp_real_validation.md").write_text(
        "# DARP real-data validation\n\n" + md
    )
    readme = ROOT / "README.md"
    text = readme.read_text()
    a = text.index(START) + len(START)
    b = text.index(END)
    readme.write_text(text[:a] + "\n" + md + text[b:])
    print("Rendered results/darp_real_validation.md and README block")


if __name__ == "__main__":
    main()
