"""Tests for the full-band Airy scale grid."""

from __future__ import annotations

import numpy as np


def test_airy_band_scales_cover_up_to_nyquist() -> None:
    import math

    from sovereign_ops.spectral import airy_band_scales

    scales = airy_band_scales(16)
    peaks = 1.0 / scales  # omega_p = 1 for beta = gamma = 3
    assert math.isclose(float(peaks.max()), math.pi * 15.5 / 16)
    assert math.isclose(float(peaks.min()), math.pi * 0.5 / 16)
    assert np.all(np.diff(peaks) > 0)


def test_full_band_grid_sees_high_frequency_change() -> None:
    from sovereign_ops.spectral import AiryNullModel

    rng = np.random.default_rng(3)
    t = np.arange(4000)
    history = np.sin(2 * np.pi * t / 40) + 0.1 * rng.standard_normal(4000)
    window = np.sin(2 * np.pi * np.arange(144) / 40) + 0.6 * np.cos(np.pi * 0.85 * np.arange(144))
    full = AiryNullModel(history, 144, n_null=99, seed=1, scale_grid="full_band")
    log = AiryNullModel(history, 144, n_null=99, seed=1, scale_grid="log")
    assert full.p_value(window) <= 0.01
    assert full.divergence(window) > log.divergence(window)
