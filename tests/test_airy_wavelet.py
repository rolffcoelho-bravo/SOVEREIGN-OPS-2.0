"""Tests for Airy Wavelet (GMW β=3, γ=3) CWT implementation.

Validates the frequency-domain GMW implementation, the CWT engine,
the scalogram spectrum builder, and the Airy spectral divergence
scorer.  Mirrors the structure of test_g7_spectral.py.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from pydantic import ValidationError

from sovereign_ops.contracts import DatasetId
from sovereign_ops.g7_contracts import (
    AiryScaleNode,
    AiryScalogramSpectrum,
    AiryWaveletConfig,
    SpectralDivergenceScore,
)
from sovereign_ops.spectral import (
    airy_cwt,
    airy_spectral_divergence,
    airy_wavelet_frequency,
    build_airy_spectrum,
)

# ---------------------------------------------------------------------------
# Airy Wavelet Frequency Domain
# ---------------------------------------------------------------------------


class TestAiryWaveletFrequency:
    """GMW frequency-domain shape Ψ̂(ω)."""

    def test_zero_for_negative_frequencies(self) -> None:
        omega = np.linspace(-10.0, -0.1, 100)
        psi = airy_wavelet_frequency(omega)
        np.testing.assert_array_equal(psi, 0.0)

    def test_zero_at_omega_zero(self) -> None:
        omega = np.array([0.0])
        psi = airy_wavelet_frequency(omega)
        assert psi[0] == 0.0

    def test_positive_for_positive_frequencies(self) -> None:
        omega = np.linspace(0.01, 5.0, 100)
        psi = airy_wavelet_frequency(omega)
        assert np.all(psi > 0)

    def test_peak_at_omega_p(self) -> None:
        """For β=γ=3, the peak frequency is (β/γ)^{1/γ} = 1."""
        omega = np.linspace(0.01, 5.0, 10000)
        psi = airy_wavelet_frequency(omega, beta=3.0, gamma=3.0)
        peak_idx = np.argmax(psi)
        # Peak should be near ω = 1.0
        assert abs(omega[peak_idx] - 1.0) < 0.01

    def test_normalised_to_unit_peak(self) -> None:
        """Ψ̂(ω_p) should equal 1 (normalised)."""
        omega = np.linspace(0.01, 5.0, 10000)
        psi = airy_wavelet_frequency(omega, beta=3.0, gamma=3.0)
        assert abs(np.max(psi) - 1.0) < 0.01

    def test_different_parameters_shift_peak(self) -> None:
        """Different (β, γ) should produce different peak frequencies."""
        omega = np.linspace(0.01, 10.0, 10000)
        psi_33 = airy_wavelet_frequency(omega, beta=3.0, gamma=3.0)
        psi_52 = airy_wavelet_frequency(omega, beta=5.0, gamma=2.0)
        peak_33 = omega[np.argmax(psi_33)]
        peak_52 = omega[np.argmax(psi_52)]
        assert abs(peak_33 - peak_52) > 0.1

    def test_exponential_decay(self) -> None:
        """Wavelet should decay past peak: values decrease after ω_p."""
        # For β=γ=3, peak is at ω=1.  Use values past the peak but
        # before underflow (exp(-ω^3) underflows for large ω).
        omega = np.array([1.5, 2.0, 3.0])
        psi = airy_wavelet_frequency(omega, beta=3.0, gamma=3.0)
        assert psi[0] > psi[1] > psi[2]


# ---------------------------------------------------------------------------
# Airy CWT Engine
# ---------------------------------------------------------------------------


class TestAiryCWT:
    """Continuous Wavelet Transform via FFT multiplication."""

    def test_output_shape(self) -> None:
        signal = np.arange(64, dtype=np.float64)
        scales = np.array([1.0, 2.0, 4.0, 8.0])
        result = airy_cwt(signal, scales)
        assert result.shape == (4, 64)

    def test_output_is_complex(self) -> None:
        signal = np.ones(32, dtype=np.float64)
        scales = np.array([1.0, 2.0])
        result = airy_cwt(signal, scales)
        assert result.dtype == np.complex128

    def test_low_frequency_signal_concentrates_at_large_scales(self) -> None:
        """A slow sine should concentrate energy at larger scales."""
        n = 256
        t = np.arange(n, dtype=np.float64)
        # Very low-frequency sine: energy should sit at large scales
        signal = np.sin(2 * np.pi * 0.01 * t)
        scales = np.array([1.0, 2.0, 4.0, 16.0, 64.0])
        result = airy_cwt(signal, scales)
        energies = np.sum(np.abs(result) ** 2, axis=1)
        # Largest scale (lowest frequency) should have most energy
        assert energies[-1] > energies[0]

    def test_nan_replaced_with_zero(self) -> None:
        signal = np.array([1.0, np.nan, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        scales = np.array([1.0, 2.0])
        result = airy_cwt(signal, scales)
        assert not np.any(np.isnan(result))

    def test_rejects_non_1d(self) -> None:
        with pytest.raises(ValueError, match="1-D"):
            airy_cwt(np.ones((2, 2)), np.array([1.0]))

    def test_rejects_too_short(self) -> None:
        with pytest.raises(ValueError, match="at least 2"):
            airy_cwt(np.array([1.0]), np.array([1.0]))

    def test_rejects_non_positive_scales(self) -> None:
        with pytest.raises(ValueError, match="positive"):
            airy_cwt(np.ones(8), np.array([1.0, -1.0]))

    def test_deterministic(self) -> None:
        """Same input → same output."""
        signal = np.arange(32, dtype=np.float64)
        scales = np.array([1.0, 4.0])
        r1 = airy_cwt(signal, scales)
        r2 = airy_cwt(signal, scales)
        np.testing.assert_array_equal(r1, r2)

    def test_sine_wave_energy_at_matching_scale(self) -> None:
        """A sine wave should concentrate energy at the scale matching its frequency."""
        n = 256
        f0 = 0.1  # normalised frequency
        t = np.arange(n, dtype=np.float64)
        signal = np.sin(2.0 * np.pi * f0 * t)

        # Scales: low freq (large scale) to high freq (small scale)
        scales = np.logspace(np.log10(1.0), np.log10(64.0), 32)
        result = airy_cwt(signal, scales, beta=3.0, gamma=3.0)
        energies = np.sum(np.abs(result) ** 2, axis=1)

        # The peak energy should not be at the extreme scales
        peak_idx = np.argmax(energies)
        assert 2 < peak_idx < len(scales) - 2


# ---------------------------------------------------------------------------
# Airy Scalogram Spectrum
# ---------------------------------------------------------------------------


class TestBuildAirySpectrum:
    """AiryScalogramSpectrum contract construction."""

    def test_returns_frozen_contract(self) -> None:
        signal = np.arange(64, dtype=np.float64)
        spec = build_airy_spectrum(signal, dataset_id="ESA-AD-v2", source_sha256="a" * 64)
        assert isinstance(spec, AiryScalogramSpectrum)
        with pytest.raises(ValidationError):
            spec.signal_length = 999

    def test_node_count_matches_n_scales(self) -> None:
        signal = np.arange(128, dtype=np.float64)
        spec = build_airy_spectrum(
            signal,
            dataset_id="ESA-AD-v2",
            source_sha256="b" * 64,
            n_scales=16,
        )
        assert len(spec.nodes) == 16

    def test_total_energy_positive(self) -> None:
        signal = np.arange(64, dtype=np.float64) + 1.0
        spec = build_airy_spectrum(signal, dataset_id="EDP-SCADA-v2", source_sha256="c" * 64)
        assert spec.total_energy > 0

    def test_node_energies_sum_to_total_energy(self) -> None:
        rng = np.random.default_rng(99)
        signal = rng.standard_normal(128)
        spec = build_airy_spectrum(
            signal, dataset_id="ESA-AD-v2", source_sha256="d" * 64, n_scales=32
        )
        node_sum = sum(n.energy for n in spec.nodes)
        assert abs(node_sum - spec.total_energy) < 1e-6

    def test_config_parameters_stored(self) -> None:
        signal = np.ones(32)
        spec = build_airy_spectrum(
            signal,
            dataset_id="ESA-AD-v2",
            source_sha256="e" * 64,
            beta=3.0,
            gamma=3.0,
        )
        assert spec.config.beta == 3.0
        assert spec.config.gamma == 3.0
        assert spec.config.time_bandwidth_product == pytest.approx(3.0, rel=1e-6)

    def test_sha256_stored(self) -> None:
        signal = np.ones(32)
        sha = "f" * 64
        spec = build_airy_spectrum(signal, dataset_id="ESA-AD-v2", source_sha256=sha)
        assert spec.source_sha256 == sha

    def test_centre_frequencies_decrease_with_scale(self) -> None:
        """Higher scales → lower centre frequencies."""
        signal = np.arange(128, dtype=np.float64)
        spec = build_airy_spectrum(
            signal,
            dataset_id="ESA-AD-v2",
            source_sha256="g" * 64,
            n_scales=16,
        )
        freqs = [n.centre_frequency for n in spec.nodes]
        # Frequencies should be monotonically decreasing
        for i in range(len(freqs) - 1):
            assert freqs[i] > freqs[i + 1]

    def test_each_node_is_airy_scale_node(self) -> None:
        signal = np.arange(64, dtype=np.float64)
        spec = build_airy_spectrum(signal, dataset_id="ESA-AD-v2", source_sha256="h" * 64)
        for node in spec.nodes:
            assert isinstance(node, AiryScaleNode)

    def test_config_is_airy_wavelet_config(self) -> None:
        signal = np.arange(64, dtype=np.float64)
        spec = build_airy_spectrum(signal, dataset_id="ESA-AD-v2", source_sha256="i" * 64)
        assert isinstance(spec.config, AiryWaveletConfig)

    def test_dataset_id_propagated(self) -> None:
        for did in ("ESA-AD-v2", "EDP-SCADA-v2"):
            signal = np.arange(32, dtype=np.float64)
            spec = build_airy_spectrum(
                signal,
                dataset_id=did,
                source_sha256="j" * 64,
            )
            assert spec.dataset_id == did


# ---------------------------------------------------------------------------
# Airy Spectral Divergence
# ---------------------------------------------------------------------------


class TestAirySpectralDivergence:
    """KL and JS divergence between Airy scalogram spectra."""

    def _make_spectrum(
        self,
        signal: np.ndarray,
        dataset_id: DatasetId = "ESA-AD-v2",
    ) -> AiryScalogramSpectrum:
        return build_airy_spectrum(
            signal,
            dataset_id=dataset_id,
            source_sha256="k" * 64,
            n_scales=16,
        )

    def test_identical_signals_zero_divergence(self) -> None:
        signal = np.arange(64, dtype=np.float64)
        ref = self._make_spectrum(signal)
        test = self._make_spectrum(signal)
        result = airy_spectral_divergence(ref, test)
        assert isinstance(result, SpectralDivergenceScore)
        assert result.kl_divergence < 1e-10
        assert result.js_divergence < 1e-10

    def test_different_signals_positive_divergence(self) -> None:
        rng = np.random.default_rng(42)
        ref = self._make_spectrum(rng.standard_normal(64))
        test = self._make_spectrum(rng.standard_normal(64) * 10)
        result = airy_spectral_divergence(ref, test)
        assert result.js_divergence > 0

    def test_js_bounded(self) -> None:
        """Jensen-Shannon divergence should be in [0, ln2]."""
        rng = np.random.default_rng(7)
        ref = self._make_spectrum(rng.standard_normal(64))
        test = self._make_spectrum(rng.exponential(2.0, 64))
        result = airy_spectral_divergence(ref, test)
        assert 0 <= result.js_divergence <= math.log(2.0) + 1e-10

    def test_rejects_different_domains(self) -> None:
        s1 = self._make_spectrum(np.ones(64), dataset_id="ESA-AD-v2")
        s2 = self._make_spectrum(np.ones(64), dataset_id="EDP-SCADA-v2")
        with pytest.raises(ValueError, match="[Dd]omain"):
            airy_spectral_divergence(s1, s2)

    def test_dominant_band_valid_index(self) -> None:
        rng = np.random.default_rng(13)
        ref = self._make_spectrum(rng.standard_normal(64))
        test = self._make_spectrum(rng.standard_normal(64) + 5)
        result = airy_spectral_divergence(ref, test)
        assert 0 <= result.dominant_anomaly_band < 16  # n_scales=16

    def test_returns_same_type_as_haar(self) -> None:
        """Must produce SpectralDivergenceScore for downstream compatibility."""
        rng = np.random.default_rng(1)
        ref = self._make_spectrum(rng.standard_normal(64))
        test = self._make_spectrum(rng.standard_normal(64))
        result = airy_spectral_divergence(ref, test)
        assert isinstance(result, SpectralDivergenceScore)
        # Has all required fields
        assert hasattr(result, "kl_divergence")
        assert hasattr(result, "js_divergence")
        assert hasattr(result, "n_subbands")
        assert hasattr(result, "reference_sha256")
        assert hasattr(result, "test_sha256")

    def test_provenance_hashes_differ_for_different_inputs(self) -> None:
        rng = np.random.default_rng(42)
        s1 = self._make_spectrum(rng.standard_normal(64))
        s2 = self._make_spectrum(rng.standard_normal(64))
        s3 = self._make_spectrum(rng.standard_normal(64) * 5)
        r1 = airy_spectral_divergence(s1, s2)
        r2 = airy_spectral_divergence(s1, s3)
        assert r1.test_sha256 != r2.test_sha256


# ---------------------------------------------------------------------------
# GMW vs Haar Comparative Properties
# ---------------------------------------------------------------------------


class TestGMWvsHaar:
    """Comparative tests demonstrating GMW superiority for complex signals."""

    def test_airy_detects_frequency_shift(self) -> None:
        """GMW should detect a subtle frequency shift that Haar may miss.

        A signal with two sinusoidal components where only the frequency
        of one component shifts slightly.
        """
        n = 256
        t = np.arange(n, dtype=np.float64)

        # Reference: f1 = 0.05, f2 = 0.15
        ref_signal = np.sin(2 * np.pi * 0.05 * t) + np.sin(2 * np.pi * 0.15 * t)
        # Test: f1 = 0.05, f2 = 0.18 (shifted)
        test_signal = np.sin(2 * np.pi * 0.05 * t) + np.sin(2 * np.pi * 0.18 * t)

        ref_spec = build_airy_spectrum(
            ref_signal,
            dataset_id="ESA-AD-v2",
            source_sha256="m" * 64,
            n_scales=32,
        )
        test_spec = build_airy_spectrum(
            test_signal,
            dataset_id="ESA-AD-v2",
            source_sha256="n" * 64,
            n_scales=32,
        )
        result = airy_spectral_divergence(ref_spec, test_spec)
        # Should detect the shift
        assert result.js_divergence > 0.001

    def test_more_scales_than_haar_bands(self) -> None:
        """GMW provides continuous frequency resolution vs Haar's dyadic."""
        signal = np.arange(128, dtype=np.float64)
        airy_spec = build_airy_spectrum(
            signal,
            dataset_id="ESA-AD-v2",
            source_sha256="o" * 64,
            n_scales=64,
        )
        # 64 scales vs Haar's 2^4 = 16 sub-bands (at typical depth=4)
        assert len(airy_spec.nodes) == 64

    def test_airy_provides_instantaneous_frequency(self) -> None:
        """GMW nodes have mean_instantaneous_frequency: Haar nodes don't."""
        signal = np.arange(64, dtype=np.float64)
        spec = build_airy_spectrum(
            signal,
            dataset_id="ESA-AD-v2",
            source_sha256="p" * 64,
        )
        for node in spec.nodes:
            assert hasattr(node, "mean_instantaneous_frequency")
            # Should be a finite number
            assert math.isfinite(node.mean_instantaneous_frequency)


