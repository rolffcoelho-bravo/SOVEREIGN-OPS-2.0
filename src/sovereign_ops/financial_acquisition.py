"""G1 Financial (UST-NBER-v1) acquisition pipeline.

Downloads the US Treasury Daily Par Yield Curve Rates, one CSV per calendar
year, from ``home.treasury.gov`` and checks every file against the SHA-256
pinned for it in ``DATASET_REGISTRY.json``.  A file whose digest differs is
rejected, so a receipt is only returned for the exact bytes the published
results were computed from.

The NBER business cycle dates used as labels are a small table committed to
the repository (``reference/nber_business_cycle_dates.csv``); they are
checked against the registry by ``scripts/research/prepare_real_data.py``.

Security constraints
--------------------
- Only ``home.treasury.gov`` is in the URL allowlist; the final URL after
  redirects is checked too.
- Every file is SHA-256 verified against the registry before the receipt is
  emitted; a mismatch raises ``RuntimeError``.
- Raw data is never committed to version control.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlparse

__all__ = [
    "TREASURY_DATASET_ID",
    "TreasuryFileReceipt",
    "TreasuryReleaseReceipt",
    "acquire_treasury_yields",
    "pinned_treasury_files",
]

logger = logging.getLogger(__name__)

TREASURY_DATASET_ID = "UST-NBER-v1"

_ALLOWED_HOSTS: frozenset[str] = frozenset({"home.treasury.gov"})

_DEFAULT_REGISTRY = Path(__file__).resolve().parents[2] / "DATASET_REGISTRY.json"


class TreasuryFileReceipt(TypedDict):
    """Receipt for one verified Treasury CSV file."""

    relative_path: str
    sha256: str
    size_bytes: int
    verified_at: str  # ISO-8601 UTC


class TreasuryReleaseReceipt(TypedDict):
    """Receipt for the verified Treasury files of UST-NBER-v1."""

    dataset_id: str
    source_identifier: str  # the Treasury data have no DOI
    version: str
    license_id: str
    files: list[TreasuryFileReceipt]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_url(url: str) -> None:
    host = urlparse(url).hostname or ""
    if host not in _ALLOWED_HOSTS:
        raise ValueError(f"Host '{host}' not in allowlist: {sorted(_ALLOWED_HOSTS)}")


def pinned_treasury_files(registry_path: Path | None = None) -> list[dict[str, str]]:
    """Name, source URL and pinned SHA-256 of every registered Treasury file."""
    registry = json.loads((registry_path or _DEFAULT_REGISTRY).read_text(encoding="utf-8"))
    for dataset in registry["datasets"]:
        if dataset["id"] == TREASURY_DATASET_ID:
            return [
                {"name": f["name"], "source_url": f["source_url"], "sha256": f["sha256"]}
                for f in dataset["files"]
                if f.get("role") == "treasury_yields"
            ]
    raise KeyError(f"{TREASURY_DATASET_ID} is not in the registry")


def _download(url: str, path: Path) -> None:
    import ssl
    import urllib.request

    _validate_url(url)
    ssl_ctx = ssl.create_default_context()
    req = urllib.request.Request(url)  # noqa: S310 -- host checked against the allowlist
    req.add_header("User-Agent", "sovereign-ops")
    tmp = path.with_suffix(path.suffix + ".part")
    try:
        with urllib.request.urlopen(req, context=ssl_ctx, timeout=120) as resp:  # noqa: S310
            _validate_url(resp.geturl())  # a redirect must stay on an allowed host
            tmp.write_bytes(resp.read())
    except Exception as exc:
        raise RuntimeError(f"Failed to download {url}: {exc}") from exc
    tmp.replace(path)


def acquire_treasury_yields(
    dest_dir: Path,
    *,
    verify_only: bool = False,
    registry_path: Path | None = None,
) -> TreasuryReleaseReceipt:
    """Download (or only verify) the pinned Treasury par-yield CSVs.

    Parameters
    ----------
    dest_dir:
        Directory for the CSV files (created if absent).
    verify_only:
        If ``True``, verify files already on disk without downloading;
        ``FileNotFoundError`` if one is missing.
    registry_path:
        Alternative registry file (tests).

    Raises
    ------
    RuntimeError
        On download failure or when a file's SHA-256 differs from the pinned
        value.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    files: list[TreasuryFileReceipt] = []
    for entry in pinned_treasury_files(registry_path):
        path = dest_dir / entry["name"]
        if verify_only:
            if not path.exists():
                raise FileNotFoundError(f"Treasury file not found: {path}")
        elif not path.exists() or _sha256_file(path) != entry["sha256"]:
            logger.info("Downloading %s", entry["name"])
            _download(entry["source_url"], path)
        sha = _sha256_file(path)
        if sha != entry["sha256"]:
            raise RuntimeError(
                f"SHA-256 mismatch for {entry['name']}: expected the pinned registry value"
            )
        files.append(
            TreasuryFileReceipt(
                relative_path=entry["name"],
                sha256=sha,
                size_bytes=path.stat().st_size,
                verified_at=datetime.now(UTC).isoformat(),
            )
        )
    return TreasuryReleaseReceipt(
        dataset_id=TREASURY_DATASET_ID,
        source_identifier="home.treasury.gov/daily-treasury-rates",
        version="1",
        license_id="Treasury: US government work; NBER dates: copy with attribution",
        files=files,
    )
