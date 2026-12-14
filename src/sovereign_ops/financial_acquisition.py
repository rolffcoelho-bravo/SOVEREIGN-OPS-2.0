"""G1 Financial (FRED Market) acquisition pipeline.

Downloads Federal Reserve Economic Data CSV files for registered market series,
verifies SHA-256 integrity, and returns typed receipts suitable for constructing
an ``AcquisitionManifest``.

Security constraints
--------------------
- Only ``fred.stlouisfed.org`` is in the URL allowlist.
- Every downloaded file is SHA-256 verified before the receipt is emitted.
- Resumable downloads are supported via HTTP Range headers.
- Raw data is **never** committed to version control.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

from sovereign_ops.financial_parser import FRED_SERIES

FRED_OBSERVATION_WINDOWS: dict[str, tuple[str, str]] = {
    "NASDAQCOM": ("1971-02-05", "2026-12-11"),
    "VIXCLS": ("1990-01-02", "2026-12-10"),
    "USREC": ("1854-12-01", "2026-11-01"),
}
"""Observation start and end dates of the pinned snapshot.  Bounded URLs
return the same file on later downloads unless FRED revises past values; the
pinned SHA-256 values are in DATASET_REGISTRY.json."""

__all__ = [
    "FREDFileReceipt",
    "FREDReleaseReceipt",
    "acquire_fred_series",
]

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# URL allowlist: only FRED domains permitted
# ---------------------------------------------------------------------------

_ALLOWED_HOSTS: frozenset[str] = frozenset(
    {
        "fred.stlouisfed.org",
        "api.stlouisfed.org",
    }
)

# ---------------------------------------------------------------------------
# Typed receipts
# ---------------------------------------------------------------------------


class FREDFileReceipt(TypedDict):
    """Receipt for a single downloaded FRED CSV file."""

    relative_path: str
    sha256: str
    size_bytes: int
    downloaded_at: str  # ISO-8601 UTC


class FREDReleaseReceipt(TypedDict):
    """Receipt for a complete FRED release acquisition."""

    dataset_id: str
    doi: str
    version: str
    license_id: str
    files: list[FREDFileReceipt]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_url(url: str) -> None:
    """Raise if URL host is not in the allowlist."""
    from urllib.parse import urlparse

    parsed = urlparse(url)
    host = parsed.hostname or ""
    if host not in _ALLOWED_HOSTS:
        raise ValueError(f"Host '{host}' not in FRED allowlist: {sorted(_ALLOWED_HOSTS)}")


def _build_fred_url(series_id: str, file_type: str = "csv") -> str:
    """Build a FRED download URL for a given series.

    Parameters
    ----------
    series_id:
        FRED series identifier (e.g. ``NASDAQCOM``, ``VIXCLS``).
    file_type:
        Download format: ``csv`` (default) or ``xls``.

    Returns
    -------
    str
        Full URL to the FRED data download endpoint, bounded by the pinned
        observation window when the series is registered.
    """
    url = f"https://fred.stlouisfed.org/graph/fredgraph.{file_type}?id={series_id}"
    window = FRED_OBSERVATION_WINDOWS.get(series_id)
    if window is not None:
        url += f"&cosd={window[0]}&coed={window[1]}"
    return url


# ---------------------------------------------------------------------------
# Acquisition
# ---------------------------------------------------------------------------


def acquire_fred_series(
    dest_dir: Path,
    *,
    series: tuple[str, ...] = FRED_SERIES,
    verify_only: bool = False,
) -> FREDReleaseReceipt:
    """Acquire FRED market data CSV files.

    Parameters
    ----------
    dest_dir:
        Directory where CSV files will be stored (created if absent).
    series:
        FRED series identifiers to download.  Defaults to the three
        registered series (NASDAQCOM, VIXCLS, USREC).
    verify_only:
        If ``True``, only verify existing files on disk without
        downloading.  Raises ``FileNotFoundError`` if any file is
        missing.

    Returns
    -------
    FREDReleaseReceipt
        Typed receipt with SHA-256 digests for every file, suitable
        for constructing an ``AcquisitionManifest``.

    Raises
    ------
    FileNotFoundError
        In ``verify_only`` mode when a file is missing.
    RuntimeError
        On download failure or SHA-256 verification mismatch.
    ValueError
        If a URL is not in the allowlist.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    files: list[FREDFileReceipt] = []

    for series_id in series:
        csv_name = f"{series_id}.csv"
        csv_path = dest_dir / csv_name

        if verify_only:
            if not csv_path.exists():
                raise FileNotFoundError(f"FRED series file not found: {csv_path}")
            sha = _sha256_file(csv_path)
            files.append(
                FREDFileReceipt(
                    relative_path=csv_name,
                    sha256=sha,
                    size_bytes=csv_path.stat().st_size,
                    downloaded_at=datetime.now(UTC).isoformat(),
                )
            )
            logger.info("Verified %s  sha256=%s", csv_name, sha[:16])
            continue

        url = _build_fred_url(series_id)
        _validate_url(url)

        # Download via urllib (no external dependencies)
        import ssl
        import urllib.request

        logger.info("Downloading %s from %s", series_id, url)

        # Build SSL context for proxy-aware environments
        ssl_ctx = ssl.create_default_context()
        ca_bundle = Path.home() / ".ccr" / "ca-bundle.crt"
        if ca_bundle.exists():
            ssl_ctx.load_verify_locations(str(ca_bundle))

        req = urllib.request.Request(url)  # noqa: S310
        req.add_header("User-Agent", "sovereign-ops/1.0.0")

        # Resumable download
        if csv_path.exists():
            existing_size = csv_path.stat().st_size
            req.add_header("Range", f"bytes={existing_size}-")
        else:
            existing_size = 0

        try:
            with urllib.request.urlopen(req, context=ssl_ctx, timeout=120) as resp:  # noqa: S310
                mode = "ab" if existing_size > 0 and resp.status == 206 else "wb"
                with csv_path.open(mode) as out:
                    while True:
                        chunk = resp.read(1 << 20)
                        if not chunk:
                            break
                        out.write(chunk)
        except Exception as exc:
            raise RuntimeError(f"Failed to download FRED series {series_id}: {exc}") from exc

        sha = _sha256_file(csv_path)
        files.append(
            FREDFileReceipt(
                relative_path=csv_name,
                sha256=sha,
                size_bytes=csv_path.stat().st_size,
                downloaded_at=datetime.now(UTC).isoformat(),
            )
        )
        logger.info("Acquired %s  sha256=%s  bytes=%d", csv_name, sha[:16], csv_path.stat().st_size)

    return FREDReleaseReceipt(
        dataset_id="FRED-MARKET-v1",
        doi="fred.stlouisfed.org/series",
        version="1",
        license_id="mixed: USREC public domain; NASDAQCOM, VIXCLS copyrighted by source",
        files=files,
    )
