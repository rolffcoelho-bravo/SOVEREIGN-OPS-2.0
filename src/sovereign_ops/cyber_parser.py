"""G2 CICIDS-2017 adapter -- structural audit and network flow parsing.

Reads CSV files containing bi-directional network flow records from the
Canadian Institute for Cybersecurity IDS 2017 dataset.  Each CSV captures
one day of monitored traffic with features such as packet counts, byte
rates, inter-arrival times, and a ground-truth label (BENIGN or attack).

The parser never downloads data -- it operates on files already acquired
and verified by the acquisition pipeline.  Source integrity is enforced
by requiring a valid ``AcquisitionManifest`` whose SHA-256 is threaded
into every quality report and telemetry point.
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
    CICIDS_2017_SCHEMA,
    ColumnDtype,
    ColumnSpec,
    ColumnViolation,
    DatasetSchema,
    SchemaConformanceReport,
    ViolationSeverity,
)

__all__ = [
    "CICIDS_FILES",
    "CyberFlowParser",
    "KNOWN_LABELS",
]

# CICIDS-2017 day-based CSV files (canonical filenames)
CICIDS_FILES: tuple[str, ...] = (
    "Monday-WorkingHours.pcap_ISCX.csv",
    "Tuesday-WorkingHours.pcap_ISCX.csv",
    "Wednesday-workingHours.pcap_ISCX.csv",
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
    "Friday-WorkingHours-Morning.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
)

# CICIDS-2017 attack labels (non-exhaustive; BENIGN is the normal class)
KNOWN_LABELS: frozenset[str] = frozenset(
    {
        "BENIGN",
        "Bot",
        "DDoS",
        "DoS GoldenEye",
        "DoS Hulk",
        "DoS Slowhttptest",
        "DoS slowloris",
        "FTP-Patator",
        "Heartbleed",
        "Infiltration",
        "PortScan",
        "SSH-Patator",
        "Web Attack - Brute Force",
        "Web Attack - SQL Injection",
        "Web Attack - XSS",
    }
)


def _sha256_bytes(data: bytes) -> str:
    """Return lowercase hex SHA-256 of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def _parse_timestamp(value: str) -> datetime | None:
    """Parse CICIDS-2017 timestamp formats to timezone-aware datetime.

    Handles both ISO-8601 (``2017-07-07T10:00:00``) and the original
    DD/MM/YYYY HH:MM format used in the raw dataset.
    """
    stripped = value.strip()
    if not stripped:
        return None
    # Try ISO-8601 first
    try:
        dt = datetime.fromisoformat(stripped)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    except (ValueError, TypeError):
        pass
    # Try DD/MM/YYYY HH:MM (original CICIDS format)
    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S"):
        try:
            dt = datetime.strptime(stripped, fmt).replace(tzinfo=UTC)
            return dt
        except (ValueError, TypeError):
            continue
    return None


def _coerce_float(value: str) -> float | None:
    """Parse a float, returning None for empty, NaN, Infinity, or sentinels."""
    stripped = value.strip()
    if not stripped or stripped.lower() in ("nan", "na", "null", "none", "inf", "-inf", ""):
        return None
    try:
        f = float(stripped)
        return f if math.isfinite(f) else None
    except (ValueError, TypeError):
        return None


def _coerce_int(value: str) -> int | None:
    """Parse an integer, returning None for empty or invalid strings."""
    stripped = value.strip()
    if not stripped or stripped.lower() in ("nan", "na", "null", "none", ""):
        return None
    try:
        return int(float(stripped))
    except (ValueError, TypeError):
        return None


def _validate_column(
    spec: ColumnSpec,
    values: list[str],
    total_rows: int,
) -> list[ColumnViolation]:
    """Validate a column's values against its specification."""
    violations: list[ColumnViolation] = []
    null_sentinels = ("nan", "na", "null", "none", "inf", "-inf")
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
        bad_dt = sum(1 for v in values if v.strip() and _parse_timestamp(v) is None)
        if bad_dt > 0:
            violations.append(
                ColumnViolation(
                    column=spec.name,
                    violation_type="DTYPE_MISMATCH",
                    severity=ViolationSeverity.ERROR,
                    expected="ISO-8601 or DD/MM/YYYY HH:MM timestamp",
                    observed=f"{bad_dt} unparseable timestamps",
                    affected_rows=bad_dt,
                )
            )
    elif spec.dtype == ColumnDtype.FLOAT64:
        bad_float = 0
        for v in values:
            stripped_v = v.strip()
            if stripped_v and stripped_v.lower() not in null_sentinels:
                try:
                    float(stripped_v)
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
    elif spec.dtype == ColumnDtype.INT64:
        bad_int = 0
        for v in values:
            if v.strip() and _coerce_int(v) is None:
                bad_int += 1
        if bad_int > 0:
            violations.append(
                ColumnViolation(
                    column=spec.name,
                    violation_type="DTYPE_MISMATCH",
                    severity=ViolationSeverity.ERROR,
                    expected="int64",
                    observed=f"{bad_int} non-integer values",
                    affected_rows=bad_int,
                )
            )

    return violations


