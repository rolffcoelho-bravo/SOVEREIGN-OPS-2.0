"""Check ESA v2 archives from an external local folder without copying them."""

import argparse
import json
from pathlib import Path

from sovereign_ops.source_verifier import verify_esa_archives


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source_dir", type=Path, help="Directory holding the ESA v2 mission ZIP files"
    )
    parser.add_argument(
        "--missions",
        type=int,
        nargs="+",
        default=[1, 2, 3],
        choices=[1, 2, 3],
        help="Missions to verify (the real-data validation uses 1)",
    )
    parser.add_argument(
        "--output", required=True, type=Path, help="Receipt path outside this Git repo"
    )
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    ignored_data = repository / "data"  # listed in .gitignore; never committed

    def tracked_area(path: Path) -> bool:
        return path.is_relative_to(repository) and not path.is_relative_to(ignored_data)

    if tracked_area(output) or tracked_area(args.source_dir.resolve()):
        parser.error("Source data and receipt must be outside the Git repository or under data/")
    receipt = verify_esa_archives(
        args.source_dir, repository / "DATASET_REGISTRY.json", tuple(args.missions)
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(
        f"Verified {len(receipt['files'])} ESA archives; "
        f"file notices remain pending. Receipt: {output}"
    )


if __name__ == "__main__":
    main()
