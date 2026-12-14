# Dataset registry

Canonical machine-readable source definitions: [DATASET_REGISTRY.json](DATASET_REGISTRY.json).
The acquisition commands and provenance API use this same registry. It records
publisher metadata. Local receipts record which bytes were actually verified.

| ID | Exact release | Official URL | Current state |
|---|---|---|---|
| ESA-AD-v2 | DOI 10.5281/zenodo.15237121 | https://zenodo.org/records/15237121 | Mission 1 archive downloaded and pinned (publisher MD5 matched, SHA-256 recorded); Missions 2 and 3 not used. Licence CC BY 3.0 IGO |
| EDP-SCADA-v2 | DOI 10.17632/zjxjnjp3xs.2 | https://data.mendeley.com/datasets/zjxjnjp3xs/2 | 14 publisher entries pinned with SHA-256; the validation reads 5 of them (the F99 workbooks of T01, T06, T07, T11 and the failure log), each verified against its pinned value. Licence CC BY 4.0 |
| UST-NBER-v1 | No DOI; one CSV per year 1990 to 2025 | https://home.treasury.gov/resource-center/data-chart-center/interest-rates | Treasury Daily Par Yield Curve Rates pinned by SHA-256 (36 files, retrieved 2026-12-14); US government work, downloaded by each user. NBER business cycle dates committed in `reference/` with attribution (NBER grants permission to copy with attribution) |

The sections below record the G0 acquisition requirements as written at the
time; the table above is the current state (14 December 2026). CICIDS-2017 and
the FRED series (FRED-MARKET-v1) were removed from the registry; see
[CORRECTIONS.md](CORRECTIONS.md).

## ESA acquisition requirements

The version-specific API lists three archives, totalling **11,609,189,449 bytes**
(about 11.6 GB decimal, 10.81 GiB). Published sizes and MD5 values are preserved
in the JSON registry. MD5 is source metadata, not a locally computed SHA-256 or
proof of authenticity. Do not fetch the older DOI linked by the benchmark README.

After rights confirmation, open the v2 record, select the three mission archives,
and save them outside the repository. Record access time and download URL;
compare actual bytes and publisher checksums; compute SHA-256; safely inspect
archive entries and expansion sizes before extraction. Preserve file notices.
No archive was downloaded, extracted, parsed, or hashed in G0.

## EDP acquisition requirements

The versioned [Mendeley file listing](https://data.mendeley.com/public-api/datasets/zjxjnjp3xs/files?folder_id=root&version=2)
enumerates **14 files (188,823,550 bytes)**. The set contains eight turbine
workbooks, two year-specific alarm logs, one mast workbook, one failure workbook,
and two fault-log PNGs. Use the pinned per-file listing for integrity checks.
The landing-page description of 10 Excel files and 173.7 MB differs from the
file listing. The original EDP portal documents the upstream source.

The page describes filtered SCADA, not a raw/unfiltered telemetry release. Keep
95% and 99.9% filtered views separate with linked observation identity. Do not
count them as independent samples or mix them across split boundaries.

## Acquisition manifest acceptance (G1)

Required: exact source URL/DOI/version, access timestamp, measured bytes and
SHA-256 per file, publisher checksum where available, licence and attribution,
rights decision reference, timestamp interpretation, parsing rules, data
dictionary, sampling frequency, missingness, duplicates, coverage, derived
hashes, and lineage DAG. Missing requirements block ingestion. No completed
`DATASET_MANIFEST.json` exists at G0.
