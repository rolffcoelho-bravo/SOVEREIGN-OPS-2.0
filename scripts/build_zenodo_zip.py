#!/usr/bin/env python3
"""Build the reproducible Zenodo archive for SOVEREIGN OPS 2.0 v1.0.0.

Creates a self-contained ZIP archive containing everything a reviewer
or replicator needs:
  - Full source code (src/, tests/, scripts/)
  - Configuration (pyproject.toml, uv.lock, configs/)
  - Documentation (README.md, LICENSE, CITATION.cff, docs/)
  - Dataset registry with DOI-pinned provenance
  - Pre-built Python wheel
  - Docker deployment stack
  - R package wrapper

Usage:
    python scripts/build_zenodo_zip.py
"""

from __future__ import annotations

import hashlib
import json
import tomllib
import zipfile
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VERSION = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())["project"]["version"]
ARCHIVE_PREFIX = f"sovereign-ops-2.0-v{VERSION}/"

# Directories to include recursively
INCLUDE_DIRS = [
    "src",
    "tests",
    "scripts",
    "docs",
    "configs",
    "results",
    "paper",
    "r_package",
    "dist",
    "docker",
]

# Top-level files to include
INCLUDE_FILES = [
    "pyproject.toml",
    "uv.lock",
    "README.md",
    "CORRECTIONS.md",
    "LICENSE",
    "CITATION.cff",
    "DATASET_REGISTRY.json",
    "Dockerfile",
    "docker-compose.yml",
    ".dockerignore",
    ".env.example",
    "Makefile",
    ".zenodo.json",
]

# Patterns to always exclude
EXCLUDE_PREFIXES = (
    ".git/",
    ".venv/",
    ".mypy_cache/",
    ".ruff_cache/",
    ".pytest_cache/",
    "__pycache__/",
    ".github/",
    "data/",
    "evidence/",
)

EXCLUDE_FILES = {
    ".gitignore",
    ".python-version",
    ".secrets.baseline",
}

EXCLUDE_EXTENSIONS = (".pyc", ".pyo")


def should_include(rel: str) -> bool:
    """Return True if the file belongs in the Zenodo archive."""
    if any(rel.startswith(p) for p in EXCLUDE_PREFIXES):
        return False
    if rel in EXCLUDE_FILES:
        return False
    if "__pycache__" in rel:
        return False
    if rel.endswith(EXCLUDE_EXTENSIONS):
        return False
    # Never include the Zenodo ZIP itself
    if rel.startswith("dist/") and rel.endswith("-zenodo.zip"):
        return False
    return True


def collect_files() -> list[Path]:
    """Collect all files for the archive."""
    files: list[Path] = []

    # Include specific top-level files
    for f in INCLUDE_FILES:
        fp = REPO_ROOT / f
        if fp.exists():
            files.append(fp)

    # Include directory trees
    for d in INCLUDE_DIRS:
        dp = REPO_ROOT / d
        if not dp.exists():
            continue
        for fp in sorted(dp.rglob("*")):
            if fp.is_file():
                rel = str(fp.relative_to(REPO_ROOT))
                if should_include(rel):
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

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- Docker (optional, for containerised deployment)

## Quick Start (Python)

```bash
unzip sovereign-ops-2.0-v{VERSION}-zenodo.zip
cd sovereign-ops-2.0/

# Install dependencies
pip install uv
uv sync --locked

# Run the full test suite
uv run --locked pytest -v

# Start the API server
uv run --locked uvicorn sovereign_ops.api:app --host 127.0.0.1 --port 8000
```

## Docker Deployment

```bash
docker compose up --build
# Health check: curl http://localhost:8000/health/live
```

## Dataset Acquisition

This archive does NOT contain raw datasets (they are large and
independently DOI-pinned). To run the full pipeline:

1. Download datasets listed in `DATASET_REGISTRY.json`
2. Place them in `data/raw/<sector>/`
3. Each dataset has a DOI for provenance tracing
4. Run `scripts/research/prepare_real_data.py` (verifies every input
   against its pinned SHA-256) and then
   `scripts/research/run_darp_real_validation.py`

Results of releases up to 2.1.4 are withdrawn; read `CORRECTIONS.md`.
Current results are in `results/darp_real_validation.md`.

| Sector     | Dataset                        | DOI                              |
|------------|-------------------------------|----------------------------------|
| Aerospace  | ESA Spacecraft Anomaly v2     | 10.5281/zenodo.15237121          |
| Energy     | EDP Wind Turbine SCADA v2     | 10.17632/zjxjnjp3xs.2            |
| Financial  | FRED Economic Indicators      | fred.stlouisfed.org              |

## Verification

```bash
# Lint
uv run --locked ruff check src/ tests/

# Type check
uv run --locked mypy --strict src/ tests/ scripts/

# Full test suite
uv run --locked pytest -v --tb=short

# Security audit
uv run --locked pip-audit
```

## Architecture

See `docs/ARCHITECTURE.md` for the system design (a historical
document) and `results/darp_real_validation.md` for the current results.

## Citation

See `CITATION.cff` for the preferred citation format.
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
    print("Upload this archive to Zenodo to mint the DOI.")
    print("  DOI: 10.5281/zenodo.24364518")


if __name__ == "__main__":
    main()
