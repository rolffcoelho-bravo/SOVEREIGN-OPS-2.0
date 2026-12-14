"""Scan Git-visible files and fail on findings; never print raw secret values."""

import json
import re
import shutil
import subprocess
import sys

# Data-provenance files publish SHA-256 digests of public datasets and of the
# CSV files derived from them, so that anyone can verify they hold the same
# bytes.  The hex-entropy plugin flags those digests although they are not
# secrets.  The waiver is deliberately narrow: only that plugin, only in these
# files, and only on lines whose value is exactly one 64-character lowercase
# hex digest.  Every other finding still fails the scan.
PROVENANCE_FILES = re.compile(r"^(DATASET_REGISTRY\.json|results/[^/]+\.json)$")
DIGEST_LINE = re.compile(r'^\s*"[^"]+"\s*:\s*"[0-9a-f]{64}"\s*,?\s*$')


def _is_provenance_digest(path: str, finding: dict[str, object]) -> bool:
    if finding.get("type") != "Hex High Entropy String" or not PROVENANCE_FILES.match(path):
        return False
    line_number = finding.get("line_number")
    if not isinstance(line_number, int):
        return False
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    if not 1 <= line_number <= len(lines):
        return False
    return bool(DIGEST_LINE.match(lines[line_number - 1]))


def main() -> int:
    git = shutil.which("git")
    scanner = shutil.which("detect-secrets")
    if git is None or scanner is None:
        raise RuntimeError("Install Git and the locked development dependencies")
    listing = subprocess.run(  # noqa: S603 -- fixed read-only Git command, no shell
        [git, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        check=True,
        capture_output=True,
        text=True,
    )
    files = sorted(
        {
            path
            for path in listing.stdout.split("\0")
            if path and path != "uv.lock" and not path.startswith("evidence/g0/")
        }
    )
    if not files:
        raise RuntimeError("No repository files found; run from the repository root")
    result = subprocess.run(  # noqa: S603 -- local scanner and argument list, no shell
        [scanner, "scan", *files],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    waived = 0
    for path in list(report["results"]):
        kept = [f for f in report["results"][path] if not _is_provenance_digest(path, f)]
        waived += len(report["results"][path]) - len(kept)
        if kept:
            report["results"][path] = kept
        else:
            del report["results"][path]
    report["scan_scope"] = {
        "files_scanned": len(files),
        "excluded": ["uv.lock (dependency hashes)", "evidence/g0/ (generated verification logs)"],
        "history_scanned": False,
        "waived_provenance_digests": waived,
    }
    print(json.dumps(report, indent=2))
    return 1 if report["results"] else 0


if __name__ == "__main__":
    sys.exit(main())
