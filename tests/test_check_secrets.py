"""The secret-scan waiver covers only dataset digests in provenance files."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "check_secrets", ROOT / "scripts" / "check_secrets.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DIGEST = "0" * 63 + "a"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "r.json").write_text(
        f'{{\n  "sha256": "{DIGEST}",\n  "api_key": "{DIGEST}x"\n}}\n'
    )
    (tmp_path / "DATASET_REGISTRY.json").write_text(f'{{\n  "sha256": "{DIGEST}"\n}}\n')
    (tmp_path / "other.json").write_text(f'{{\n  "sha256": "{DIGEST}"\n}}\n')
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _finding(line: int, kind: str = "Hex High Entropy String") -> dict[str, object]:
    return {"type": kind, "line_number": line}


def test_digest_lines_in_provenance_files_are_waived(repo: Path) -> None:
    m = _load()
    assert m._is_provenance_digest("results/r.json", _finding(2))
    assert m._is_provenance_digest("DATASET_REGISTRY.json", _finding(2))


def test_non_digest_value_is_not_waived(repo: Path) -> None:
    m = _load()
    assert not m._is_provenance_digest("results/r.json", _finding(3))


def test_other_files_and_plugins_are_not_waived(repo: Path) -> None:
    m = _load()
    assert not m._is_provenance_digest("other.json", _finding(2))
    assert not m._is_provenance_digest("results/r.json", _finding(2, "Secret Keyword"))
    assert not m._is_provenance_digest("results/r.json", _finding(99))
