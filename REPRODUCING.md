# Reproducing Sovereign Ops

This document explains how to reproduce every result reported by this project,
from software verification through to evaluation outputs.

## Prerequisites

| Requirement | Version | Purpose |
|---|---|---|
| Python | 3.12.x | Runtime |
| [uv](https://docs.astral.sh/uv/) | ≥ 0.13.6 | Package management (locked) |
| Git | any recent | Secret scanning, version control |
| Disk space | ≥ 10 GB | ESA Mission 1 archive (3.8 GB) plus derived files; the full three-mission release is 11.6 GB |
| RAM | ≥ 7 GB | The published real-data run used a machine with 7 GB of RAM and 2 cores; run the scripts one at a time |

## Step 1: Clone and verify the software

```bash
git clone https://github.com/rolffcoelho-bravo/sovereign-ops-2.0.git
cd sovereign-ops-2.0

# Install exact locked dependencies
uv sync --locked

# Run the full verification suite
make verify
```

This runs lint, format check, strict type checking, the test suite, the HTTP
smoke test, the secret scanner, and a dependency vulnerability audit.

The secret scanner (`detect-secrets`) flags the SHA-256 digests of the public
datasets and derived files in `DATASET_REGISTRY.json` and `results/*.json`
(hex high-entropy plugin). They are checksums of public data, not
credentials, and publishing them is what lets anyone verify the inputs.
`scripts/check_secrets.py` waives exactly those findings: only that plugin,
and only a line holding a registered digest under its expected key (a file
`sha256` listed in the registry, or an entry of a results file's
`data_manifest`); the count is reported as `waived_provenance_digests`. Any
other finding in the scanned files, including a hex value under another key,
still fails the scan; `tests/test_check_secrets.py` checks these limits. The
scan covers tracked and untracked, non-ignored files except `uv.lock`
(dependency hashes) and the generated logs in `evidence/g0/` (which record
SHA-256 values of source metadata); both exclusions are listed in the scan
report's `scan_scope`.

## Step 2: Run the quickstart vignette

```bash
make quickstart
```

This demonstrates the contract system with synthetic data: immutable types,
domain isolation enforcement, explicit abstention, and provenance chains.
No real telemetry is required. Its output is not evidence about any method.

## Step 3: Acquire datasets (G1)

Datasets are never committed to Git. Acquire them from their original
publishers using the provided scripts:

### ESA Anomaly Dataset v2

```bash
# Download (11.6 GB, resumable)
uv run --locked python scripts/acquire_local_esa.py /path/to/esa-v2 \
  --output /path/to/private-receipts/esa-v2-integrity.json

# Verify (independent check)
uv run --locked python scripts/verify_local_esa.py /path/to/esa-v2 \
  --output /path/to/private-receipts/esa-v2-integrity.json
```

DOI: [10.5281/zenodo.15237121](https://zenodo.org/records/15237121).
License: CC BY 3.0 IGO.

### EDP Onshore Wind Farm SCADA v2

```bash
uv run --locked python scripts/acquire_local_edp.py /path/to/edp-v2 \
  --output /path/to/private-receipts/edp-v2-source-audit.json --inspect-workbooks
```

DOI: [10.17632/zjxjnjp3xs.2](https://data.mendeley.com/datasets/zjxjnjp3xs/2).
License: CC BY 4.0.

Add `--verify-only` for an offline check of an already downloaded release.
The registry pins all 14 publisher files. The optional workbook inspection
records sheet dimensions, headers, schema differences, and aggregate failure
log counts.

For a complete streaming quality scan of the four primary turbine workbooks,
add `--profile-view F95`. Use `--profile-view F99` in a separate run for the
alternative filtered view. The report includes per-column missingness, invalid
values, duplicate observation keys, time coverage, cadence gaps and source
hashes. Gap counts describe the interval between each file's first and last
valid observations. Keep the output local.

For a bounded single-workbook check, use `--profile-file T01_F95.xlsx` instead
of `--profile-view`. Both modes include `scada_structural_ingestion` decisions.
The command succeeds when the audit completes, including when it records a
`BLOCKED` ingestion decision. Read that field before using any source. Structural
acceptance does not approve rights or establish failure-label semantics.

To reproduce the provisional seven-day pre-event exposure diagnostic, keep
the output outside the checkout:

```bash
uv run --locked python scripts/analyze_edp_exposure.py /path/to/edp-v2 \
  --output /path/to/private-receipts/edp-v2-exposure.json
```

This verifies the full release against publisher hashes before reading F95
timestamp presence and the failure log. The receipt reports UTC, Lisbon and
Berlin interpretations of offset-naive failure times, including both folds
where a local clock hour repeats. All event eligibility remains undetermined;
see [the exposure method](docs/EXPOSURE_SENSITIVITY_METHOD.md) before using
the counts.

For a full structural profile of the alternative filtered view, use
`--profile-view F99` with `scripts/acquire_local_edp.py` and an external
receipt path. Compare unique timestamp membership between the two views with:

```bash
uv run --locked python scripts/compare_edp_views.py /path/to/edp-v2 \
  --output /path/to/private-receipts/edp-v2-view-comparison.json
```

The comparison rechecks all publisher files and reports per-asset shared and
view-only timestamp counts and paired seven-day lookback counts for the same
asset-matched failure rows and clock scenarios. Repeated keys count once for
membership. All event eligibility remains undetermined. The comparison does
not reconcile conflicting measurements, establish either filter's exact
settings, or make F95 and F99 independent samples.

To reproduce the public version-listing access check without downloading
source workbooks:

```bash
uv run --locked python scripts/audit_edp_versions.py \
  --output /path/to/private-receipts/edp-version-listings.json
```

This checks the version 1 and 2 publisher metadata and root-level file
listings, then
requires version 2's names, sizes and SHA-256 values to match the pinned
registry. The script does not enumerate other folders. A missing file at the
root is an access observation, not proof that the source file was deleted.
See [Version Access Audit](docs/EDP_VERSION_ACCESS_AUDIT.md).

Native telemetry ingestion now performs a complete profile of every selected
workbook before yielding any points. It rejects ambiguous/invalid timestamps,
invalid cells or headers, conflicting asset IDs, repeated observation keys,
reversed rows and off-grid times. Gaps and explicitly missing measurements are
preserved. F95 and F99 stay separate. `inspect()` records defects without
authorizing ingestion. Legacy normalized fixture schemas remain available for
in-memory validation; disk ingestion accepts only the native publisher format.

The accepted source is read again for telemetry emission, with a fresh byte
check. Keep input files immutable while the iterator is running and discard
partial results on an exception or interruption. This API is not a durable,
transactional ingest store. The real T01 F95 check on 2026-11-21 completed with
52,085 rows and a `BLOCKED` decision for 12 repeated observation keys.

Run `uv run --locked python scripts/diagnose_edp_duplicates.py /path/to/edp-v2 --output
/path/to/private-receipts/edp-v2-F95-duplicates.json` for a bounded diagnostic
of all four F95 workbooks. It verifies publisher hashes, scans twice and saves
only repeated timestamps, row locations, differing field names and source hashes.
The data stay outside Git. This report diagnoses conflicts and never resolves
them or approves ingestion.

On the reviewed Windows machine, use `OPENBLAS_NUM_THREADS=1` and
`OMP_NUM_THREADS=1` for tests and analysis to bound numerical-library thread
allocation. A local account without symlink privileges skips the dedicated
symlink-creation test. The Linux CI still exercises that test.

### Verification receipts

Both verifiers produce a JSON receipt outside Git with the DOI, per-file
source URLs, measured sizes, SHA-256 hashes, and verification timestamp. ESA
also records the publisher MD5 used for comparison. Treat the receipt as
evidence of file integrity while the file-level rights review remains open.

## Step 4: Structural data audit (G2)

The EDP workbook inspection covers the publisher workbook structure and checks
the failure log. Read the [Status Audit](docs/STATUS_AUDIT.md) for the measured
scope and the remaining quality profiling and timestamp-semantic decisions.

## Step 5: Real-data validation (release 2.2.0)

Every published number comes from three real datasets. Each input file is
checked against the SHA-256 pinned in `DATASET_REGISTRY.json` before it is read.

```bash
mkdir -p data/raw/esa data/raw/treasury
# ESA Anomaly Dataset v2, Mission 1 only (Zenodo, CC BY 3.0 IGO)
curl -L -o data/raw/esa/ESA-Mission1.zip \
  "https://zenodo.org/api/records/15237121/files/ESA-Mission1.zip/content"
# optional: size, publisher MD5, SHA-256 and ZIP directory of Mission 1
uv run --locked python scripts/verify_local_esa.py data/raw/esa --missions 1 \
  --output /tmp/esa-mission1-receipt.json
# EDP SCADA v2 (Mendeley, CC BY 4.0): download and verify all 14 files
uv run --locked python scripts/acquire_local_edp.py data/raw/edp-v2 \
  --output /tmp/edp-v2-receipt.json
# US Treasury Daily Par Yield Curve Rates, complete years 1990 to 2025
# (downloads every pinned file and checks it against DATASET_REGISTRY.json)
uv run --locked python -c "from pathlib import Path; \
from sovereign_ops.financial_acquisition import acquire_treasury_yields; \
acquire_treasury_yields(Path('data/raw/treasury'))"
# The NBER business cycle dates are committed in reference/.

uv run --locked --group research python scripts/research/prepare_real_data.py \
  --esa-zip data/raw/esa/ESA-Mission1.zip --edp-dir data/raw/edp-v2 \
  --treasury-dir data/raw/treasury --out data/derived
uv run --locked python scripts/research/run_darp_real_validation.py --derived data/derived
uv run --locked python scripts/research/render_results.py
```

The protocol and its limitations are in the docstring of
`scripts/research/run_darp_real_validation.py`; the output is
`results/darp_real_validation.json`, rendered into `README.md` and
`results/darp_real_validation.md`. Treasury data are US government works;
the NBER dates are copied with attribution. If Treasury revises a past
annual file, the hash check fails by design.

The older synthetic engineering pipeline (`pipeline`, `decision_engine`) is
not used for any published result.

## Reproducibility guarantees

| Property | Mechanism |
|---|---|
| **Exact dependencies** | `uv.lock` pins every transitive dependency |
| **Source provenance** | SHA-256 for every input before it is read; the registry also records the ESA publisher MD5, which `scripts/verify_local_esa.py --missions 1` checks for the Mission 1 archive; DOI-pinned ESA and EDP versions |
| **Evaluation integrity** | Chronological calibration/test split; protocol in the validation script docstring. It was revised during the December 2026 audit rounds after results had been seen (see CORRECTIONS.md), so it is not a pre-registered evaluation |
| **Build reproducibility** | Hatchling build, `py.typed` PEP 561 marker |
| **CI equivalence** | `make verify` runs the GitHub Actions checks plus a `pip-audit` dependency audit that CI does not run |
| **Audit trail** | `evidence/g0/` holds the G0 verification record of 18 November 2026 (historical: it predates the current code and lock file); `scripts/verify.py` rewrites `evidence/g0/verification.json` and `tests.xml` for the current tree when run |

## Environment variables

No environment variables are required for verification or the quickstart
vignette. Dataset acquisition scripts accept paths as CLI arguments.
