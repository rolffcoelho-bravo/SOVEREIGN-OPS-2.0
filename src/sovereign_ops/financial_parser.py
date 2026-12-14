"""G2 Financial (FRED Market) adapter: structural audit and market data parsing.

Reads CSV files containing Federal Reserve Economic Data market series,
validates them against the declared FRED schema, and emits ``TelemetryPoint``
contracts with derived features (log returns, realized volatility).

It expects vendor-style CSVs with ``date`` and ``close`` (optionally open,
high, low, volume) columns.  FRED's own graph CSV (``observation_date,<ID>``)
is read by ``scripts/research/prepare_real_data.py``, which produces the
published real-data results; this engineering adapter is not used for them.

The parser never downloads data: it operates on files already acquired and
verified by the G1 acquisition pipeline.  Source integrity is enforced by
requiring a valid ``AcquisitionManifest`` whose SHA-256 is threaded into every
quality report and telemetry point.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from sovereign_ops.contracts import (
    AcquisitionManifest,
    DataQualityReport,
    TelemetryPoint,
    TimeWindow,
)
from sovereign_ops.schemas import (
    FRED_MARKET_SCHEMA,
    ColumnDtype,
    ColumnSpec,
    ColumnViolation,
    DatasetSchema,
    SchemaConformanceReport,
    ViolationSeverity,
)

__all__ = [
    "FRED_SERIES",
    "FinancialMarketParser",
]

# ---------------------------------------------------------------------------
# Domain constants
# ---------------------------------------------------------------------------

FRED_SERIES: tuple[str, ...] = ("NASDAQCOM", "VIXCLS", "USREC")
"""FRED series registered in DATASET_REGISTRY.json (FRED-MARKET-v1)."""

VOLATILITY_WINDOW = 20
"""Rolling window for realized volatility (trading days)."""

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _sha256_bytes(data: bytes) -> str:
    """Return lowercase hex SHA-256 of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def _parse_date(value: str) -> datetime | None:
    """Parse a YYYY-MM-DD or ISO-8601 date string to timezone-aware datetime."""
    stripped = value.strip()
    if not stripped:
        return None
    try:
        dt = datetime.fromisoformat(stripped)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    except (ValueError, TypeError):
        return None


def _coerce_float(value: str) -> float | None:
    """Parse a float value, returning None for empty, '.', or sentinel strings."""
    stripped = value.strip()
    if not stripped or stripped == "." or stripped.lower() in ("nan", "na", "null", "none", ""):
        return None
    try:
        f = float(stripped)
        return f if math.isfinite(f) else None
    except (ValueError, TypeError):
        return None


def _validate_column(
    spec: ColumnSpec,
    values: list[str],
    total_rows: int,
) -> list[ColumnViolation]:
    """Validate a column's values against its specification."""
    violations: list[ColumnViolation] = []
    null_sentinels = ("nan", "na", "null", "none", ".")
    null_count = sum(1 for v in values if not v.strip() or v.strip().lower() in null_sentinels)

    if not spec.nullable and null_count > 0:
        violations.append(
            ColumnViolation(
                column=spec.name,
                violation_type="UNEXPECTED_NULLS",
                severity=ViolationSeverity.ERROR,
                expected="no null values",
                observed=f"{null_count}/{total_rows} null",
                affected_rows=null_count,
            )
        )

    if spec.dtype in (ColumnDtype.FLOAT64, ColumnDtype.INT64) and (
        spec.min_value is not None or spec.max_value is not None
    ):
        range_violations = 0
        for v in values:
            parsed = _coerce_float(v)
            if parsed is None:
                continue
            if spec.min_value is not None and parsed < spec.min_value:
                range_violations += 1
            elif spec.max_value is not None and parsed > spec.max_value:
                range_violations += 1
        if range_violations > 0:
            if spec.min_value is not None and spec.max_value is not None:
                bound_desc = f"[{spec.min_value}, {spec.max_value}]"
            elif spec.min_value is not None:
                bound_desc = f">= {spec.min_value}"
            else:
                bound_desc = f"<= {spec.max_value}"
            violations.append(
                ColumnViolation(
                    column=spec.name,
                    violation_type="RANGE_VIOLATION",
                    severity=ViolationSeverity.WARNING,
                    expected=bound_desc,
                    observed=f"{range_violations} out-of-range values",
                    affected_rows=range_violations,
                )
            )

    if spec.dtype == ColumnDtype.DATETIME:
        bad_dt = sum(1 for v in values if v.strip() and _parse_date(v) is None)
        if bad_dt > 0:
            violations.append(
                ColumnViolation(
                    column=spec.name,
                    violation_type="DTYPE_MISMATCH",
                    severity=ViolationSeverity.ERROR,
                    expected="YYYY-MM-DD date",
                    observed=f"{bad_dt} unparseable dates",
                    affected_rows=bad_dt,
                )
            )
    elif spec.dtype == ColumnDtype.FLOAT64:
        bad_float = 0
        for v in values:
            stripped = v.strip()
            if stripped and stripped != "." and stripped.lower() not in null_sentinels:
                try:
                    float(stripped)
                except ValueError:
                    bad_float += 1
        if bad_float > 0:
            violations.append(
                ColumnViolation(
                    column=spec.name,
                    violation_type="DTYPE_MISMATCH",
                    severity=ViolationSeverity.ERROR,
                    expected="float64",
                    observed=f"{bad_float} non-numeric values",
                    affected_rows=bad_float,
                )
            )

    return violations


