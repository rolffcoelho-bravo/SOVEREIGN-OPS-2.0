"""Tests for the CICIDS-2017 (Cybersecurity) parser.

Follows the exact same structural pattern as ``test_esa_parser.py``:
synthetic CSV fixtures, manifest construction, identity / schema /
inspect / iter_points test classes.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from sovereign_ops.contracts import (
    AcquiredFile,
    AcquisitionManifest,
    DataQualityReport,
    TelemetryPoint,
)
from sovereign_ops.cyber_parser import (
    CyberFlowParser,
    _parse_timestamp,
)
from sovereign_ops.schemas import CICIDS_2017_SCHEMA

# ---------------------------------------------------------------------------
# Synthetic CSV fixtures  (lowercase column names matching schema)
# ---------------------------------------------------------------------------

GOOD_CSV = (
    "timestamp,flow_duration,total_fwd_packets,total_bwd_packets,"
    "flow_bytes_per_s,flow_packets_per_s,flow_iat_mean,label\n"
    "2024-01-02T10:00:00+00:00,1000000,50,30,5000.0,80.0,12500.0,BENIGN\n"
    "2024-01-02T10:01:00+00:00,2000000,100,20,8000.0,120.0,16666.0,BENIGN\n"
    "2024-01-02T10:02:00+00:00,500000,200,5,15000.0,400.0,2439.0,SSH-Patator\n"
)

BAD_TIMESTAMPS_CSV = (
    "timestamp,flow_duration,total_fwd_packets,total_bwd_packets,"
    "flow_bytes_per_s,flow_packets_per_s,flow_iat_mean,label\n"
    "not-a-timestamp,1000000,50,30,5000.0,80.0,12500.0,BENIGN\n"
    "2024-01-02T10:01:00+00:00,2000000,100,20,8000.0,120.0,16666.0,BENIGN\n"
)

INFINITY_CSV = (
    "timestamp,flow_duration,total_fwd_packets,total_bwd_packets,"
    "flow_bytes_per_s,flow_packets_per_s,flow_iat_mean,label\n"
    "2024-01-02T10:00:00+00:00,1000000,50,30,Infinity,NaN,12500.0,BENIGN\n"
)

MISSING_COLUMN_CSV = "timestamp,total_fwd_packets\n2024-01-02T10:00:00+00:00,50\n"

# CICIDS DD/MM/YYYY format (original raw data format)
CICIDS_FORMAT_CSV = (
    "timestamp,flow_duration,total_fwd_packets,total_bwd_packets,"
    "flow_bytes_per_s,flow_packets_per_s,flow_iat_mean,label\n"
    "03/07/2017 08:55:44,1000000,50,30,5000.0,80.0,12500.0,BENIGN\n"
    "03/07/2017 08:56:00,2000000,100,20,8000.0,120.0,16666.0,DoS Hulk\n"
)

ATTACK_CSV = (
    "timestamp,flow_duration,total_fwd_packets,total_bwd_packets,"
    "flow_bytes_per_s,flow_packets_per_s,flow_iat_mean,label\n"
    "2024-01-02T10:00:00+00:00,100,10000,2,999999.0,10000.0,10.0,DDoS\n"
    "2024-01-02T10:00:01+00:00,200,8000,1,888888.0,8000.0,12.0,DDoS\n"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_csv_fixture(
    tmp_path: Path, content: str, name: str = "Monday-WorkingHours.pcap_ISCX.csv"
) -> tuple[Path, str]:
    """Write a CSV fixture file and return (path, sha256)."""
    csv_bytes = content.encode("utf-8")
    csv_path = tmp_path / name
    csv_path.write_bytes(csv_bytes)
    return csv_path, _sha256(csv_bytes)


def _make_manifest(
    tmp_path: Path,
    files: list[tuple[str, str]],
) -> AcquisitionManifest:
    """Create a manifest from (relative_path, sha256) pairs."""
    now = datetime.now(UTC)
    _base = "https://iscxdownloads.cs.unb.ca/iscxdownloads/"
    entries: list[AcquiredFile] = []
    for rel_path, sha in files:
        full = tmp_path / rel_path
        url = f"{_base}CIC-IDS-2017/TrafficLabelling/{rel_path}"
        entries.append(
            AcquiredFile(
                source_url=url,  # type: ignore[arg-type]
                relative_path=rel_path,
                size_bytes=full.stat().st_size,
                sha256=sha,
                downloaded_at=now,
            )
        )
    return AcquisitionManifest(
        dataset_id="CICIDS-2017",
        doi="10.1007/978-3-319-98989-1_9",
        version="2017",
        license_id="CC-BY-4.0",
        rights_review_reference="docs/RIGHTS_REVIEW.md",
        files=tuple(entries),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCyberParserIdentity:
    """Parser must declare the correct dataset_id."""

    def test_dataset_id(self) -> None:
        parser = CyberFlowParser()
        assert parser.dataset_id == "CICIDS-2017"


class TestTimestampParsing:
    """CICIDS-2017 uses multiple timestamp formats."""

    def test_iso_format(self) -> None:
        dt = _parse_timestamp("2024-01-02T10:00:00+00:00")
        assert dt is not None
        assert dt.year == 2024

    def test_cicids_dd_mm_yyyy(self) -> None:
        dt = _parse_timestamp("03/07/2017 08:55:44")
        assert dt is not None
        assert dt.year == 2017

    def test_empty_string(self) -> None:
        assert _parse_timestamp("") is None

    def test_garbage(self) -> None:
        assert _parse_timestamp("not-a-timestamp") is None


class TestValidateCSV:
    """Schema conformance tests."""

    def test_good_csv_conforms(self) -> None:
        parser = CyberFlowParser()
        report = parser.validate_csv(GOOD_CSV, "Monday.csv")
        assert report.conforms is True
        assert report.total_rows == 3
        assert report.dataset_id == "CICIDS-2017"

    def test_missing_column_flagged(self) -> None:
        parser = CyberFlowParser()
        report = parser.validate_csv(MISSING_COLUMN_CSV, "missing.csv")
        missing = [v for v in report.violations if v.violation_type == "MISSING_COLUMN"]
        assert len(missing) > 0

    def test_infinity_values_handled(self) -> None:
        """CICIDS data commonly contains Infinity and NaN values."""
        parser = CyberFlowParser()
        report = parser.validate_csv(INFINITY_CSV, "inf.csv")
        # Infinity and NaN should be treated as null/missing, not dtype errors
        assert report.total_rows == 1

    def test_schema_sha256_deterministic(self) -> None:
        s1 = CICIDS_2017_SCHEMA.sha256_digest()
        s2 = CICIDS_2017_SCHEMA.sha256_digest()
        assert s1 == s2
        assert len(s1) == 64


class TestInspect:
    """Data quality inspection tests."""

    def test_inspect_good_data(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        report = parser.inspect(tmp_path, manifest)

        assert isinstance(report, DataQualityReport)
        assert report.dataset_id == "CICIDS-2017"
        assert report.rows == 3
        assert report.duplicate_rows == 0

    def test_inspect_wrong_dataset_id(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        entries = [
            AcquiredFile(
                source_url="https://zenodo.org/record/15237121/files/" + csv_path.name,  # type: ignore[arg-type]
                relative_path=csv_path.name,
                size_bytes=csv_path.stat().st_size,
                sha256=sha,
                downloaded_at=datetime.now(UTC),
            )
        ]
        manifest = AcquisitionManifest(
            dataset_id="ESA-AD-v2",
            doi="10.5281/zenodo.15237121",
            version="2",
            license_id="CC-BY-3.0-IGO",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=tuple(entries),
        )
        parser = CyberFlowParser()
        with pytest.raises(ValueError, match="dataset_id"):
            parser.inspect(tmp_path, manifest)

    def test_inspect_sha256_mismatch(self, tmp_path: Path) -> None:
        csv_path, _ = _write_csv_fixture(tmp_path, GOOD_CSV)
        fake_sha = "0" * 64
        now = datetime.now(UTC)
        manifest = AcquisitionManifest(
            dataset_id="CICIDS-2017",
            doi="10.1007/978-3-319-98989-1_9",
            version="2017",
            license_id="CC-BY-4.0",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=(
                AcquiredFile(
                    source_url="https://iscxdownloads.cs.unb.ca/x.csv",  # type: ignore[arg-type]
                    relative_path=csv_path.name,
                    size_bytes=csv_path.stat().st_size,
                    sha256=fake_sha,
                    downloaded_at=now,
                ),
            ),
        )
        parser = CyberFlowParser()
        with pytest.raises(RuntimeError, match="SHA-256"):
            parser.inspect(tmp_path, manifest)

    def test_inspect_missing_file(self, tmp_path: Path) -> None:
        now = datetime.now(UTC)
        manifest = AcquisitionManifest(
            dataset_id="CICIDS-2017",
            doi="10.1007/978-3-319-98989-1_9",
            version="2017",
            license_id="CC-BY-4.0",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=(
                AcquiredFile(
                    source_url="https://iscxdownloads.cs.unb.ca/x.csv",  # type: ignore[arg-type]
                    relative_path="nonexistent.csv",
                    size_bytes=100,
                    sha256="a" * 64,
                    downloaded_at=now,
                ),
            ),
        )
        parser = CyberFlowParser()
        with pytest.raises(FileNotFoundError):
            parser.inspect(tmp_path, manifest)

    def test_inspect_threads_manifest_sha(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        report = parser.inspect(tmp_path, manifest)
        assert report.source_manifest_sha256 == manifest.sha256_digest()

    def test_inspect_bad_timestamps_still_works(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, BAD_TIMESTAMPS_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        report = parser.inspect(tmp_path, manifest)
        assert report.rows == 2

    def test_inspect_cicids_format_timestamps(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, CICIDS_FORMAT_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        report = parser.inspect(tmp_path, manifest)
        assert report.rows == 2


class TestIterPoints:
    """Telemetry point emission tests."""

    def test_iter_points_yields_telemetry(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        assert len(points) > 0
        assert all(isinstance(p, TelemetryPoint) for p in points)
        assert all(p.dataset_id == "CICIDS-2017" for p in points)

    def test_iter_points_has_raw_signals(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        signal_ids = {p.signal_id for p in points}
        assert "flow_bytes_per_s" in signal_ids
        assert "flow_packets_per_s" in signal_ids
        assert "flow_iat_mean" in signal_ids
        assert "flow_duration" in signal_ids

    def test_iter_points_has_derived_signals(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        signal_ids = {p.signal_id for p in points}
        assert "packet_ratio" in signal_ids
        assert "flow_intensity" in signal_ids

    def test_iter_points_source_sha_threaded(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        file_sha = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        assert all(p.source_sha256 == file_sha for p in points)

    def test_iter_points_skips_bad_timestamps(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, BAD_TIMESTAMPS_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        timestamps = {p.observed_at for p in points}
        assert len(timestamps) == 1

    def test_iter_points_wrong_dataset_raises(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        entries = [
            AcquiredFile(
                source_url="https://zenodo.org/record/15237121/files/" + csv_path.name,  # type: ignore[arg-type]
                relative_path=csv_path.name,
                size_bytes=csv_path.stat().st_size,
                sha256=sha,
                downloaded_at=datetime.now(UTC),
            )
        ]
        manifest = AcquisitionManifest(
            dataset_id="ESA-AD-v2",
            doi="10.5281/zenodo.15237121",
            version="2",
            license_id="CC-BY-3.0-IGO",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=tuple(entries),
        )
        parser = CyberFlowParser()
        with pytest.raises(ValueError, match="dataset_id"):
            list(parser.iter_points(tmp_path, manifest))

    def test_iter_points_attack_traffic(self, tmp_path: Path) -> None:
        """DDoS traffic: high fwd packets, low bwd -> high packet_ratio."""
        csv_path, sha = _write_csv_fixture(tmp_path, ATTACK_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        # Packet ratio = fwd / (fwd + bwd):
        # First flow: 10000 / (10000 + 2) ~ 0.9998
        ratio_points = [p for p in points if p.signal_id == "packet_ratio"]
        assert len(ratio_points) > 0
        assert any(p.value is not None and p.value > 0.99 for p in ratio_points)

    def test_iter_points_asset_id_from_filename(self, tmp_path: Path) -> None:
        csv_path, sha = _write_csv_fixture(tmp_path, GOOD_CSV)
        manifest = _make_manifest(tmp_path, [(csv_path.name, sha)])
        parser = CyberFlowParser()
        points = list(parser.iter_points(tmp_path, manifest))

        asset_ids = {p.asset_id for p in points}
        assert "Monday-WorkingHours.pcap_ISCX" in asset_ids
