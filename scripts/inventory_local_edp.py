"""Inventory a legacy ten-workbook candidate folder without verifying release identity."""

import argparse
import json
from pathlib import Path

from sovereign_ops.paths import in_tracked_area
from sovereign_ops.source_verifier import inventory_edp_workbooks


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, epilog="Use acquire_local_edp.py for the pinned publisher release."
    )
    parser.add_argument("source_dir", type=Path, help="Legacy directory of 10 candidate workbooks")
    parser.add_argument(
        "--output", required=True, type=Path, help="Receipt path outside this Git repo"
    )
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if in_tracked_area(output, repository) or in_tracked_area(
        args.source_dir.resolve(), repository
    ):
        parser.error(
            "Source data and receipt must be outside the Git checkout or under its data/ folder"
        )
    receipt = inventory_edp_workbooks(args.source_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Inventoried {len(receipt['files'])} workbooks; publisher identity remains pending.")


if __name__ == "__main__":
    main()
