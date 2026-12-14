# Data Transparency Notice

> **SOVEREIGN-OPS 2.0**: Domain-Aware Reliability Protocol  
> This document clarifies the data provenance, licensing, and usage
> across the entire project.

---

## Three Data Categories

This project uses three distinct categories of data. Every file,
test, script, and documentation page falls into exactly one of
these categories.

### 1. Real Datasets (External, DOI-Pinned)

These are publicly available, peer-reviewed datasets used for
empirical validation. They are **never redistributed** in this
repository: only referenced by DOI and downloaded at runtime by
the acquisition scripts.

| Dataset | Sector | Size | License | DOI / Source |
|---------|--------|------|---------|-------------|
| ESA-AD v2 | Aerospace | 11.6 GB | CC BY 3.0 IGO | `10.5281/zenodo.15237121` |
| EDP SCADA v2 | Energy | 188.8 MB | CC BY 4.0 | `10.17632/zjxjnjp3xs.2` |
| FRED Series | Financial | ~12 MB | Public Domain | `fred.stlouisfed.org` |

**How to obtain:** See `DATASET_REGISTRY.json` for exact URLs,
checksums, and acquisition metadata. Run the acquisition scripts
in `src/sovereign_ops/*_acquisition.py` to download.

**What they contain:**
- **ESA-AD v2:** Housekeeping telemetry from 3 ESA spacecraft missions
  (temperature, voltage, current, attitude) with known anomaly labels.
- **EDP SCADA v2:** 10-minute SCADA data from 4 wind turbines in
  Portugal (power, wind speed, rotor speed, 50+ parameters) with
  fault logs.
- **FRED:** Daily macroeconomic indicators (yield spreads, VIX,
  S&P 500, unemployment claims) with NBER recession labels.
  with labeled attack types (brute force, DoS, web attacks, botnet).

### 2. Synthetic Test Fixtures (Generated, In-Repository)

The 952 automated tests use synthetic data fixtures that are
**generated programmatically** to verify contract shapes, pipeline
logic, mathematical correctness, and edge cases. These fixtures:

- Are created by test factory functions (see `tests/conftest.py`)
- Contain no real telemetry, SCADA, financial, or network data
- Are designed to exercise specific code paths and boundary conditions
- Run in under 60 seconds on CI without any external data download

**Why synthetic for tests:** Unit tests must be deterministic,
fast, and self-contained. Using real data for unit tests would
introduce external dependencies, non-determinism from data
downloads, and would conflate data quality issues with code
correctness.

### 3. Empirical Results (From Real Data)

From release 2.2.0, empirical results come only from running the DARP
pipeline on **real datasets** (Category 1). They are stored in
`results/darp_real_validation.json` and rendered to
`results/darp_real_validation.md`. Results published with releases up to
2.1.4 did not meet this standard and are withdrawn: see
[CORRECTIONS.md](../CORRECTIONS.md).

**How to reproduce:** `scripts/research/prepare_real_data.py` (verifies
every input against its pinned SHA-256), then
`scripts/research/run_darp_real_validation.py`.

---

## What Is NOT in This Repository

- **Raw datasets.** No real data files are committed to git.
  The `data/` directory is in `.gitignore`.
- **Live telemetry connections.** The platform processes historical
  data only. There are no connections to live satellites, wind farms,
  trading systems, or network infrastructure.
- **Proprietary data.** No data from any private company or
  organisation is included. All four datasets are publicly available
  under open licenses.

---

## Provenance Chain

Every result in this project carries a cryptographic provenance chain:

```
Source bytes (SHA-256) → Parser output (SHA-256) → Quality profile (SHA-256)
→ Analysis result (SHA-256) → Decision (SHA-256)
```

The 99 frozen Pydantic contracts enforce this chain at the type level.
Each contract implements `canonical_json()` and `sha256_digest()` for
deterministic, content-addressable identification.

Dataset provenance is additionally pinned by DOI (Digital Object
Identifier), ensuring that the exact version used for empirical
results is permanently citable and retrievable.

---

## Verification

To verify the data distinction yourself:

```bash
# 1. Run all tests (synthetic fixtures only: no download needed)
uv run --locked pytest -x -q

# 2. Check that no real data is committed
git ls-files | grep -E '\.(csv|xlsx|parquet|h5|zip)$'
# Should return empty: only references, never data files

# 3. Real-data validation (download the pinned files first)
uv run --locked --group research python scripts/research/prepare_real_data.py \
    --esa-zip data/raw/esa/ESA-Mission1.zip --edp-dir data/raw/edp-v2 \
    --fred-dir data/raw/fred --out data/derived
uv run --locked python scripts/research/run_darp_real_validation.py --derived data/derived
```

---

## License Compliance

| Dataset | License | Redistribution | Modification |
|---------|---------|---------------|-------------|
| ESA-AD v2 | CC BY 3.0 IGO | Allowed with attribution | Allowed with notice |
| EDP SCADA v2 | CC BY 4.0 | Allowed with attribution | Allowed with notice |
| FRED | Public Domain | Unrestricted | Unrestricted |

This project **does not redistribute** any dataset. It provides
acquisition scripts that download from the original sources, and
references datasets by DOI for permanent citation.
