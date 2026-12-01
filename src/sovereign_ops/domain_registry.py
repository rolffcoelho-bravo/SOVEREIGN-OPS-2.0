"""Central domain registry for DARP multi-sector pipeline configurations.

The registry encodes the metadata, default thresholds, and spectral
parameters for each supported domain.  Pipeline orchestration consults
the registry to load the correct adapter, decision policy, and spectral
configuration without hard-coding domain-specific logic.

Sectors
-------
- **Aerospace** (ESA-AD-v2): Spacecraft housekeeping telemetry.
- **Energy** (EDP-SCADA-v2): Wind turbine SCADA signals.
- **Financial** (FRED-MARKET-v1): Market regime detection from
  macroeconomic time series.
- **Defense** (CICIDS-2017): Network intrusion detection from flow
  features.

Each ``DomainConfig`` is a frozen Pydantic contract, ensuring that
pipeline configurations are immutable and hashable once constructed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from sovereign_ops.contracts import Contract, DatasetId, Fraction, Identifier

__all__ = [
    "DomainConfig",
    "SpectralConfig",
    "DecisionThresholds",
    "DOMAIN_REGISTRY",
    "get_domain_config",
]


# ---------------------------------------------------------------------------
# Spectral analysis configuration
# ---------------------------------------------------------------------------


class SpectralConfig(Contract):
    """Frozen spectral analysis parameters for a single domain.

    ``wavelet_beta`` and ``wavelet_gamma`` control the GMW family:
    beta=3, gamma=3 selects the Airy wavelet (default and recommended).
    ``n_scales`` sets the CWT scale resolution.
    ``jsd_reference_window`` defines the normal-regime reference length
    in number of observations.
    """

    wavelet_beta: float = 3.0
    wavelet_gamma: float = 3.0
    n_scales: int = Field(default=32, ge=4, le=256)
    jsd_reference_window: int = Field(default=500, ge=50)
    renyi_alpha_grid: tuple[float, ...] = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)
    entropy_bins: int = Field(default=64, ge=8, le=512)


# ---------------------------------------------------------------------------
# Decision policy thresholds
# ---------------------------------------------------------------------------


class DecisionThresholds(Contract):
    """Frozen decision-envelope thresholds for a single domain.

    Priority order: BLOCK > DEGRADE > ABSTAIN > ALERT > INVESTIGATE.
    """

    min_coverage: Fraction = 0.80
    min_f1: Fraction = 0.60
    alert_confidence: Fraction = 0.85
    investigate_confidence: Fraction = 0.50
    max_missing_fraction: Fraction = 0.10
    abstention_rate_ceiling: Fraction = 0.40
    conformal_significance: Fraction = 0.05


# ---------------------------------------------------------------------------
# Domain configuration
# ---------------------------------------------------------------------------


class DomainConfig(Contract):
    """Complete frozen configuration for a single DARP domain.

    Encapsulates metadata, spectral parameters, decision thresholds,
    and domain-specific pipeline options.  The registry maps each
    ``DatasetId`` to exactly one ``DomainConfig``.
    """

    dataset_id: DatasetId
    sector: Literal["aerospace", "energy", "financial", "defense"]
    display_name: Identifier
    description: str
    doi: Identifier
    license_id: Identifier
    version: Identifier

    # Source metadata
    source_url: str
    file_format: Literal["csv", "xlsx", "zip"]
    expected_size_mb: float = Field(ge=0)

    # Pipeline parameters
    spectral: SpectralConfig = SpectralConfig()
    thresholds: DecisionThresholds = DecisionThresholds()

    # Domain-specific feature set
    primary_signals: tuple[Identifier, ...]
    derived_signals: tuple[Identifier, ...]

    # ASRD regime detection
    cusum_drift: float = Field(default=0.5, ge=0)
    cusum_threshold: float = Field(default=4.0, ge=0)
    regime_min_cluster_size: int = Field(default=10, ge=2)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


_AEROSPACE_CONFIG = DomainConfig(
    dataset_id="ESA-AD-v2",
    sector="aerospace",
    display_name="ESA Spacecraft Telemetry",
    description=(
        "Multi-mission spacecraft housekeeping telemetry from the European "
        "Space Agency Anomaly Dataset v2.  Covers 3 missions with thermal, "
        "power, and attitude control subsystems."
    ),
    doi="10.5281/zenodo.15237121",
    license_id="CC-BY-3.0-IGO",
    version="2",
    source_url="https://zenodo.org/records/15237121",
    file_format="zip",
    expected_size_mb=11600.0,
    spectral=SpectralConfig(
        n_scales=64,
        jsd_reference_window=1000,
    ),
    thresholds=DecisionThresholds(
        min_coverage=0.85,
        min_f1=0.65,
        alert_confidence=0.90,
        investigate_confidence=0.55,
        max_missing_fraction=0.05,
    ),
    primary_signals=("temperature", "voltage", "current", "wheel_speed"),
    derived_signals=("thermal_gradient", "power_ratio", "attitude_residual"),
    cusum_drift=0.3,
    cusum_threshold=5.0,
    regime_min_cluster_size=20,
)


_ENERGY_CONFIG = DomainConfig(
    dataset_id="EDP-SCADA-v2",
    sector="energy",
    display_name="EDP Wind Turbine SCADA",
    description=(
        "10-minute SCADA readings from 4 wind turbines in the EDP "
        "Wind Turbine dataset v2.  Includes power output, wind speed, "
        "nacelle temperatures, and confirmed failure events."
    ),
    doi="10.17632/zjxjnjp3xs.2",
    license_id="CC-BY-4.0",
    version="2",
    source_url="https://data.mendeley.com/datasets/zjxjnjp3xs/2",
    file_format="xlsx",
    expected_size_mb=188.8,
    spectral=SpectralConfig(
        n_scales=48,
        jsd_reference_window=720,
    ),
    thresholds=DecisionThresholds(
        min_coverage=0.80,
        min_f1=0.60,
        alert_confidence=0.85,
        investigate_confidence=0.50,
        max_missing_fraction=0.10,
    ),
    primary_signals=("active_power", "wind_speed", "nacelle_temp", "rotor_speed"),
    derived_signals=("power_curve_residual", "thermal_delta", "capacity_factor"),
    cusum_drift=0.5,
    cusum_threshold=4.0,
    regime_min_cluster_size=15,
)


_FINANCIAL_CONFIG = DomainConfig(
    dataset_id="FRED-MARKET-v1",
    sector="financial",
    display_name="FRED Market Regime Data",
    description=(
        "Daily macroeconomic and market time series from the Federal "
        "Reserve Economic Data (FRED) system.  Series: S&P 500 index, "
        "CBOE Volatility Index (VIX), Federal Funds Rate (DFF), and "
        "10-Year Treasury Constant Maturity Rate (DGS10)."
    ),
    doi="fred.stlouisfed.org/series",
    license_id="public-domain",
    version="1",
    source_url="https://fred.stlouisfed.org/",
    file_format="csv",
    expected_size_mb=5.0,
    spectral=SpectralConfig(
        n_scales=32,
        jsd_reference_window=252,  # ~1 trading year
        entropy_bins=32,
    ),
    thresholds=DecisionThresholds(
        min_coverage=0.75,
        min_f1=0.55,
        alert_confidence=0.80,
        investigate_confidence=0.45,
        max_missing_fraction=0.15,  # market holidays create gaps
        abstention_rate_ceiling=0.50,  # financial data is noisier
        conformal_significance=0.05,
    ),
    primary_signals=("close", "volume", "vix", "fed_funds_rate", "treasury_10y"),
    derived_signals=("log_return", "realized_volatility", "volume_ratio", "yield_spread"),
    cusum_drift=0.8,
    cusum_threshold=3.5,
    regime_min_cluster_size=10,
)


_DEFENSE_CONFIG = DomainConfig(
    dataset_id="CICIDS-2017",
    sector="defense",
    display_name="CICIDS-2017 Network Intrusion",
    description=(
        "Network flow features from the Canadian Institute for "
        "Cybersecurity Intrusion Detection Systems dataset (2017).  "
        "Covers 5 days of normal and attack traffic including DDoS, "
        "port scans, brute force, web attacks, and infiltration."
    ),
    doi="10.1007/978-3-319-98989-1_9",
    license_id="CC-BY-4.0",
    version="2017",
    source_url="https://www.unb.ca/cic/datasets/ids-2017.html",
    file_format="csv",
    expected_size_mb=6500.0,
    spectral=SpectralConfig(
        n_scales=32,
        jsd_reference_window=5000,  # more samples needed for network data
        entropy_bins=128,
    ),
    thresholds=DecisionThresholds(
        min_coverage=0.90,  # defense requires high coverage
        min_f1=0.70,
        alert_confidence=0.92,  # high confidence needed for threat alerts
        investigate_confidence=0.60,
        max_missing_fraction=0.05,
        abstention_rate_ceiling=0.30,
        conformal_significance=0.03,  # tighter significance for security
    ),
    primary_signals=(
        "flow_bytes_per_s",
        "flow_packets_per_s",
        "flow_duration",
        "flow_iat_mean",
        "fwd_packets",
        "bwd_packets",
    ),
    derived_signals=("packet_ratio", "flow_intensity", "iat_cv"),
    cusum_drift=0.4,
    cusum_threshold=4.5,
    regime_min_cluster_size=25,
)


DOMAIN_REGISTRY: dict[str, DomainConfig] = {
    "ESA-AD-v2": _AEROSPACE_CONFIG,
    "EDP-SCADA-v2": _ENERGY_CONFIG,
    "FRED-MARKET-v1": _FINANCIAL_CONFIG,
    "CICIDS-2017": _DEFENSE_CONFIG,
}
"""Maps each registered ``DatasetId`` to its frozen ``DomainConfig``."""


def get_domain_config(dataset_id: DatasetId) -> DomainConfig:
    """Retrieve the frozen configuration for a registered domain.

    Raises
    ------
    KeyError
        If ``dataset_id`` is not in the registry.
    """
    if dataset_id not in DOMAIN_REGISTRY:
        msg = f"Unknown dataset_id: {dataset_id!r}"
        raise KeyError(msg)
    return DOMAIN_REGISTRY[dataset_id]