class TestAuditCalibrationFixes:
    """Regression tests for the December 2026 audit fixes."""

    def test_reflect_padding_removes_wraparound(self) -> None:
        from sovereign_ops.spectral import airy_cwt

        n = 256
        ramp = np.linspace(0.0, 10.0, n)  # a jump between end and start if wrapped
        scales = np.array([4.0])
        circular = np.abs(airy_cwt(ramp, scales, padding="none")[0])
        padded = np.abs(airy_cwt(ramp, scales, padding="reflect")[0])
        assert padded[:8].max() < 0.2 * circular[:8].max()

    def test_default_max_scale_fits_inside_signal(self) -> None:
        from sovereign_ops.spectral import airy_cone_of_influence, build_airy_spectrum

        rng = np.random.default_rng(1)
        sig = rng.standard_normal(512)
        spec = build_airy_spectrum(sig, dataset_id="ESA-AD-v2", source_sha256="0" * 64)
        largest = spec.config.max_scale
        assert 2 * airy_cone_of_influence(largest) <= len(sig) // 2 + 2
        assert all(node.coefficient_count >= len(sig) // 2 - 2 for node in spec.nodes)

    def test_pvalue_is_uniformish_under_nominal_and_small_under_change(self) -> None:
        from sovereign_ops.spectral import airy_divergence_pvalue

        rng = np.random.default_rng(11)
        t = np.arange(4096) / 64.0
        history = np.sin(2 * np.pi * 2.0 * t) + 0.5 * rng.standard_normal(len(t))
        tt = np.arange(256) / 64.0
        nominal = np.sin(2 * np.pi * 2.0 * tt) + 0.5 * rng.standard_normal(256)
        shifted = np.sin(2 * np.pi * 5.0 * tt) + 0.5 * rng.standard_normal(256)
        p_nom = airy_divergence_pvalue(history, nominal, dataset_id="ESA-AD-v2", seed=3)
        p_shift = airy_divergence_pvalue(history, shifted, dataset_id="ESA-AD-v2", seed=3)
        assert p_nom.p_value > 0.05
        assert p_shift.p_value <= 0.02
        assert p_shift.observed_js_divergence > p_shift.null_median_js_divergence


class TestAiryNullMissingData:
    """Audit round 3: null windows must obey the scored-window gap rule."""

    def test_null_uses_only_observed_windows(self) -> None:
        from sovereign_ops.spectral import AiryNullModel

        rng = np.random.default_rng(0)
        n, w = 4000, 64
        x = rng.standard_normal(n)
        valid = np.ones(n, dtype=bool)
        valid[2000:3500] = False  # long gap in the null half
        x_filled = x.copy()
        x_filled[2000:3500] = np.linspace(x[1999], x[3500], 1500)
        m = AiryNullModel(x_filled, w, n_null=50, seed=1, valid=valid)
        # observed null stretch is [1500, 2000) of the null half; up to 12 of
        # 64 samples may be gap-filled, so starts 1488..1936 are eligible
        assert m.n_null_candidates == 1936 - 1488 + 1

    def test_rejects_history_without_valid_reference(self) -> None:
        from sovereign_ops.spectral import AiryNullModel

        x = np.random.default_rng(1).standard_normal(1000)
        valid = np.zeros(1000, dtype=bool)
        with pytest.raises(ValueError):
            AiryNullModel(x, 64, n_null=10, valid=valid)

    def test_valid_length_must_match(self) -> None:
        from sovereign_ops.spectral import AiryNullModel

        x = np.random.default_rng(2).standard_normal(1000)
        with pytest.raises(ValueError):
            AiryNullModel(x, 64, n_null=10, valid=np.ones(999, dtype=bool))
