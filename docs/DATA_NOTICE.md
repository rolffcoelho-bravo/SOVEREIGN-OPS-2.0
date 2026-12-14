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

These are publicly available datasets used for empirical validation.
They are **never redistributed** in this repository: each user downloads
them from the publisher, and every file is checked against the SHA-256
pinned in `DATASET_REGISTRY.json`.

| Dataset | Sector | Size | License | DOI / Source |
|---------|--------|------|---------|-------------|
| ESA-AD v2, Mission 1 | Aerospace | 3.8 GB archive (11.6 GB for all 3 missions) | CC BY 3.0 IGO | `10.5281/zenodo.15237121` |
| EDP SCADA v2 | Energy | 188.8 MB | CC BY 4.0 | `10.17632/zjxjnjp3xs.2` |
| US Treasury par yields 1990-2025 + NBER dates | Financial | 0.59 MB | Treasury: US government work; NBER dates: copy with attribution | `home.treasury.gov`; NBER chronology |

**How to obtain:** See `DATASET_REGISTRY.json` for exact URLs and
checksums, and [REPRODUCING.md](../REPRODUCING.md) (Step 5) for the
download commands used by the real-data validation.

**What they contain:**
- **ESA-AD v2:** Housekeeping telemetry from 3 ESA spacecraft missions
  with annotated anomaly labels; the validation uses Mission 1,
  channels 41 to 46.
- **EDP SCADA v2:** 10-minute SCADA data from 4 wind turbines in
  Portugal (power, wind speed, rotor speed, 50+ parameters) with
  fault logs.
- **US Treasury:** Daily Treasury Par Yield Curve Rates (the 2-, 5-
  and 10-year tenors and the 10-year minus 2-year spread are used), with recession months from the NBER business cycle
  chronology (`reference/nber_business_cycle_dates.csv`) as labels.

### 2. Synthetic Test Fixtures (Generated, In-Repository)

The automated tests use synthetic data fixtures that are
**generated programmatically** to verify contract shapes, pipeline
logic, mathematical correctness, and edge cases. These fixtures:

- Are created inside the test modules themselves (helper functions and
  seeded random generators in `tests/test_*.py`)
- Contain no real telemetry, SCADA or financial data
- Are designed to exercise specific code paths and boundary conditions
- Run in under 60 seconds on CI without any external data download
- Are never used to produce or support a published result

The size check of the change-point test in `docs/method_checks/` also uses
simulated series on purpose; it checks a statistical procedure and is not a
result about any dataset.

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
  organisation is included. All three datasets are publicly available
  from their publishers (ESA and EDP under open licenses; Treasury data as
  US government works; NBER dates copied with attribution).

---

## Provenance

The real-data results record provenance at the input level:

```
Publisher file (SHA-256 checked against DATASET_REGISTRY.json)
→ derived CSV (SHA-256 in data/derived/MANIFEST.json, checked before use)
→ results/darp_real_validation.json (records the input digests)
```

The package's frozen Pydantic contracts (107 frozen models) implement
`canonical_json()` and `sha256_digest()` for content-addressable
identification, but the real-data validation script does not chain a digest
through every intermediate result or decision.

ESA and EDP are pinned by DOI and version. The Treasury files have no DOI;
each annual CSV is pinned by its download URL and SHA-256, and the committed
NBER table is pinned by SHA-256.

---

## Verification

To verify the data distinction yourself:

```bash
# 1. Run all tests (synthetic fixtures only: no download needed)
uv run --locked pytest -x -q

# 2. Check that no real data is committed
git ls-files | grep -E '\.(csv|xlsx|parquet|h5|zip)$'
# Should list only reference/nber_business_cycle_dates.csv (six NBER
# peak/trough pairs, copied with attribution); no dataset file is tracked

# 3. Real-data validation (download the pinned files first)
uv run --locked --group research python scripts/research/prepare_real_data.py \
    --esa-zip data/raw/esa/ESA-Mission1.zip --edp-dir data/raw/edp-v2 \
    --treasury-dir data/raw/treasury --out data/derived
uv run --locked python scripts/research/run_darp_real_validation.py --derived data/derived
```

---

## License Compliance

| Dataset | License | Redistribution | Modification |
|---------|---------|---------------|-------------|
| ESA-AD v2 | CC BY 3.0 IGO (record level) | Licence permits it with attribution; file-level notices not yet reviewed; not redistributed here | Allowed with notice |
| EDP SCADA v2 | CC BY 4.0 (Mendeley v2 page) | Licence permits it with attribution; file-level notices and the upstream EDP licence chain (CC BY-SA 4.0) not yet resolved, see DATA_RIGHTS.md; not redistributed here | Allowed with notice |
| US Treasury par yields | US government work (17 U.S.C. 105) | Unrestricted (credit requested) | Unrestricted |
| NBER business cycle dates | Copy permitted with attribution | Allowed with attribution | Not modified |

This project **does not redistribute** any dataset, apart from the six
NBER peak/trough pairs, which are copied with attribution. It documents how
to download each file from its original source and checks every file
against a pinned SHA-256. FRED data are no longer used: FRED's terms of use
prohibit using FRED content to develop or train software or machine-learning
systems.
