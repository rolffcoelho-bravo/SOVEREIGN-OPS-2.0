# Zenodo Deposit — Get Your DOI

This guide walks you through creating a Zenodo deposit for SOVEREIGN-OPS-2.0
v1.0.0 so that anyone (including a hiring manager) can find, verify, and
replicate the project using a permanent DOI link.

## Prerequisites

- A free [Zenodo](https://zenodo.org) account (sign in with GitHub or ORCID)
- The GitHub repository pushed and CI passing
- The `.zenodo.json` metadata file already in the repo root
- The Zenodo archive built: `python scripts/build_zenodo_zip.py`

## Option A — GitHub Integration (Recommended)

This creates automatic versioned DOIs every time you tag a release.

### Step 1 — Link GitHub to Zenodo

1. Go to [zenodo.org/account/settings/github](https://zenodo.org/account/settings/github/)
2. Click **Connect** if not already connected
3. Find `rolffcoelho-bravo/SOVEREIGN-OPS-2.0` in the repository list
4. Toggle the switch **ON** for this repository

### Step 2 — Create a GitHub Release

```bash
# Tag and push (if not already done)
git tag -a v1.0.0 -m "v1.0.0 — All 10 gates complete (G0–G9), 4-sector DARP"
git push origin v1.0.0
```

Then go to GitHub → Releases → **Draft a new release**:
- **Tag:** `v1.0.0`
- **Title:** `v1.0.0 — Domain-Aware Reliability Protocol (DARP) — All 10 Gates Complete`
- **Attach binary:** Upload `dist/sovereign-ops-2.0-v1.0.0-zenodo.zip` (2.4 MB)
- **Description:**

```markdown
## Sovereign Ops v1.0.0 — All 10 Gates Complete

Research software implementing the Domain-Aware Reliability Protocol (DARP)
for cross-sector anomaly detection across four critical infrastructure domains.

### Highlights
- 10 gated development stages (G0–G9), all COMPLETE
- 99 frozen Pydantic contracts with SHA-256 cryptographic provenance
- Airy wavelet (GMW β=3, γ=3) spectral analysis
- Rényi entropy regime profiling and adaptive spectral regime detection
- Conformal prediction with regime-conditioned scoring
- Dempster-Shafer evidence fusion with abstention
- 5-pillar cross-domain transfer validation
- 952 tests, strict mypy, ruff-clean, pip-audit green

### Four Sectors
| Sector     | Dataset                   | DOI                              |
|------------|--------------------------|----------------------------------|
| Aerospace  | ESA Spacecraft Anomaly v2| `10.5281/zenodo.15237121`        |
| Energy     | EDP Wind Turbine SCADA v2| `10.17632/zjxjnjp3xs.2`          |
| Financial  | FRED Economic Indicators | fred.stlouisfed.org              |
| Defense    | CICIDS-2017              | `10.1007/978-3-319-98989-1_9`    |

### How to replicate
See `REPRODUCE.md` inside the ZIP, or the repository README.

### Docker
docker compose up --build
curl http://localhost:8000/health/live
```

Click **Publish release**.

### Step 3 — Collect Your DOI

Zenodo will automatically archive the release within a few minutes.

1. Go to [zenodo.org/me/uploads](https://zenodo.org/me/uploads)
2. Find the new deposit — it will show the repository name
3. The metadata from `.zenodo.json` is applied automatically:
   - Author: Pereira, Rodolfo
   - Affiliation: ShockBridge Pulse Research Lab
   - 4-sector dataset DOIs linked as related identifiers
4. **Copy the DOI** (format: `10.5281/zenodo.XXXXXXX`)

### Step 4 — Update the README with the DOI badge

The README already has a DOI badge placeholder. Update it with the real DOI:

```markdown
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24364518.svg)](https://doi.org/10.5281/zenodo.24364518)
```

## Option B — Manual Upload (Zenodo Archive)

If you prefer a one-time deposit:

1. Go to [zenodo.org/uploads/new](https://zenodo.org/uploads/new)
2. Upload `dist/sovereign-ops-2.0-v1.0.0-zenodo.zip` (2.4 MB)
   - This archive includes source, tests, wheel, Docker stack, configs,
     documentation, R package, and a `MANIFEST.json` with SHA-256 hashes
3. Fill in metadata (or let `.zenodo.json` guide you):
   - **Title:** Sovereign Ops: Domain-Aware Reliability Protocol for Cross-Sector Anomaly Detection
   - **Upload type:** Software
   - **Creators:** Pereira, Rodolfo — Affiliation: ShockBridge Pulse Research Lab
   - **License:** Apache-2.0
   - **Keywords:** anomaly-detection, reliability-engineering, abstention, domain-aware,
     mission-critical, cross-sector, airy-wavelets, conformal-prediction, dempster-shafer,
     cryptographic-provenance
   - **Related identifiers:**
     - `10.5281/zenodo.15237121` (cites, dataset) — ESA Spacecraft Anomaly v2
     - `10.17632/zjxjnjp3xs.2` (cites, dataset) — EDP Wind Turbine SCADA v2
     - `10.1007/978-3-319-98989-1_9` (cites, publication) — CICIDS-2017
4. Click **Publish**

## What's in the Archive

```
sovereign-ops-2.0-v1.0.0/
├── src/              48 Python modules (DARP core, 4 parsers, 10 gates)
├── tests/            40 test files (952 tests)
├── scripts/          17 scripts (vignette, build, visualization)
├── docs/             37 files (dashboard, technical report, gate reports)
├── configs/           4 sector TOML configs (aerospace, energy, financial, defense)
├── r_package/         R interface wrapper
├── dist/              Pre-built Python wheel
├── docker/            Health check script
├── Dockerfile         Multi-stage Docker build
├── docker-compose.yml Container orchestration
├── DATASET_REGISTRY.json  DOI-pinned provenance for all 4 datasets
├── MANIFEST.json      SHA-256 hashes of every file in the archive
├── REPRODUCE.md       Step-by-step replication instructions
├── CITATION.cff       Machine-readable citation metadata
├── .zenodo.json       Zenodo deposit metadata
├── pyproject.toml     Build configuration
├── uv.lock            Locked dependency versions
├── LICENSE            Apache 2.0
└── README.md          Project documentation
```

## What a reviewer sees

When someone opens your Zenodo DOI page, they see:

1. **Title and author** with ShockBridge Pulse Research Lab affiliation
2. **Description** covering all 4 sectors and the DARP methodology
3. **Download button** for the archived source code (2.4 MB)
4. **Related datasets** linked by DOI (they can verify the same data sources)
5. **License** (Apache 2.0)
6. **Citation export** in BibTeX, APA, Chicago, and other formats

The reviewer can then:

```bash
# Download and verify
unzip sovereign-ops-2.0-v1.0.0-zenodo.zip
cd sovereign-ops-2.0-v1.0.0

# Option 1: Python
uv sync --locked
uv run pytest -v              # 952 tests
uv run mypy --strict src/     # 0 issues
uv run ruff check src/        # 0 violations

# Option 2: Docker
docker compose up --build
curl http://localhost:8000/health/live
```
