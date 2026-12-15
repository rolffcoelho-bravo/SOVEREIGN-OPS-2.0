"""The published dashboard and PyPI page must match the results file."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_is_rendered_from_the_results_file() -> None:
    path = ROOT / "scripts" / "research" / "render_dashboard.py"
    spec = importlib.util.spec_from_file_location("render_dashboard", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = json.loads((ROOT / "results" / "darp_real_validation.json").read_text("utf-8"))
    assert (ROOT / "docs" / "dashboard.html").read_text("utf-8") == module.render(results)


def test_pypi_page_matches_the_results_file() -> None:
    results = json.loads((ROOT / "results" / "darp_real_validation.json").read_text("utf-8"))
    esa = [a for a in results["assets"] if a["dataset_id"].startswith("ESA")]
    page = (ROOT / "PYPI.md").read_text("utf-8")
    for key in ("raw_detector", "darp_supported_alert"):
        for metric, scale, unit in (
            ("false_alarm_rate", 1000, ""),
            ("precision", 100, "%"),
            ("event_recall", 100, "%"),
        ):
            values = [scale * a[key][metric] for a in esa]
            assert f"{min(values):.0f} to {max(values):.0f}{unit}" in page
