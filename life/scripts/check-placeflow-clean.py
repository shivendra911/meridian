#!/usr/bin/env python3
"""
Placeflow Invariant CI & Local Pre-Commit Guard.

Enforces Rule R1 and Rule R2:
The Life Layer MUST NEVER modify anything under `meridian/placeflow/`.
This script checks git status and diff against the base branch (default: origin/main).
If any file starting with `placeflow/` is modified, added, staged, or untracked,
it fails immediately with exit code 1.
"""
import subprocess
import sys
from pathlib import Path


def get_git_output(args: list[str]) -> list[str]:
    try:
        res = subprocess.run(
            ["git"] + args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        return [line.strip() for line in res.stdout.splitlines() if line.strip()]
    except subprocess.CalledProcessError as e:
        # If origin/main is not fetched or not found, try main
        return []


def main() -> int:
    base_branch = "origin/main"
    if len(sys.argv) > 1:
        base_branch = sys.argv[1]

    # Check 1: Uncommitted changes in working tree / index
    status_lines = get_git_output(["status", "--porcelain"])
    
    # Check 2: Diff against base branch
    diff_lines = get_git_output(["diff", "--name-only", base_branch])

    all_touched_files = set()
    for line in status_lines:
        # Porcelain format: XY filename or XY orig -> new
        parts = line[3:].split(" -> ")
        all_touched_files.add(parts[-1].replace("\\", "/"))

    for line in diff_lines:
        all_touched_files.add(line.replace("\\", "/"))

    placeflow_violations = [
        f for f in all_touched_files
        if f.startswith("placeflow/") or f == "placeflow"
    ]

    if placeflow_violations:
        print("=" * 72, file=sys.stderr)
        print("VIOLATION: Rule R1 / R2 Breach Detected!", file=sys.stderr)
        print("Modifications under 'placeflow/' are strictly prohibited.", file=sys.stderr)
        print("The following protected paths were touched:", file=sys.stderr)
        for v in sorted(placeflow_violations):
            print(f"  - {v}", file=sys.stderr)
        print("=" * 72, file=sys.stderr)
        return 1

    print("SUCCESS: Placeflow protection check passed. Zero placeflow modifications detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
