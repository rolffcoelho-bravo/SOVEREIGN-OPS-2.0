#!/usr/bin/env python3
"""Build the reproducible Zenodo archive for the current SOVEREIGN OPS version.

The archive contains every file tracked by Git (source, tests, scripts,
configuration, documentation, reference tables, results, figures, examples,
notebooks, R package), so that every link in README.md resolves inside the
archive.  Raw datasets are not tracked and are never included; the archive's
REPRODUCE.md explains how to download and verify them.

Usage:
    uv run --locked python scripts/build_zenodo_zip.py
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tomllib
import zipfile
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VERSION = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())["project"]["version"]
ARCHIVE_DIR = f"sovereign-ops-2.0-v{VERSION}"
ARCHIVE_PREFIX = f"{ARCHIVE_DIR}/"

# Tracked paths left out of the archive: CI configuration only.
EXCLUDE_PREFIXES = (".github/",)


def collect_files() -> list[Path]:
    """Every Git-tracked file except CI configuration."""
    git = shutil.which("git")
    if git is None:
        raise RuntimeError("git is required to list the tracked files")
    listing = subprocess.run(  # noqa: S603 -- fixed read-only git command, no shell
        [git, "ls-files", "-z"], cwd=REPO_ROOT, check=True, capture_output=True, text=True
    )
    files = []
    for rel in sorted(p for p in listing.stdout.split("\0") if p):
        if rel.startswith(EXCLUDE_PREFIXES):
            continue
        fp = REPO_ROOT / rel
        if fp.is_file():
            files.append(fp)
    return files


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(files: list[Path]) -> dict:  # type: ignore[type-arg]
    """Build a JSON manifest of archive contents."""
    entries = []
    for fp in files:
        rel = str(fp.relative_to(REPO_ROOT))
        entries.append(
            {
                "path": rel,
                "size_bytes": fp.stat().st_size,
                "sha256": sha256_file(fp),
            }
        )

    return {
        "archive": f"sovereign-ops-2.0-v{VERSION}-zenodo.zip",
        "version": VERSION,
        "built_at": datetime.now(UTC).isoformat(),
        "file_count": len(entries),
        "total_size_bytes": sum(e["size_bytes"] for e in entries),
        "files": entries,
    }


def _build_reproduce_instructions() -> str:
    return f"""\
# Reproducing SOVEREIGN OPS 2.0 v{VERSION}

## Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/) 0.13.6 or later

## Software checks

```bash
unzip sovereign-ops-2.0-v{VERSION}-zenodo.zip
cd {ARCHIVE_DIR}/
uv sync --locked
uv run --locked pytest
uv run --locked ruff check .
uv run --locked mypy
```

(`scripts/verify.py` and the secret scan need a Git checkout; use the
GitHub repository for those.)

## Real-data results

This archive does not contain raw datasets. Download them and verify them
against `DATASET_REGISTRY.json` as described in `REPRODUCING.md` (Step 5):

| Sector    | Dataset                                | Folder               |
|-----------|----------------------------------------|----------------------|
| Aerospace | ESA Anomaly Dataset v2, Mission 1      | `data/raw/esa/`      |
| Energy    | EDP Onshore Wind Farm SCADA v2         | `data/raw/edp-v2/`   |
| Financial | US Treasury par yields 1990-2025       | `data/raw/treasury/` |

Sources: DOI 10.5281/zenodo.15237121 (ESA), DOI 10.17632/zjxjnjp3xs.2 (EDP),
home.treasury.gov (Treasury; one URL per year in the registry).

The NBER business cycle dates used as financial labels are included in
`reference/`. Then run `scripts/research/prepare_real_data.py`,
`scripts/research/run_darp_real_validation.py` and
`scripts/research/render_results.py` as shown in `REPRODUCING.md`.

Results of releases up to 2.1.4 are withdrawn; read `CORRECTIONS.md`.
Current results are in `results/darp_real_validation.md`.

## Citation

See `CITATION.cff`.
"""


def main() -> None:
    """Build the Zenodo ZIP archive."""
    archive_name = f"sovereign-ops-2.0-v{VERSION}-zenodo.zip"
    out_dir = REPO_ROOT / "dist"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / archive_name

    files = collect_files()

    # Count by category
    src_count = sum(1 for f in files if str(f.relative_to(REPO_ROOT)).startswith("src/"))
    test_count = sum(1 for f in files if str(f.relative_to(REPO_ROOT)).startswith("tests/"))
    doc_count = sum(1 for f in files if str(f.relative_to(REPO_ROOT)).startswith("docs/"))

    print(f"Building Zenodo archive: {archive_name}")
    print(f"  Including {len(files)} files")
    print(f"    src/     : {src_count} modules")
    print(f"    tests/   : {test_count} test files")
    print(f"    docs/    : {doc_count} documentation files")
    print()

    # Build archive
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fp in files:
            rel = str(fp.relative_to(REPO_ROOT))
            arcname = ARCHIVE_PREFIX + rel
            zf.write(fp, arcname)

        # Generate and include manifest
        manifest = build_manifest(files)
        manifest_json = json.dumps(manifest, indent=2)
        zf.writestr(
            ARCHIVE_PREFIX + "MANIFEST.json",
            manifest_json,
        )

        # Include reproduction instructions
        reproduce_md = _build_reproduce_instructions()
        zf.writestr(
            ARCHIVE_PREFIX + "REPRODUCE.md",
            reproduce_md,
        )

    size_mb = out_path.stat().st_size / (1024 * 1024)
    archive_sha = sha256_file(out_path)

    print(f"Archive: {out_path}")
    print(f"Size:    {size_mb:.2f} MB")
    print(f"SHA-256: {archive_sha}")
    print(f"Files:   {len(files)} + MANIFEST.json + REPRODUCE.md")
    print()
    print("Upload this archive as a new version of concept DOI 10.5281/zenodo.24364517;")
    print("Zenodo assigns the version DOI.")


if __name__ == "__main__":
    main()
