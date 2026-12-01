"""Interfaces only. Implementations and acquisition belong to G1.

Domain adapter protocols enforce type-level isolation: no ESA output
can enter an EDP decision envelope, no financial evidence can flow into
a cybersecurity pipeline.  This is a compile-time guarantee verified
by ``mypy --strict``.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Literal, Protocol

from sovereign_ops.contracts import (
    AcquisitionManifest,
    DataQualityReport,
    DatasetId,
    TelemetryPoint,
)


class DomainAdapter(Protocol):
    @property
    def dataset_id(self) -> DatasetId: ...

    def inspect(self, root: Path, manifest: AcquisitionManifest) -> DataQualityReport:
        """Verify source bytes, rights, identity, and schema before reporting quality."""
        ...

    def iter_points(self, root: Path, manifest: AcquisitionManifest) -> Iterator[TelemetryPoint]:
        """Reject unverified bytes and unsupported permissions before emitting any point."""
        ...


class ESAAdapter(DomainAdapter, Protocol):
    """Aerospace domain: ESA Spacecraft Anomaly Dataset v2."""

    @property
    def dataset_id(self) -> Literal["ESA-AD-v2"]: ...


class EDPAdapter(DomainAdapter, Protocol):
    """Energy domain: EDP Wind Turbine SCADA v2."""

    @property
    def dataset_id(self) -> Literal["EDP-SCADA-v2"]: ...


class FinancialAdapter(DomainAdapter, Protocol):
    """Financial domain: Federal Reserve Economic Data market series."""

    @property
    def dataset_id(self) -> Literal["FRED-MARKET-v1"]: ...


class CyberAdapter(DomainAdapter, Protocol):
    """Defense domain: CICIDS-2017 network intrusion dataset."""

    @property
    def dataset_id(self) -> Literal["CICIDS-2017"]: ...