# ---------------------------------------------------------------------------
# Derived feature computation
# ---------------------------------------------------------------------------


def _compute_log_returns(closes: list[float | None]) -> list[float | None]:
    """Compute log returns from a series of close prices."""
    returns: list[float | None] = [None]
    for i in range(1, len(closes)):
        prev, curr = closes[i - 1], closes[i]
        if prev is not None and curr is not None and prev > 0 and curr > 0:
            returns.append(math.log(curr / prev))
        else:
            returns.append(None)
    return returns


def _compute_realized_volatility(
    log_returns: list[float | None],
    window: int = VOLATILITY_WINDOW,
) -> list[float | None]:
    """Compute annualised realized volatility over a rolling window."""
    result: list[float | None] = []
    for i in range(len(log_returns)):
        if i < window:
            result.append(None)
            continue
        window_vals: list[float] = [
            v for j in range(i - window + 1, i + 1) if (v := log_returns[j]) is not None
        ]
        if len(window_vals) < window // 2:
            result.append(None)
            continue
        mean = sum(window_vals) / len(window_vals)
        variance = sum((v - mean) ** 2 for v in window_vals) / len(window_vals)
        result.append(math.sqrt(variance * 252))  # annualised
    return result


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


class FinancialMarketParser:
    """Structural parser for FRED Market Data v1.

    Implements the ``FinancialAdapter`` protocol:

    - ``dataset_id`` → ``"FRED-MARKET-v1"``
    - ``inspect(root, manifest)`` → ``DataQualityReport``
    - ``iter_points(root, manifest)`` → ``Iterator[TelemetryPoint]``

    Additionally exposes ``validate_csv()`` for file-level schema
    conformance reporting and emits derived features (log returns,
    realized volatility) alongside raw OHLCV signals.
    """

    @property
    def dataset_id(self) -> Literal["FRED-MARKET-v1"]:
        return "FRED-MARKET-v1"

    @staticmethod
    def _verify_file_hash(path: Path, expected_sha256: str) -> bool:
        """Verify SHA-256 of a file on disk matches the manifest."""
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest() == expected_sha256

    def _resolve_csvs(self, root: Path, manifest: AcquisitionManifest) -> list[tuple[Path, str]]:
        """Resolve CSV files from manifest, returning (path, sha256) pairs."""
        result: list[tuple[Path, str]] = []
        for entry in manifest.files:
            if entry.relative_path.endswith(".csv"):
                csv_path = root / entry.relative_path
                if csv_path.exists():
                    result.append((csv_path, entry.sha256))
        return result

    def validate_csv(
        self,
        csv_content: str,
        file_id: str,
        schema: DatasetSchema | None = None,
    ) -> SchemaConformanceReport:
        """Validate a CSV string against the FRED Market schema."""
        schema = schema or FRED_MARKET_SCHEMA
        reader = csv.DictReader(io.StringIO(csv_content))
        fieldnames: list[str] = list(reader.fieldnames or [])
        rows = list(reader)
        total_rows = len(rows)

        violations: list[ColumnViolation] = []
        expected_names = {spec.name for spec in schema.columns}

        for spec in schema.columns:
            if spec.name not in fieldnames:
                violations.append(
                    ColumnViolation(
                        column=spec.name,
                        violation_type="MISSING_COLUMN",
                        severity=ViolationSeverity.ERROR,
                        expected="present",
                        observed="missing",
                    )
                )

        if schema.strict_columns:
            for col_name in fieldnames:
                if col_name not in expected_names:
                    violations.append(
                        ColumnViolation(
                            column=col_name,
                            violation_type="EXTRA_COLUMN",
                            severity=ViolationSeverity.INFO,
                            expected="not present",
                            observed="present",
                        )
                    )

        for spec in schema.columns:
            if spec.name in fieldnames:
                col_values = [row.get(spec.name, "") for row in rows]
                violations.extend(_validate_column(spec, col_values, total_rows))

        has_errors = any(v.severity == ViolationSeverity.ERROR for v in violations)

        return SchemaConformanceReport(
            dataset_id=schema.dataset_id,
            file_id=file_id,
            schema_sha256=schema.sha256_digest(),
            total_columns_expected=len(schema.columns),
            total_columns_found=len(fieldnames),
            total_rows=total_rows,
            violations=tuple(violations),
            conforms=not has_errors,
        )

    def inspect(self, root: Path, manifest: AcquisitionManifest) -> DataQualityReport:
        """Inspect CSV files and produce a quality report.

        Raises
        ------
        ValueError
            If the manifest's dataset_id doesn't match, or no data found.
        FileNotFoundError
            If a manifest-referenced CSV is missing from disk.
        RuntimeError
            If a file's SHA-256 does not match the manifest.
        """
        if manifest.dataset_id != self.dataset_id:
            raise ValueError(f"Manifest dataset_id '{manifest.dataset_id}' != '{self.dataset_id}'")

        csvs = self._resolve_csvs(root, manifest)
        if not csvs:
            raise FileNotFoundError("No CSV files found in manifest")

        total_rows = 0
        total_missing = 0
        total_values = 0
        seen_rows: set[str] = set()
        duplicate_count = 0
        issues: list[str] = []
        timestamps: list[datetime] = []

        for csv_path, expected_sha in csvs:
            if not csv_path.exists():
                raise FileNotFoundError(f"CSV file not found: {csv_path}")

            if not self._verify_file_hash(csv_path, expected_sha):
                raise RuntimeError(
                    f"SHA-256 mismatch for {csv_path.name}: source integrity compromised"
                )

            raw_bytes = csv_path.read_bytes()
            csv_text = raw_bytes.decode("utf-8", errors="replace")
            reader = csv.DictReader(io.StringIO(csv_text))

            for row in reader:
                total_rows += 1
                row_key = "|".join(f"{k}={v}" for k, v in sorted(row.items()))

                if row_key in seen_rows:
                    duplicate_count += 1
                else:
                    seen_rows.add(row_key)

                for _key, value in row.items():
                    total_values += 1
                    if not value.strip() or value.strip() == ".":
                        total_missing += 1

                ts = row.get("date") or row.get("Date")
                if ts:
                    dt = _parse_date(ts)
                    if dt is not None:
                        timestamps.append(dt)

        if total_rows == 0:
            raise ValueError("No data rows found across CSV files")

        missing_fraction = total_missing / total_values if total_values > 0 else 0.0

        if timestamps:
            min_ts = min(timestamps)
            max_ts = max(timestamps)
            if max_ts <= min_ts:
                from datetime import timedelta

                max_ts = min_ts + timedelta(seconds=1)
            window = TimeWindow(start=min_ts, end=max_ts)
        else:
            anchor = manifest.files[0]
            from datetime import timedelta

            window = TimeWindow(
                start=anchor.downloaded_at,
                end=anchor.downloaded_at + timedelta(seconds=1),
            )
            issues.append("No parseable dates found: window derived from manifest")

        return DataQualityReport(
            dataset_id=self.dataset_id,
            source_manifest_sha256=manifest.sha256_digest(),
            window=window,
            rows=total_rows,
            missing_fraction=round(missing_fraction, 6),
            duplicate_rows=duplicate_count,
            issues=tuple(issues),
        )

    def iter_points(
        self,
        root: Path,
        manifest: AcquisitionManifest,
    ) -> Iterator[TelemetryPoint]:
        """Yield ``TelemetryPoint`` contracts from all CSV files.

        Emits raw OHLCV signals plus derived features:
        - ``log_return``: log(Close_t / Close_{t-1})
        - ``realized_vol``: annualised realized volatility (20-day window)

        Raises
        ------
        ValueError
            If the manifest's dataset_id doesn't match.
        RuntimeError
            If a file's SHA-256 does not match the manifest.
        """
        if manifest.dataset_id != self.dataset_id:
            raise ValueError(f"Manifest dataset_id '{manifest.dataset_id}' != '{self.dataset_id}'")

        for csv_path, expected_sha in self._resolve_csvs(root, manifest):
            if not self._verify_file_hash(csv_path, expected_sha):
                raise RuntimeError(
                    f"SHA-256 mismatch for {csv_path.name}: source integrity compromised"
                )

            raw_bytes = csv_path.read_bytes()
            file_sha = _sha256_bytes(raw_bytes)
            csv_text = raw_bytes.decode("utf-8", errors="replace")
            reader = csv.DictReader(io.StringIO(csv_text))
            rows = list(reader)

            # Derive series identifier from filename
            series_id = csv_path.stem  # e.g. NASDAQCOM, VIXCLS

            # Collect close prices for derived features
            dates: list[datetime] = []
            closes: list[float | None] = []
            raw_rows: list[dict[str, str]] = []

            for row in rows:
                dt = _parse_date(row.get("date", "") or row.get("Date", ""))
                if dt is None:
                    continue
                dates.append(dt)
                closes.append(_coerce_float(row.get("close", "") or row.get("Close", "")))
                raw_rows.append(row)

            log_returns = _compute_log_returns(closes)
            realized_vols = _compute_realized_volatility(log_returns)

            # Emit raw signals and derived features
            # Map signal_id -> (primary_key, fallback_key) for case-insensitive CSV
            _SIGNAL_MAP: tuple[tuple[str, str, str], ...] = (
                ("close", "Close", "close"),
                ("open", "Open", "open"),
                ("high", "High", "high"),
                ("low", "Low", "low"),
                ("volume", "Volume", "volume"),
                ("adj_close", "AdjClose", "adjclose"),
            )

            for i, (dt, row) in enumerate(zip(dates, raw_rows, strict=True)):
                for sig, primary, fallback in _SIGNAL_MAP:
                    val = _coerce_float(row.get(primary, "") or row.get(fallback, ""))
                    yield TelemetryPoint(
                        dataset_id=self.dataset_id,
                        asset_id=series_id,
                        signal_id=sig,
                        observed_at=dt,
                        value=val,
                        unit="USD" if sig != "volume" else "shares",
                        source_sha256=file_sha,
                    )

                # Derived: log return
                if log_returns[i] is not None:
                    yield TelemetryPoint(
                        dataset_id=self.dataset_id,
                        asset_id=series_id,
                        signal_id="log_return",
                        observed_at=dt,
                        value=log_returns[i],
                        unit="ratio",
                        source_sha256=file_sha,
                    )

                # Derived: realized volatility
                if realized_vols[i] is not None:
                    yield TelemetryPoint(
                        dataset_id=self.dataset_id,
                        asset_id=series_id,
                        signal_id="realized_vol",
                        observed_at=dt,
                        value=realized_vols[i],
                        unit="annualised",
                        source_sha256=file_sha,
                    )
