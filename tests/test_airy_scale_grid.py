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


def test_full_band_grid_respects_the_scale_cap_on_short_windows() -> None:
    from sovereign_ops.spectral import AiryNullModel

    rng = np.random.default_rng(5)
    model = AiryNullModel(rng.standard_normal(2000), 63, n_null=19, seed=0)
    assert float(model.scales.max()) <= model.max_scale + 1e-12
    assert model.max_scale < 6.0


def test_calibration_record_without_grid_reads_as_log() -> None:
    from sovereign_ops.g7_contracts import AiryDivergenceCalibration

    record = AiryDivergenceCalibration(
        dataset_id="ESA-AD-v2",
        observed_js_divergence=0.1,
        null_median_js_divergence=0.05,
        p_value=0.2,
        n_null=99,
        window_length=144,
        reference_length=1000,
        seed=0,
    )
    assert record.scale_grid == "log"


def test_public_window_energies_match_the_null_model() -> None:
    from sovereign_ops.spectral import AiryNullModel, airy_window_energies

    rng = np.random.default_rng(9)
    history = rng.standard_normal(3000)
    model = AiryNullModel(history, 144, n_null=19, seed=0)
    x = rng.standard_normal(144)
    assert np.allclose(airy_window_energies(x), model._energies(x))


def test_trimmed_energies_match_window_energies_and_fall_back_to_full_rows() -> None:
    from sovereign_ops.spectral import (
        _window_energies,
        airy_band_scales,
        airy_cwt,
        airy_max_scale,
        airy_trimmed_energies,
    )

    rng = np.random.default_rng(11)
    for n in (16, 144):
        x = rng.standard_normal(n)
        scales = airy_band_scales(16, max_scale=airy_max_scale(n))
        coeffs = airy_cwt(x, scales, beta=3.0, gamma=3.0)
        assert np.allclose(
            airy_trimmed_energies(coeffs, scales), _window_energies(x, scales, 3.0, 3.0)
        )
    # a scale whose cone covers the whole row uses the full row
    x = rng.standard_normal(8)
    big = np.array([50.0])
    coeffs = airy_cwt(x, big, beta=3.0, gamma=3.0)
    assert np.isclose(airy_trimmed_energies(coeffs, big)[0], float(np.mean(np.abs(coeffs[0]) ** 2)))
