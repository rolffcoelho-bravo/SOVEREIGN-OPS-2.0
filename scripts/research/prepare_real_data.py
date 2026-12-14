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
  timestamps carry a UTC offset; the failure log has none and is read as
  UTC (the publisher states no time zone).  Duplicate SCADA timestamps with
  conflicting values are set to missing.
* FRED-MARKET-v1: NASDAQCOM and VIXCLS daily closes, NBER recession months
  from USREC.  Labels never come from model inputs.  The date-bounded
  download URLs are in DATASET_REGISTRY.json and REPRODUCING.md.

Usage
-----
uv run --locked --group research python scripts/research/prepare_real_data.py \\
    --esa-zip data/raw/esa/ESA-Mission1.zip \\
    --edp-dir data/raw/edp-v2 --fred-dir data/raw/fred --out data/derived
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


def prepare_fred(fred_dir: Path, out: Path, manifest: dict[str, str]) -> None:
    pins = pinned("FRED-MARKET-v1")
    frames = {}
    for s in ("NASDAQCOM", "VIXCLS", "USREC"):
        path = fred_dir / f"{s}.csv"
        verify(path, pins[path.name])
        f = pd.read_csv(path)
        f.columns = ["date", s]
        f["date"] = pd.to_datetime(f["date"])
        f[s] = pd.to_numeric(f[s], errors="coerce")
        frames[s] = f
    daily = frames["NASDAQCOM"].merge(frames["VIXCLS"], on="date", how="inner").dropna()
    rec = frames["USREC"].copy()
    rec["month"] = rec["date"].dt.to_period("M")
    daily["month"] = daily["date"].dt.to_period("M")
    daily = daily.merge(rec[["month", "USREC"]], on="month", how="left")
    daily = daily[daily["USREC"].notna()]
    rows = [
        [r.date.strftime("%Y-%m-%d"), f"{r.NASDAQCOM:.10g}", f"{r.VIXCLS:.10g}", int(r.USREC)]
        for r in daily.itertuples()
    ]
    manifest["fred/daily.csv"] = write_csv(
        out / "fred" / "daily.csv", ["date", "nasdaqcom", "vixcls", "nber_recession"], rows
    )
    print(f"FRED: {len(rows)} aligned trading days, {daily['USREC'].sum():.0f} in NBER recessions")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--esa-zip", type=Path, required=True)
    ap.add_argument("--edp-dir", type=Path, required=True)
    ap.add_argument("--fred-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "derived")
    args = ap.parse_args()
    manifest: dict[str, str] = {}
    prepare_fred(args.fred_dir, args.out, manifest)
    prepare_edp(args.edp_dir, args.out, manifest)
    prepare_esa(args.esa_zip, args.out, manifest)
    (args.out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {len(manifest)} derived files; manifest at {args.out / 'MANIFEST.json'}")


if __name__ == "__main__":
    main()
