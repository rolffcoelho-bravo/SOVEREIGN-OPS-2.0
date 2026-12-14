"""Tests for the evidence helpers of the real-data validation script."""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pytest

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "research" / "run_darp_real_validation.py"


@pytest.fixture(scope="module")
def rules():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("darp_validation_rules", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["darp_validation_rules"] = module
    spec.loader.exec_module(module)
    return module


def test_detector_p_value_bounds_and_ties(rules) -> None:  # type: ignore[no-untyped-def]
    cal = np.sort(np.array([1.0, 2.0, 2.0, 3.0]))
    assert rules.detector_p_value(cal, 10.0) == pytest.approx(1 / 5)
    assert rules.detector_p_value(cal, 2.0) == pytest.approx(4 / 5)  # ties count as >=
    assert rules.detector_p_value(cal, -5.0) == pytest.approx(1.0)
    assert rules.detector_p_value(cal, math.nan) == 1.0


def test_cauchy_combination_values(rules) -> None:  # type: ignore[no-untyped-def]
    assert rules.cauchy_combination([0.5, 0.5]) == pytest.approx(0.5)
    assert rules.cauchy_combination([1.0, 1.0]) > 0.99
    assert rules.cauchy_combination([0.01, 0.01]) == pytest.approx(0.01, rel=1e-6)
    p = rules.cauchy_combination([1e-6, 0.9])
    assert 0.0 < p < 0.01


def test_cauchy_combination_size_for_independent_uniforms(rules) -> None:  # type: ignore[no-untyped-def]
    rng = np.random.default_rng(0)
    draws = rng.random((20000, 2))
    rate = np.mean([rules.cauchy_combination(list(r)) <= 0.01 for r in draws])
    assert rate == pytest.approx(0.01, abs=0.003)
