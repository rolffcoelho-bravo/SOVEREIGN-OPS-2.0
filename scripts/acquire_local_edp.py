"""Acquire the official EDP v2 files and save a verified receipt outside Git."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from sovereign_ops.edp_acquisition import acquire_edp_release
from sovereign_ops.edp_source_audit import inspect_edp_workbooks, profile_scada_workbook


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="Local data folder outside the Git checkout")
    parser.add_argument("--output", required=True, type=Path, help="Receipt JSON outside Git")
    parser.add_argument("--verify-only", action="store_true", help="Verify existing files offline")
    parser.add_argument(
        "--inspect-workbooks",
        action="store_true",
        help="Include workbook headers, declared dimensions and failure counts",
    )
    profile_selection = parser.add_mutually_exclusive_group()
    profile_selection.add_argument(
        "--profile-view",
        choices=("F95", "F99"),
        help="Stream all four SCADA workbooks in this view and record measured quality",
    )
    profile_selection.add_argument(
        "--profile-file",
        choices=[
            f"{asset}_{view}.xlsx"
            for asset in ("T01", "T06", "T07", "T11")
            for view in ("F95", "F99")
        ],
        help="Profile one native workbook and record its structural ingestion decision",
    )
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    destination, output = args.destination.resolve(), args.output.resolve()
    ignored_data = repository / "data"  # listed in .gitignore; never committed

    def tracked_area(path: Path) -> bool:
        return path.is_relative_to(repository) and not path.is_relative_to(ignored_data)

    if tracked_area(destination) or tracked_area(output):
        parser.error("Dataset and receipt paths must be outside the Git checkout or under data/")
    if output.is_relative_to(destination):
        parser.error("Put the receipt outside the dataset directory")

    receipt = acquire_edp_release(
        destination, repository / "DATASET_REGISTRY.json", verify_only=args.verify_only
    )
    report: dict[str, object] = dict(receipt)
    if args.inspect_workbooks:
        report["workbook_structure"] = inspect_edp_workbooks(
            destination, [entry["name"] for entry in receipt["files"]]
        )
    if args.profile_view or args.profile_file:
        profiles = []
        ingestion_checks = []
        for entry in receipt["files"]:
            if entry["name"] == args.profile_file or (
                args.profile_view and entry["name"].endswith(f"_{args.profile_view}.xlsx")
            ):
                profile = profile_scada_workbook(destination, entry)
                profiles.append(profile.model_dump(mode="json"))
                try:
                    profile.require_ingestible()
                    decision = {"file": profile.file, "status": "ACCEPTED", "reason": None}
                except ValueError as exc:
                    decision = {"file": profile.file, "status": "BLOCKED", "reason": str(exc)}
                ingestion_checks.append(decision)
                print(f"Profiled {profile.file}: {profile.rows} rows", file=sys.stderr, flush=True)
        report["scada_profiles"] = profiles
        report["scada_structural_ingestion"] = ingestion_checks
        report["ingestion_scope"] = "STRUCTURAL_ONLY_RIGHTS_AND_LABEL_SEMANTICS_SEPARATE"
    output.parent.mkdir(parents=True, exist_ok=True)
    partial: Path | None = None
    try:
        with NamedTemporaryFile(
            dir=output.parent, mode="w", encoding="utf-8", delete=False
        ) as stream:
            partial = Path(stream.name)
            stream.write(json.dumps(report, indent=2) + "\n")
        partial.replace(output)
    finally:
        if partial is not None:
            partial.unlink(missing_ok=True)
    print(f"Verified EDP v2 release; receipt: {output}")


if __name__ == "__main__":
    main()
