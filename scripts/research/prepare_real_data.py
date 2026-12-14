"""Prepare the real datasets used by the DARP validation (no synthetic data).

Every input file is checked against the SHA-256 pinned in
DATASET_REGISTRY.json before it is read.  Outputs are plain CSV files plus a
manifest of their SHA-256 digests, so the validation step never touches the
raw archives again.

Datasets
--------
* ESA-AD-v2, Mission 1 (Zenodo 10.5281/zenodo.15237121): channels 41-46,
  the subsystem used by the ESA-ADB lightweight benchmark, resampled to
  10-minute means.  The published channel files are pandas pickles; they are
  unpickled only after the archive's SHA-256 matches the pinned value.
* EDP-SCADA-v2 (Mendeley 10.17632/zjxjnjp3xs.2): turbines T01, T06, T07,
  T11, F99 view, signal = generator bearing temperature minus nacelle
  temperature; failures from the published failure logbook.  SCADA
  timestamps carry a UTC offset; the failure log has no time-zone marker
  and is read as UTC, consistent with the Mendeley v2 description (UTC
  timestamps in ISO 8601) and EDP's pages (GMT); see DATA_RIGHTS.md.
  Duplicate SCADA timestamps with conflicting values are set to missing.
* UST-NBER-v1: US Treasury Daily Par Yield Curve Rates, 2-, 5- and 10-year tenors,
  calendar years 1990 to 2025 (one CSV per year from home.treasury.gov), with
  recession months from the NBER business cycle chronology
  (reference/nber_business_cycle_dates.csv).  Labels never come from model
  inputs.  Download URLs and SHA-256 values are in DATASET_REGISTRY.json.

Usage
-----
uv run --locked --group research python scripts/research/prepare_real_data.py \\
    --esa-zip data/raw/esa/ESA-Mission1.zip \\
    --edp-dir data/raw/edp-v2 --treasury-dir data/raw/treasury --out data/derived
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "DATASET_REGISTRY.json"
ESA_CHANNELS = ("channel_41", "channel_42", "channel_43", "channel_44", "channel_45", "channel_46")
EDP_TURBINES = ("T01", "T06", "T07", "T11")
EDP_VIEW = "F99"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pinned(dataset_id: str) -> dict[str, str]:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entry = next(d for d in reg["datasets"] if d["id"] == dataset_id)
    out: dict[str, str] = {}
    for f in entry["files"]:
        digest = f.get("sha256")
        if not digest or digest.startswith("PENDING"):
            checksum = f.get("published_checksum") or ""
            digest = checksum.split(":", 1)[1] if checksum.startswith("sha256:") else ""
        if digest:
            out[f["name"]] = digest
    return out


def verify(path: Path, expected: str) -> str:
    actual = sha256_file(path)
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch for {path.name}: {actual} != {expected}")
    return actual


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return sha256_file(path)


def prepare_esa(zip_path: Path, out: Path, manifest: dict[str, str]) -> None:
    verify(zip_path, pinned("ESA-AD-v2")["ESA-Mission1.zip"])
    with zipfile.ZipFile(zip_path) as outer:
        labels = pd.read_csv(io.BytesIO(outer.read("ESA-Mission1/labels.csv")))
        types = pd.read_csv(io.BytesIO(outer.read("ESA-Mission1/anomaly_types.csv")))
        merged = labels.merge(types[["ID", "Category"]], on="ID", how="left")
        rows = [
            [r.ID, r.Channel, r.StartTime, r.EndTime, r.Category]
            for r in merged.itertuples()
            if r.Channel in ESA_CHANNELS
        ]
        manifest["esa/labels.csv"] = write_csv(
            out / "esa" / "labels.csv", ["id", "channel", "start", "end", "category"], rows
        )
        for ch in ESA_CHANNELS:
            inner = zipfile.ZipFile(io.BytesIO(outer.read(f"ESA-Mission1/channels/{ch}.zip")))
            frame = pd.read_pickle(io.BytesIO(inner.read(ch)))  # noqa: S301 - archive hash verified
            series = frame[ch].astype("float64")
            binned = series.resample("10min").mean()
            rows = [
                [ts.strftime("%Y-%m-%dT%H:%M:%S"), "" if pd.isna(v) else f"{v:.10g}"]
                for ts, v in binned.items()
            ]
            manifest[f"esa/{ch}.csv"] = write_csv(
                out / "esa" / f"{ch}.csv", ["timestamp", "value"], rows
            )
            print(f"ESA {ch}: {len(series)} raw samples -> {len(binned)} 10-minute bins")


def prepare_edp(edp_dir: Path, out: Path, manifest: dict[str, str]) -> None:
    pins = pinned("EDP-SCADA-v2")
    log_path = edp_dir / "Combined-Failure-Logbook-2016-2017.xlsx"
    verify(log_path, pins[log_path.name])
    log = pd.read_excel(log_path)
    rows = [
        [r.Turbine_ID, pd.Timestamp(r.Timestamp).strftime("%Y-%m-%dT%H:%M:%S"), r.Component]
        for r in log.itertuples()
        if r.Turbine_ID in EDP_TURBINES
    ]
    manifest["edp/failures.csv"] = write_csv(
        out / "edp" / "failures.csv", ["turbine", "timestamp", "component"], rows
    )
    for t in EDP_TURBINES:
        path = edp_dir / f"{t}_{EDP_VIEW}.xlsx"
        verify(path, pins[path.name])
        frame = pd.read_excel(
            path,
            usecols=["Timestamp", "Gen_Bear_Temp_Avg", "Nac_Temp_Avg", "Prod_LatestAvg_TotActPwr"],
        )
        frame["Timestamp"] = pd.to_datetime(frame["Timestamp"], utc=True).dt.tz_localize(None)
        frame["signal"] = frame["Gen_Bear_Temp_Avg"] - frame["Nac_Temp_Avg"]
        frame = frame.sort_values("Timestamp")
        # Duplicate timestamps: identical readings are kept once; readings
        # that disagree cannot both be right, so that timestamp is set to
        # missing instead of silently keeping the first copy.
        dup = frame.duplicated("Timestamp", keep=False)
        conflicting = (
            frame[dup]
            .groupby("Timestamp")["signal"]
            .nunique(dropna=False)
            .loc[lambda c: c > 1]
            .index
        )
        n_dup_ts = int(frame.loc[dup, "Timestamp"].nunique())
        frame = frame.drop_duplicates("Timestamp")
        frame.loc[frame["Timestamp"].isin(conflicting), "signal"] = float("nan")
        n_conflict = len(conflicting)
        print(f"EDP {t}: {n_dup_ts} duplicated timestamps; {n_conflict} conflicting set to missing")
        grid = pd.date_range(
            frame["Timestamp"].min().floor("10min"), frame["Timestamp"].max(), freq="10min"
        )
        frame = frame.set_index("Timestamp").reindex(grid)
        signal = frame["signal"]
        rows = [
            [ts.strftime("%Y-%m-%dT%H:%M:%S"), "" if pd.isna(v) else f"{v:.10g}"]
            for ts, v in signal.items()
        ]
        manifest[f"edp/{t}.csv"] = write_csv(out / "edp" / f"{t}.csv", ["timestamp", "value"], rows)
        print(f"EDP {t}: {int(signal.notna().sum())} of {len(signal)} 10-minute bins observed")


def recession_months(nber_csv: Path) -> set[pd.Period]:
    """NBER convention: from the month after each peak through the trough month."""
    months: set[pd.Period] = set()
    for row in csv.DictReader(nber_csv.open(encoding="utf-8")):
        peak = pd.Period(row["peak_month"], freq="M")
        trough = pd.Period(row["trough_month"], freq="M")
        m = peak + 1
        while m <= trough:
            months.add(m)
            m += 1
    return months


# Par-yield maturities kept (all three are published on every trading day
# 1990-2025; the 30-year yield is missing from February 2002 to February 2006).
TREASURY_COLUMNS: dict[str, str] = {"2 Yr": "yield_2y", "5 Yr": "yield_5y", "10 Yr": "yield_10y"}


def prepare_treasury(treasury_dir: Path, out: Path, manifest: dict[str, str]) -> None:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entry = next(d for d in reg["datasets"] if d["id"] == "UST-NBER-v1")
    frames = []
    nber_path: Path | None = None
    for f in entry["files"]:
        if f["role"] == "labels":
            nber_path = ROOT / f["repository_path"]
            verify(nber_path, f["sha256"])
            continue
        path = treasury_dir / f["name"]
        verify(path, f["sha256"])
        frame = pd.read_csv(path)
        frame = frame[["Date", *TREASURY_COLUMNS]].rename(
            columns={"Date": "date", **TREASURY_COLUMNS}
        )
        frame["date"] = pd.to_datetime(frame["date"], format="%m/%d/%Y")
        for col in TREASURY_COLUMNS.values():
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
        frames.append(frame)
    if nber_path is None:
        raise SystemExit("NBER label file missing from the registry")
    daily = pd.concat(frames).dropna().sort_values("date").drop_duplicates("date")
    rec = recession_months(nber_path)
    daily["nber_recession"] = [int(pd.Period(d, freq="M") in rec) for d in daily["date"]]
    cols = list(TREASURY_COLUMNS.values())
    rows = [
        [
            r.date.strftime("%Y-%m-%d"),
            *(f"{getattr(r, c):.10g}" for c in cols),
            int(r.nber_recession),
        ]
        for r in daily.itertuples()
    ]
    manifest["treasury/daily.csv"] = write_csv(
        out / "treasury" / "daily.csv", ["date", *cols, "nber_recession"], rows
    )
    print(
        f"Treasury: {len(rows)} trading days with 2-, 5- and 10-year par yields, "
        f"{int(daily['nber_recession'].sum())} in NBER recessions"
    )


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--esa-zip", type=Path, required=True)
    ap.add_argument("--edp-dir", type=Path, required=True)
    ap.add_argument("--treasury-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "derived")
    args = ap.parse_args()
    manifest: dict[str, str] = {}
    prepare_treasury(args.treasury_dir, args.out, manifest)
    prepare_edp(args.edp_dir, args.out, manifest)
    prepare_esa(args.esa_zip, args.out, manifest)
    (args.out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {len(manifest)} derived files; manifest at {args.out / 'MANIFEST.json'}")


if __name__ == "__main__":
    main()