class CyberFlowParser:
    """Structural parser for CICIDS-2017 network flow data.

    Implements the ``CyberAdapter`` protocol:

    - ``dataset_id`` -> ``"CICIDS-2017"``
    - ``inspect(root, manifest)`` -> ``DataQualityReport``
    - ``iter_points(root, manifest)`` -> ``Iterator[TelemetryPoint]``

    Additionally exposes ``validate_csv()`` for file-level schema
    conformance reporting.

    The parser emits one ``TelemetryPoint`` per flow feature per row.
    Primary signals: ``flow_duration``, ``flow_bytes_per_s``,
    ``flow_packets_per_s``, ``flow_iat_mean``, ``total_fwd_packets``,
    ``total_bwd_packets``.

    Derived signals: ``packet_ratio`` (fwd/total), ``flow_intensity``
    (bytes * duration).
    """

    @property
    def dataset_id(self) -> Literal["CICIDS-2017"]:
        return "CICIDS-2017"

    def _resolve_csvs(self, root: Path, manifest: AcquisitionManifest) -> list[tuple[Path, str]]:
        """Resolve CSV files from manifest, returning (path, sha256) pairs."""
        result: list[tuple[Path, str]] = []
        for entry in manifest.files:
            if entry.relative_path.endswith(".csv"):
                csv_path = root / entry.relative_path
                if csv_path.exists():
                    result.append((csv_path, entry.sha256))
        return result

    @staticmethod
    def _verify_file_hash(path: Path, expected_sha256: str) -> bool:
        """Verify SHA-256 of a file on disk matches the manifest."""
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest() == expected_sha256

    def validate_csv(
        self,
        csv_content: str,
        file_id: str,
        schema: DatasetSchema | None = None,
    ) -> SchemaConformanceReport:
        """Validate a CSV string against the CICIDS-2017 schema."""
        schema = schema or CICIDS_2017_SCHEMA
        reader = csv.DictReader(io.StringIO(csv_content))
        fieldnames: list[str] = list(reader.fieldnames or [])
        # Strip whitespace from fieldnames (CICIDS CSVs have trailing spaces)
        fieldnames = [f.strip() for f in fieldnames]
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
                col_values = [
                    (row.get(spec.name) or row.get(f" {spec.name}") or "") for row in rows
                ]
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
                stripped = {k.strip(): v.strip() for k, v in row.items()}
                row_key = "|".join(f"{k}={v}" for k, v in sorted(stripped.items()))

                if row_key in seen_rows:
                    duplicate_count += 1
                else:
                    seen_rows.add(row_key)

                for _key, value in stripped.items():
                    total_values += 1
                    val = value.strip() if value else ""
                    if not val or val.lower() in ("nan", "inf", "-inf"):
                        total_missing += 1

                ts = stripped.get("timestamp")
                if ts:
                    dt = _parse_timestamp(ts)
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
            issues.append("No parseable timestamps found -- window derived from manifest")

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

        Primary signals emitted per row: ``flow_duration``,
        ``flow_bytes_per_s``, ``flow_packets_per_s``, ``flow_iat_mean``,
        ``total_fwd_packets``, ``total_bwd_packets``.

        Derived signals: ``packet_ratio``, ``flow_intensity``.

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

            asset_id = csv_path.stem

            for row in reader:
                stripped = {k.strip(): v.strip() for k, v in row.items()}

                ts_str = stripped.get("timestamp", "")
                observed_at = _parse_timestamp(ts_str)
                if observed_at is None:
                    continue

                label = stripped.get("label", "").strip()
                if not label:
                    continue

                primary_signals = {
                    "flow_duration": ("flow_duration", "us"),
                    "flow_bytes_per_s": ("flow_bytes_per_s", "bytes/s"),
                    "flow_packets_per_s": ("flow_packets_per_s", "pkts/s"),
                    "flow_iat_mean": ("flow_iat_mean", "us"),
                    "total_fwd_packets": ("total_fwd_packets", "packets"),
                    "total_bwd_packets": ("total_bwd_packets", "packets"),
                }

                for csv_key, (signal_id, unit) in primary_signals.items():
                    val = _coerce_float(stripped.get(csv_key, ""))
                    yield TelemetryPoint(
                        dataset_id=self.dataset_id,
                        asset_id=asset_id,
                        signal_id=signal_id,
                        observed_at=observed_at,
                        value=val,
                        unit=unit,
                        source_sha256=file_sha,
                    )

                # Derived: packet_ratio = fwd / (fwd + bwd)
                fwd = _coerce_float(stripped.get("total_fwd_packets", ""))
                bwd = _coerce_float(stripped.get("total_bwd_packets", ""))
                if fwd is not None and bwd is not None and (fwd + bwd) > 0:
                    ratio = fwd / (fwd + bwd)
                    yield TelemetryPoint(
                        dataset_id=self.dataset_id,
                        asset_id=asset_id,
                        signal_id="packet_ratio",
                        observed_at=observed_at,
                        value=round(ratio, 10),
                        unit="ratio",
                        source_sha256=file_sha,
                    )

                # Derived: flow_intensity = bytes_per_s * (duration / 1e6)
                bytes_s = _coerce_float(stripped.get("flow_bytes_per_s", ""))
                duration = _coerce_float(stripped.get("flow_duration", ""))
                if bytes_s is not None and duration is not None and duration > 0:
                    intensity = bytes_s * (duration / 1e6)
                    yield TelemetryPoint(
                        dataset_id=self.dataset_id,
                        asset_id=asset_id,
                        signal_id="flow_intensity",
                        observed_at=observed_at,
                        value=round(intensity, 6),
                        unit="bytes",
                        source_sha256=file_sha,
                    )
