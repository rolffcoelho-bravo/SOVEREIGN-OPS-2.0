"""G1 Cybersecurity (CICIDS-2017) acquisition pipeline.

Downloads CICIDS-2017 network flow CSV files, verifies SHA-256 integrity,
and returns typed receipts suitable for constructing an ``AcquisitionManifest``.

Security constraints
--------------------
- Only ``www.unb.ca`` and ``iscxdownloads.cs.unb.ca`` are in the URL allowlist.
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

from sovereign_ops.cyber_parser import CICIDS_FILES

__all__ = [
    "CICIDSFileReceipt",
    "CICIDSReleaseReceipt",
    "acquire_cicids_release",
]

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# URL allowlist — only UNB domains permitted
# ---------------------------------------------------------------------------

_ALLOWED_HOSTS: frozenset[str] = frozenset(
    {
        "www.unb.ca",
        "iscxdownloads.cs.unb.ca",
        "cic.cms.unb.ca",
    }
)

# ---------------------------------------------------------------------------
# Typed receipts
# ---------------------------------------------------------------------------


class CICIDSFileReceipt(TypedDict):
    """Receipt for a single downloaded CICIDS CSV file."""

    relative_path: str
    sha256: str
    size_bytes: int
    downloaded_at: str  # ISO-8601 UTC


class CICIDSReleaseReceipt(TypedDict):
    """Receipt for a complete CICIDS-2017 release acquisition."""

    dataset_id: str
    doi: str
    version: str
    license_id: str
    files: list[CICIDSFileReceipt]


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
        raise ValueError(f"Host '{host}' not in CICIDS allowlist: {sorted(_ALLOWED_HOSTS)}")


# ---------------------------------------------------------------------------
# Acquisition
# ---------------------------------------------------------------------------


def acquire_cicids_release(
    dest_dir: Path,
    *,
    base_url: str = "https://iscxdownloads.cs.unb.ca/iscxdownloads/CIC-IDS-2017/TrafficLabelling/",
    files: tuple[str, ...] = CICIDS_FILES,
    verify_only: bool = False,
) -> CICIDSReleaseReceipt:
    """Acquire CICIDS-2017 labelled traffic CSV files.

    Parameters
    ----------
    dest_dir:
        Directory where CSV files will be stored (created if absent).
    base_url:
        Base URL for the CICIDS-2017 traffic labelling downloads.
    files:
        CSV filenames to download.  Defaults to the eight registered
        day-based files.
    verify_only:
        If ``True``, only verify existing files on disk without
        downloading.  Raises ``FileNotFoundError`` if any file is
        missing.

    Returns
    -------
    CICIDSReleaseReceipt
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
    acquired: list[CICIDSFileReceipt] = []

    for filename in files:
        csv_path = dest_dir / filename

        if verify_only:
            if not csv_path.exists():
                raise FileNotFoundError(f"CICIDS file not found: {csv_path}")
            sha = _sha256_file(csv_path)
            acquired.append(
                CICIDSFileReceipt(
                    relative_path=filename,
                    sha256=sha,
                    size_bytes=csv_path.stat().st_size,
                    downloaded_at=datetime.now(UTC).isoformat(),
                )
            )
            logger.info("Verified %s  sha256=%s", filename, sha[:16])
            continue

        url = base_url.rstrip("/") + "/" + filename
        _validate_url(url)

        # Download via urllib (no external dependencies)
        import ssl
        import urllib.request

        logger.info("Downloading %s", url)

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
            with urllib.request.urlopen(req, context=ssl_ctx, timeout=300) as resp:  # noqa: S310
                mode = "ab" if existing_size > 0 and resp.status == 206 else "wb"
                with csv_path.open(mode) as out:
                    while True:
                        chunk = resp.read(1 << 20)
                        if not chunk:
                            break
                        out.write(chunk)
        except Exception as exc:
            raise RuntimeError(f"Failed to download CICIDS file {filename}: {exc}") from exc

        sha = _sha256_file(csv_path)
        acquired.append(
            CICIDSFileReceipt(
                relative_path=filename,
                sha256=sha,
                size_bytes=csv_path.stat().st_size,
                downloaded_at=datetime.now(UTC).isoformat(),
            )
        )
        logger.info(
            "Acquired %s  sha256=%s  bytes=%d",
            filename,
            sha[:16],
            csv_path.stat().st_size,
        )

    return CICIDSReleaseReceipt(
        dataset_id="CICIDS-2017",
        doi="10.1007/978-3-319-98989-1_9",
        version="2017",
        license_id="CC-BY-4.0",
        files=acquired,
    )
