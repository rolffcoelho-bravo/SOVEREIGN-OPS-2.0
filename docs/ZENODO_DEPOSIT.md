# Zenodo Deposit Guide: SOVEREIGN-OPS v2.1.4

> **Superseded (14 December 2026).** Results described here are withdrawn; see [CORRECTIONS.md](../CORRECTIONS.md).

> **Purpose:** Archive the DARP software on Zenodo to obtain a citable DOI
> for the research paper and ensure long-term reproducibility.

---

## Prerequisites

| Item | Status |
|------|--------|
| `.zenodo.json` | Configured (metadata, keywords, related DOIs) |
| `CITATION.cff` | Updated to v2.1.4, date 2026-12-02 |
| `RELEASE_NOTES.md` | Strategic release notes for full DARP framework |
| GitHub repo | `rolffcoelho-bravo/SOVEREIGN-OPS-2.0` |
| Zenodo account | [zenodo.org](https://zenodo.org): sign in with GitHub |

---

## Option A: GitHub Integration (Recommended)

This is the cleanest path: Zenodo watches your repo and automatically
archives each GitHub Release as a versioned deposit.

### Step 1: Link GitHub to Zenodo (one-time)

1. Go to [zenodo.org](https://zenodo.org) and **Log in with GitHub**
2. Navigate to [zenodo.org/account/settings/github](https://zenodo.org/account/settings/github/)
3. Find `rolffcoelho-bravo/SOVEREIGN-OPS-2.0` in the repository list
4. Flip the toggle to **ON**
5. Zenodo is now watching the repo for new releases

### Step 2: Create the GitHub Release

1. Go to [github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0/releases/new](https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0/releases/new)
2. **Tag:** Create a new tag `v2.1.4` on publish (or select it if it exists)
3. **Target branch:** `main`
4. **Release title:** `v2.1.4: Domain-Aware Reliability Protocol (DARP)`
5. **Description:** Copy the contents of `RELEASE_NOTES.md`: it contains:
   - Full DARP framework overview (not just the SACP extension)
   - Core innovations: SEES, ASRD, CDTV, SACP
   - Empirical results with JSD ratios and SACP coverage
   - Engineering quality metrics (965 tests, mypy --strict, 100% CI)
   - Quick start instructions and citation BibTeX
6. Click **Publish release**

### Step 3: Collect Your DOI

Zenodo archives the release within a few minutes.

1. Go to [zenodo.org/me/uploads](https://zenodo.org/me/uploads)
2. Find the new deposit: it shows the repository name
3. The metadata from `.zenodo.json` is applied automatically:
   - **Author:** Pereira, Rodolfo
   - **Affiliation:** ShockBridge Pulse Research Lab
   - **License:** Apache-2.0
   - **Related datasets** linked by DOI:
     - ESA Spacecraft Anomaly v2 (`10.5281/zenodo.15237121`)
     - EDP Wind Turbine SCADA v2 (`10.17632/zjxjnjp3xs.2`)
     - CICIDS-2017 (`10.1007/978-3-319-98989-1_9`)
4. **Copy the DOI** (format: `10.5281/zenodo.XXXXXXX`)

### Step 4: Update the README Badge

Replace the DOI badge in `README.md` with your real DOI:

```markdown
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
```

### Step 5: Update the Paper

In `paper/darp_paper.tex`, update the software citation with the Zenodo DOI:

```latex
@software{pereira2026darp,
  author    = {Pereira, Rodolfo},
  title     = {SOVEREIGN-OPS: Domain-Aware Reliability Protocol},
  version   = {2.1.4},
  year      = {2026},
  doi       = {10.5281/zenodo.XXXXXXX},
  publisher = {Zenodo}
}
```

---

## Option B: Manual Upload

If you prefer a one-time deposit without GitHub integration:

### Step 1: Build the Archive

```bash
# From the repository root
./scripts/build_zenodo_archive.sh
```

This creates `dist/sovereign-ops-2.0-v2.1.4-zenodo.zip` containing:

```
sovereign-ops-2.0-v2.1.4/
├── src/              Python modules (DARP core, 4 parsers, 10 gates)
├── tests/            Test suite (965 tests)
├── scripts/          Build, visualization, and analysis scripts
├── docs/             Dashboard, technical reports, gate reports
├── configs/          4 sector TOML configs (aerospace, energy, financial, defense)
├── r_package/        R interface wrapper
├── dist/             Pre-built Python wheel
├── docker/           Health check script
├── Dockerfile        Multi-stage Docker build
├── docker-compose.yml Container orchestration
├── DATASET_REGISTRY.json  DOI-pinned provenance for all 4 datasets
├── MANIFEST.json     SHA-256 hashes of every file in the archive
├── REPRODUCE.md      Step-by-step replication instructions
├── RELEASE_NOTES.md  Strategic release notes for v2.1.4
├── CITATION.cff      Machine-readable citation metadata
├── .zenodo.json      Zenodo deposit metadata
├── pyproject.toml    Build configuration
├── uv.lock           Locked dependency versions
├── LICENSE           Apache 2.0
└── README.md         Project documentation
```

### Step 2: Upload to Zenodo

1. Go to [zenodo.org/uploads/new](https://zenodo.org/uploads/new)
2. **Upload** the archive file (`dist/sovereign-ops-2.0-v2.1.4-zenodo.zip`)
3. Fill in metadata (matches `.zenodo.json`):

| Field | Value |
|-------|-------|
| **Title** | Sovereign Ops 2.0: Domain-Aware Reliability Protocol for Cross-Sector Operational Assurance |
| **Upload type** | Software |
| **Version** | 2.1.4 |
| **Creators** | Pereira, Rodolfo: ShockBridge Pulse Research Lab |
| **License** | Apache-2.0 |
| **Description** | DARP is a reliability framework for cross-domain operational assurance spanning aerospace (ESA), energy (EDP SCADA), financial (FRED), and defense (CICIDS-2017) sectors. Core innovations: Spectral-Entropic Evidence Synthesis (SEES) using Airy wavelets (GMW β=3, γ=3), Adaptive Spectral Regime Detection (ASRD), Cross-Domain Transfer Validation (CDTV), and Sector-Adaptive Calibration Protocol (SACP). 6/6 TRANSFER_VALIDATED after bidirectional SACP. Validated with 965 tests under mypy --strict type checking. |
| **Keywords** | operational-reliability, reliability-engineering, abstention, domain-aware, mission-critical, cross-sector, airy-wavelets, conformal-prediction, dempster-shafer, cryptographic-provenance, eu-ai-act |

4. **Related identifiers** (add each as "cites"):

| DOI | Type | Description |
|-----|------|-------------|
| `10.5281/zenodo.15237121` | Dataset | ESA Spacecraft Anomaly v2 |
| `10.17632/zjxjnjp3xs.2` | Dataset | EDP Wind Turbine SCADA v2 |
| `10.1007/978-3-319-98989-1_9` | Publication | CICIDS-2017 |

5. Click **Publish**

---

## What a Reviewer Sees

When someone opens your Zenodo DOI page:

1. **Title and author** with ShockBridge Pulse Research Lab affiliation
2. **Description** covering all 4 sectors and the DARP methodology
3. **Download button** for the archived source code
4. **Related datasets** linked by DOI (verifiable data provenance)
5. **License** (Apache 2.0)
6. **Citation export** in BibTeX, APA, Chicago, and other formats

The reviewer can then reproduce the results:

```bash
# Download and extract
unzip sovereign-ops-2.0-v2.1.4-zenodo.zip
cd sovereign-ops-2.0-v2.1.4

# Option 1: Python
uv sync --locked
uv run pytest -v              # 965 tests
uv run mypy --strict src/     # 0 issues
uv run ruff check src/        # 0 violations

# Option 2: Docker
docker compose up --build
curl http://localhost:8000/health/live
```

---

## Dataset Provenance

All four evaluation datasets are public and DOI-pinned in `DATASET_REGISTRY.json`:

| Sector | Dataset | Source |
|--------|---------|--------|
| Aerospace | ESA Spacecraft Anomaly v2 | `10.5281/zenodo.15237121` |
| Energy | EDP Wind Turbine SCADA v2 | `10.17632/zjxjnjp3xs.2` |
| Financial | FRED Economic Indicators | fred.stlouisfed.org |
| Defense | CICIDS-2017 | `10.1007/978-3-319-98989-1_9` |

> **Note:** Raw datasets are NOT included in the archive.
> Reviewers download them from the DOI-pinned sources above.
> See `REPRODUCE.md` for exact download and preprocessing steps.
