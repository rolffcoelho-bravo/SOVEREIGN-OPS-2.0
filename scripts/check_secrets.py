"""Scan Git-visible files and fail on findings; never print raw secret values."""

import json
import re
import shutil
import subprocess
import sys

# Data-provenance files publish SHA-256 digests of public datasets and of the
# CSV files derived from them, so that anyone can verify they hold the same
# bytes.  The hex-entropy plugin flags those digests although they are not
# secrets.  The waiver is deliberately narrow (owner-approved, 14 December
# 2026): only that plugin, and only a line that holds exactly one registered
# digest under its expected key:
#   * DATASET_REGISTRY.json: ``"sha256": "<digest>"`` where <digest> is the
#     sha256 of a file listed under datasets[].files[];
#   * results/*.json: ``"<dir>/<name>.csv": "<digest>"`` where that pair is an
#     entry of the file's top-level ``data_manifest``.
# Any other finding, including a 64-hex value under another key, still fails.
DIGEST_LINE = re.compile(r'^\s*"([^"]+)"\s*:\s*"([0-9a-f]{64})"\s*,?\s*$')
MANIFEST_KEY = re.compile(r"^[a-z_]+/[A-Za-z0-9_.-]+\.csv$")


def _registered_digests(path: str) -> set[tuple[str, str]]:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if path == "DATASET_REGISTRY.json":
        return {
            ("sha256", f["sha256"])
            for d in data.get("datasets", [])
            for f in d.get("files", [])
            if isinstance(f.get("sha256"), str)
        }
    if re.match(r"^results/[^/]+\.json$", path) and isinstance(data, dict):
        manifest = data.get("data_manifest", {})
        if isinstance(manifest, dict):
            return {
                (k, v) for k, v in manifest.items() if isinstance(v, str) and MANIFEST_KEY.match(k)
            }
    return set()


def _is_provenance_digest(path: str, finding: dict[str, object]) -> bool:
    if finding.get("type") != "Hex High Entropy String":
        return False
    if path != "DATASET_REGISTRY.json" and not re.match(r"^results/[^/]+\.json$", path):
        return False
    line_number = finding.get("line_number")
    if not isinstance(line_number, int):
        return False
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    if not 1 <= line_number <= len(lines):
        return False
    match = DIGEST_LINE.match(lines[line_number - 1])
    if match is None:
        return False
    return (match.group(1), match.group(2)) in _registered_digests(path)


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
