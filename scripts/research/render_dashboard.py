# ruff: noqa: E501  (embedded CSS and HTML)
"""Render docs/dashboard.html from results/darp_real_validation.json.

Every number on the page is computed here from the results file; none is
typed by hand.  Run after ``render_results.py``.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "darp_real_validation.json"
OUT = ROOT / "docs" / "dashboard.html"
REPO = "https://github.com/rolffcoelho-bravo/sovereign-ops-2.0"

CSS = """
.viz-root{color-scheme:light;--bg:#fff;--panel:#f7f7f5;--ink:#191919;--ink2:#5c5c5c;--rule:#deded9;
--s1:#257de0;--s2:#f47230;--note:#fdf1ea}
@media (prefers-color-scheme:dark){.viz-root{color-scheme:dark;--bg:#191919;--panel:#222;--ink:#efefef;
--ink2:#a6a6a6;--rule:#3a3a3a;--s1:#338ced;--s2:#e76624;--note:#33241c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:980px;margin:0 auto;padding:48px 24px 72px}h1{font-size:30px;line-height:1.2;margin:0 0 6px}
h2{font-size:21px;margin:48px 0 8px}p{max-width:70ch}.sub{color:var(--ink2);margin:0 0 24px}
a{color:var(--s1)}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:24px 0}
.tile{background:var(--panel);border-radius:8px;padding:18px 20px}.tile b{display:block;font-size:30px;line-height:1.2;
font-variant-numeric:tabular-nums}.tile span{color:var(--ink2);font-size:14px}
.note{background:var(--note);border-radius:8px;padding:16px 20px;margin:24px 0}
.legend{display:flex;gap:20px;font-size:14px;color:var(--ink2);margin:8px 0}.legend i{display:inline-block;width:12px;
height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}svg{width:100%;height:auto;display:block}
svg text{fill:var(--ink2);font-size:13px}svg .v{fill:var(--ink);font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 10px;border-bottom:1px solid var(--rule);white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--ink2);font-weight:600}
footer{margin-top:56px;color:var(--ink2);font-size:14px;border-top:1px solid var(--rule);padding-top:16px}
"""


def bars(rows: list[tuple[str, float, float]], unit: str, digits: int, title: str) -> str:
    """Grouped horizontal bars: raw detector (slot 2) and DARP supported alert (slot 1)."""
    top = max(max(a, b) for _, a, b in rows)
    left, width, height = 110, 700, 44
    out = [
        f'<svg viewBox="0 0 {left + width + 90} {height * len(rows) + 8}" role="img" '
        f'aria-label="{html.escape(title)}">'
    ]
    for i, (name, raw, darp) in enumerate(rows):
        y = i * height + 6
        out.append(f'<text x="0" y="{y + 21}">{html.escape(name)}</text>')
        for k, (value, color, label) in enumerate(
            ((raw, "--s2", "Raw detector"), (darp, "--s1", "DARP supported alert"))
        ):
            w = max(2.0, width * value / top)
            tip = f"{name}, {label}: {value:.{digits}f}{unit}"
            out.append(
                f'<g><title>{html.escape(tip)}</title><rect x="{left}" y="{y + 16 * k}" '
                f'width="{w:.1f}" height="14" rx="4" fill="var({color})"/>'
                f'<text class="v" x="{left + w + 8:.1f}" y="{y + 16 * k + 12}">'
                f"{value:.{digits}f}{unit}</text></g>"
            )
    out.append("</svg>")
    return "".join(out)


def pct(v: float | None) -> str:
    return "n/a" if v is None else f"{100 * v:.1f}%"


def span(values: list[float], scale: float = 100.0, digits: int = 0) -> str:
    return f"{scale * min(values):.{digits}f} to {scale * max(values):.{digits}f}"


def render(r: dict[str, Any]) -> str:
    assets: list[dict[str, Any]] = r["assets"]
    esa = [a for a in assets if a["dataset_id"].startswith("ESA")]
    raw = [a["raw_detector"] for a in esa]
    gov = [a["darp_supported_alert"] for a in esa]
    name = [a["asset"].replace("_", " ") for a in esa]
    fa = [
        (n, 1000 * a["false_alarm_rate"], 1000 * b["false_alarm_rate"])
        for n, a, b in zip(name, raw, gov, strict=True)
    ]
    rec = [
        (n, 100 * a["event_recall"], 100 * b["event_recall"])
        for n, a, b in zip(name, raw, gov, strict=True)
    ]
    ratio = [a / b for _, a, b in fa]
    pairs: list[dict[str, Any]] = r["threshold_portability"]
    key = "within_epsilon_plus_delta"
    cross = [p for p in pairs if p["source"].split(":")[0] != p["target"].split(":")[0]]
    tiles = [
        (f"{min(ratio):.0f} to {max(ratio):.0f}x", "fewer false alarms on spacecraft telemetry"),
        (
            f"{span([g['precision'] for g in gov])}%",
            f"of DARP alerts are real anomalies (raw detector: "
            f"{span([g['precision'] for g in raw])}%)",
        ),
        (
            f"{span([g['event_recall'] for g in gov])}%",
            f"of anomaly events found (raw detector: {span([g['event_recall'] for g in raw])}%)",
        ),
        (
            f"{sum(bool(p[key]) for p in cross)} of {len(cross)}",
            "fixed thresholds that held when moved to another sector",
        ),
    ]
    tile_html = "".join(
        f'<div class="tile"><b>{html.escape(a)}</b><span>{html.escape(b)}</span></div>'
        for a, b in tiles
    )
    rows = "".join(
        f"<tr><td>{html.escape(a['dataset_id'] + ': ' + a['asset'])}</td>"
        f"<td>{a['test_labels']['anomalous']} / {a['test_labels']['nominal']}</td>"
        f"<td>{pct(a['raw_detector']['false_alarm_rate'])}</td>"
        f"<td>{pct(a['darp_supported_alert']['false_alarm_rate'])}</td>"
        f"<td>{pct(a['raw_detector']['event_recall'])}</td>"
        f"<td>{pct(a['darp_supported_alert']['event_recall'])}</td>"
        f"<td>{pct(a['outcomes']['ABSTAIN_INSUFFICIENT_EVIDENCE'] / a['windows']['test'])}</td>"
        "</tr>"
        for a in assets
    )
    legend = (
        '<div class="legend"><span><i style="background:var(--s2)"></i>Raw detector</span>'
        '<span><i style="background:var(--s1)"></i>DARP supported alert</span></div>'
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DARP: results on real data</title>
<style>{CSS}</style>
</head>
<body class="viz-root">
<main>
<h1>Domain-Aware Reliability Protocol (DARP)</h1>
<p class="sub">Results on real data, release {html.escape(r["package_version"])}.
© 2026 Rodolfo Pereira / ShockBridge Pulse Research Lab</p>
<p>DARP sits on top of an existing detector and decides what its output is worth: alert, investigate,
no alert, or <strong>abstain</strong> when the evidence does not support a decision.</p>
<div class="tiles">{tile_html}</div>
<div class="note"><strong>Results published with releases up to 2.1.4 are withdrawn.</strong>
Three of their four sectors used generated signals. Everything on this page comes from real data.
<a href="{REPO}/blob/main/CORRECTIONS.md">Read the corrections notice</a>.</div>
<h2>False alarms per 1,000 normal windows, ESA Mission 1</h2>
{legend}{bars(fa, "", 1, "False alarms per 1,000 normal windows, raw detector and DARP")}
<h2>Anomaly events found, ESA Mission 1</h2>
<p>Fewer false alarms cost some detection. A detector tuned with hindsight to the same false-alarm rate
performs about as well; DARP reaches that point without seeing the test labels.</p>
{legend}{bars(rec, "%", 0, "Share of anomaly events found, raw detector and DARP")}
<h2>All sectors</h2>
<div class="scroll"><table>
<thead><tr><th>Asset</th><th>Anomalous / normal windows</th><th>False alarms, raw</th>
<th>False alarms, DARP</th><th>Events found, raw</th><th>Events found, DARP</th><th>Abstained</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<h2>Limits</h2>
<ul>
<li>Energy (EDP) and finance (US Treasury) have too few labelled events for firm conclusions, and DARP
issues almost no supported alerts there.</li>
<li>Calibration periods were cleaned with the known labels, which a live deployment cannot do.</li>
<li>The evaluation was revised during internal audits after results had been seen; it is not
pre-registered.</li>
<li>Airy and Haar wavelet evidence perform similarly on this test.</li>
</ul>
<footer><a href="{REPO}/blob/main/results/darp_real_validation.md">Full results</a> ·
<a href="{REPO}">Source code</a> ·
<a href="https://pypi.org/project/shockbridge-sovereign-ops/">Python package</a> ·
<a href="https://doi.org/10.5281/zenodo.24364517">Archive</a> · research@shockbridgepulse.com</footer>
</main>
</body>
</html>
"""


def main() -> int:
    OUT.write_text(render(json.loads(RESULTS.read_text(encoding="utf-8"))), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
