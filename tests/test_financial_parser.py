"""Tests for the OHLC market parser (financial domain; seeded fixtures)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from sovereign_ops.contracts import AcquiredFile, AcquisitionManifest
from sovereign_ops.financial_parser import FinancialMarketParser
from sovereign_ops.schemas import MARKET_OHLC_SCHEMA, ViolationSeverity

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_csv(
    rows: list[dict[str, str]],
    columns: tuple[str, ...] = ("Date", "Open", "High", "Low", "Close", "Volume", "AdjClose"),
) -> str:
    """Build a CSV string from row dicts."""
    header = ",".join(columns)
    lines = [header]
    for row in rows:
        lines.append(",".join(row.get(c, "") for c in columns))
    return "\n".join(lines) + "\n"


def _sample_csv() -> str:
    """Return a small valid OHLC market CSV."""

    def _row(
        d: str,
        o: str,
        h: str,
        lo: str,
        c: str,
        v: str,
    ) -> dict[str, str]:
        return {
            "Date": d,
            "Open": o,
            "High": h,
            "Low": lo,
            "Close": c,
            "Volume": v,
            "AdjClose": c,
        }

    return _make_csv(
        [
            _row("2024-01-02", "4745.21", "4793.30", "4729.44", "4769.83", "3245000000"),
            _row("2024-01-03", "4765.12", "4771.09", "4699.70", "4704.81", "3567000000"),
            _row("2024-01-04", "4699.55", "4729.08", "4682.11", "4688.68", "3412000000"),
            _row("2024-01-05", "4683.73", "4714.22", "4679.44", "4697.24", "3302000000"),
            _row("2024-01-08", "4705.12", "4764.17", "4703.09", "4763.54", "3689000000"),
        ]
    )


# ---------------------------------------------------------------------------
# Protocol compliance
# ---------------------------------------------------------------------------


class TestProtocol:
    """Verify FinancialMarketParser implements FinancialAdapter."""

    def test_dataset_id(self) -> None:
        parser = FinancialMarketParser()
        assert parser.dataset_id == "UST-NBER-v1"


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


class TestValidateCsv:
    """CSV schema conformance checks."""

    def test_valid_csv_conforms(self) -> None:
        parser = FinancialMarketParser()
        report = parser.validate_csv(_sample_csv(), "nasdaqcom.csv")
        assert report.conforms is True
        assert report.dataset_id == "UST-NBER-v1"
        assert report.total_rows == 5

    def test_missing_date_column(self) -> None:
        csv_data = "Close,Volume\n100.0,1000\n"
        parser = FinancialMarketParser()
        report = parser.validate_csv(csv_data, "bad.csv")
        assert report.conforms is False
        missing = [v for v in report.violations if v.violation_type == "MISSING_COLUMN"]
        col_names = {v.column for v in missing}
        assert "Date" in col_names

    def test_bad_date_format(self) -> None:
        hdr = "Date,Open,High,Low,Close,Volume,AdjClose"
        csv_data = f"{hdr}\nnot-a-date,99,101,98,100.0,1000,100.0\n"
        parser = FinancialMarketParser()
        report = parser.validate_csv(csv_data, "bad_date.csv")
        assert report.conforms is False
        dtype_violations = [v for v in report.violations if v.violation_type == "DTYPE_MISMATCH"]
        assert len(dtype_violations) > 0

    def test_dot_sentinel(self) -> None:
        """'.' marks missing values: Volume is nullable."""
        csv_data = "Date,Open,High,Low,Close,Volume,AdjClose\n2024-01-02,99,101,98,100.0,.,100.0\n"
        parser = FinancialMarketParser()
        report = parser.validate_csv(csv_data, "dot_missing.csv")
        # Volume is nullable, so '.' should not cause an error
        errors = [v for v in report.violations if v.severity == ViolationSeverity.ERROR]
        vol_errors = [e for e in errors if e.column == "Volume"]
        assert len(vol_errors) == 0

    def test_negative_volume_range_violation(self) -> None:
        hdr = "Date,Open,High,Low,Close,Volume,AdjClose"
        csv_data = f"{hdr}\n2024-01-02,99,101,98,100.0,-500,100.0\n"
        parser = FinancialMarketParser()
        report = parser.validate_csv(csv_data, "neg_vol.csv")
        range_v = [v for v in report.violations if v.violation_type == "RANGE_VIOLATION"]
        assert len(range_v) > 0

    def test_schema_sha256_deterministic(self) -> None:
        """Schema digest must be repeatable."""
        digest_a = MARKET_OHLC_SCHEMA.sha256_digest()
        digest_b = MARKET_OHLC_SCHEMA.sha256_digest()
        assert digest_a == digest_b
        assert len(digest_a) == 64


# ---------------------------------------------------------------------------
# Derived features
# ---------------------------------------------------------------------------


class TestDerivedFeatures:
    """Verify log return and realized volatility computation."""

    def test_iter_points_emits_raw_signals(self, tmp_path: object) -> None:
        """Raw signals should be emitted for each row."""
        import hashlib
        from pathlib import Path

        root = Path(str(tmp_path))
        csv_text = _sample_csv()
        csv_bytes = csv_text.encode("utf-8")
        sha = hashlib.sha256(csv_bytes).hexdigest()

        csv_file = root / "NASDAQCOM.csv"
        csv_file.write_bytes(csv_bytes)

        now = datetime.now(tz=UTC)
        manifest = AcquisitionManifest(
            dataset_id="UST-NBER-v1",
            version="1",
            doi="home.treasury.gov/daily-treasury-rates",
            license_id="public-domain",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=(
                AcquiredFile(
                    relative_path="NASDAQCOM.csv",
                    size_bytes=len(csv_bytes),
                    sha256=sha,
                    source_url="https://example.org/market/NASDAQCOM",  # type: ignore[arg-type]
                    downloaded_at=now,
                ),
            ),
        )

        parser = FinancialMarketParser()
        points = list(parser.iter_points(root, manifest))

        # Should have raw signals + derived signals
        raw_ids = ("close", "open", "high", "low", "volume")
        raw_sigs = {p.signal_id for p in points if p.signal_id in raw_ids}
        assert "close" in raw_sigs
        assert "volume" in raw_sigs

        # Log returns should be present (n-1 for n rows)
        lr_points = [p for p in points if p.signal_id == "log_return"]
        assert len(lr_points) == 4  # 5 rows -> 4 log returns

    def test_iter_points_log_return_values(self, tmp_path: object) -> None:
        """Log return values should be mathematically correct."""
        import hashlib
        import math
        from pathlib import Path

        root = Path(str(tmp_path))
        csv_text = _make_csv(
            [
                {"Date": "2024-01-02", "Close": "100.0"},
                {"Date": "2024-01-03", "Close": "110.0"},
            ]
        )
        csv_bytes = csv_text.encode("utf-8")
        sha = hashlib.sha256(csv_bytes).hexdigest()

        csv_file = root / "TEST.csv"
        csv_file.write_bytes(csv_bytes)

        now = datetime.now(tz=UTC)
        manifest = AcquisitionManifest(
            dataset_id="UST-NBER-v1",
            version="1",
            doi="home.treasury.gov/daily-treasury-rates",
            license_id="public-domain",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=(
                AcquiredFile(
                    relative_path="TEST.csv",
                    size_bytes=len(csv_bytes),
                    sha256=sha,
                    source_url="https://example.org/market/TEST",  # type: ignore[arg-type]
                    downloaded_at=now,
                ),
            ),
        )

        parser = FinancialMarketParser()
        points = list(parser.iter_points(root, manifest))
        lr_points = [p for p in points if p.signal_id == "log_return"]
        assert len(lr_points) == 1
        expected = math.log(110.0 / 100.0)
        assert lr_points[0].value is not None
        assert abs(lr_points[0].value - expected) < 1e-6

    def test_iter_points_provenance(self, tmp_path: object) -> None:
        """Every point must carry a valid SHA-256 source hash."""
        import hashlib
        from pathlib import Path

        root = Path(str(tmp_path))
        csv_text = _sample_csv()
        csv_bytes = csv_text.encode("utf-8")
        sha = hashlib.sha256(csv_bytes).hexdigest()

        csv_file = root / "NASDAQCOM.csv"
        csv_file.write_bytes(csv_bytes)

        now = datetime.now(tz=UTC)
        manifest = AcquisitionManifest(
            dataset_id="UST-NBER-v1",
            version="1",
            doi="home.treasury.gov/daily-treasury-rates",
            license_id="public-domain",
            rights_review_reference="docs/RIGHTS_REVIEW.md",
            files=(
                AcquiredFile(
                    relative_path="NASDAQCOM.csv",
                    size_bytes=len(csv_bytes),
                    sha256=sha,
                    source_url="https://example.org/market/NASDAQCOM",  # type: ignore[arg-type]
                    downloaded_at=now,
                ),
            ),
        )

        parser = FinancialMarketParser()
        for point in parser.iter_points(root, manifest):
            assert len(point.source_sha256) == 64
            assert point.dataset_id == "UST-NBER-v1"


class TestTreasuryAcquisitionVerification:
    """acquire_treasury_yields rejects files that differ from the registry."""

    def test_verify_only_rejects_tampered_file(self, tmp_path: Path) -> None:
        import hashlib
        import json

        from sovereign_ops.financial_acquisition import acquire_treasury_yields

        good = b"Date,10 Yr\n01/02/1990,7.94\n"
        registry = {
            "datasets": [
                {
                    "id": "UST-NBER-v1",
                    "files": [
                        {
                            "name": "y.csv",
                            "role": "treasury_yields",
                            "source_url": "https://home.treasury.gov/x.csv",
                            "sha256": hashlib.sha256(good).hexdigest(),
                        }
                    ],
                }
            ]
        }
        reg = tmp_path / "registry.json"
        reg.write_text(json.dumps(registry))
        data = tmp_path / "data"
        data.mkdir()
        (data / "y.csv").write_bytes(good)
        receipt = acquire_treasury_yields(data, verify_only=True, registry_path=reg)
        assert receipt["files"][0]["sha256"] == hashlib.sha256(good).hexdigest()
        (data / "y.csv").write_bytes(good + b"01/03/1990,9.99\n")
        with pytest.raises(RuntimeError, match="mismatch"):
            acquire_treasury_yields(data, verify_only=True, registry_path=reg)

    def test_rejects_hosts_outside_allowlist(self) -> None:
        from sovereign_ops.financial_acquisition import _validate_url

        with pytest.raises(ValueError):
            _validate_url("https://fred.stlouisfed.org/graph/fredgraph.csv?id=X")


def test_nber_reference_file_is_tracked_and_matches_registry() -> None:
    import hashlib
    import json

    root = Path(__file__).resolve().parents[1]
    registry = json.loads((root / "DATASET_REGISTRY.json").read_text(encoding="utf-8"))
    entry = next(d for d in registry["datasets"] if d["id"] == "UST-NBER-v1")
    label_file = next(f for f in entry["files"] if f["role"] == "labels")
    path = root / label_file["repository_path"]
    assert path.is_file()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == label_file["sha256"]
    rows = path.read_text(encoding="utf-8").splitlines()
    assert rows[0] == "peak_month,trough_month"
    assert "1990-07,1991-03" in rows and "2020-02,2020-04" in rows
