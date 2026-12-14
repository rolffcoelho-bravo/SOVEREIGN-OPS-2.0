"""The secret-scan waiver covers only registered dataset digests."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "0" * 63 + "a"
OTHER = "1" * 63 + "b"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "check_secrets", ROOT / "scripts" / "check_secrets.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "r.json").write_text(
        json.dumps(
            {"data_manifest": {"esa/x.csv": DIGEST}, "api_key": OTHER, "token": DIGEST},
            indent=2,
        )
        + "\n"
    )
    (tmp_path / "results" / "extra.json").write_text(json.dumps({"sha256": OTHER}, indent=2))
    (tmp_path / "DATASET_REGISTRY.json").write_text(
        json.dumps({"datasets": [{"files": [{"sha256": DIGEST}]}], "sha256": OTHER}, indent=2)
        + "\n"
    )
    (tmp_path / "other.json").write_text(json.dumps({"sha256": DIGEST}, indent=2))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _line_of(path: Path, needle: str) -> int:
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        if needle in line:
            return number
    raise AssertionError(needle)


def _finding(line: int, kind: str = "Hex High Entropy String") -> dict[str, object]:
    return {"type": kind, "line_number": line}


def test_registered_digests_are_waived(repo: Path) -> None:
    m = _load()
    r = repo / "results" / "r.json"
    assert m._is_provenance_digest("results/r.json", _finding(_line_of(r, '"esa/x.csv"')))
    reg = repo / "DATASET_REGISTRY.json"
    assert m._is_provenance_digest("DATASET_REGISTRY.json", _finding(_line_of(reg, DIGEST)))


def test_unregistered_hex_values_are_not_waived(repo: Path) -> None:
    m = _load()
    r = repo / "results" / "r.json"
    assert not m._is_provenance_digest("results/r.json", _finding(_line_of(r, '"api_key"')))
    assert not m._is_provenance_digest("results/r.json", _finding(_line_of(r, '"token"')))
    assert not m._is_provenance_digest("results/extra.json", _finding(2))
    reg = repo / "DATASET_REGISTRY.json"
    assert not m._is_provenance_digest("DATASET_REGISTRY.json", _finding(_line_of(reg, OTHER)))


def test_other_files_and_plugins_are_not_waived(repo: Path) -> None:
    m = _load()
    assert not m._is_provenance_digest("other.json", _finding(2))
    r = repo / "results" / "r.json"
    line = _line_of(r, '"esa/x.csv"')
    assert not m._is_provenance_digest("results/r.json", _finding(line, "Secret Keyword"))
    assert not m._is_provenance_digest("results/r.json", _finding(999))
