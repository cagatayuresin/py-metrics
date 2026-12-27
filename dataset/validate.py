#!/usr/bin/env python3
"""Validate downloaded per-analysis CSV files."""
from __future__ import annotations

import argparse
from pathlib import Path

from _common import ROOT, read_csv

REQUIRED = {
    "metrics_file.csv": {"repo_url", "relative_path", "granularity"},
    "metrics_class.csv": {"repo_url", "relative_path", "class_name", "granularity"},
    "metrics_function.csv": {"repo_url", "relative_path", "function_name", "granularity"},
    "metrics_summary.csv": {"repo_url", "repo_name", "total_files"},
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(ROOT / "output"))
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        raise SystemExit(f"Output directory not found: {output_dir}")

    errors: list[str] = []
    run_dirs = [p for p in output_dir.iterdir() if p.is_dir()]
    if not run_dirs:
        errors.append("No analysis output directories found.")

    for run_dir in run_dirs:
        for filename, required in REQUIRED.items():
            path = run_dir / filename
            if not path.exists():
                errors.append(f"{run_dir.name}: missing {filename}")
                continue
            rows = read_csv(path)
            if not rows:
                errors.append(f"{run_dir.name}: {filename} has no rows")
                continue
            missing = required - set(rows[0].keys())
            if missing:
                errors.append(f"{run_dir.name}: {filename} missing columns {sorted(missing)}")
            if args.strict:
                for index, row in enumerate(rows, start=1):
                    if not row.get("repo_url"):
                        errors.append(f"{run_dir.name}: {filename} row {index} has empty repo_url")

    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print(f"Validated {len(run_dirs)} analysis directories.")


if __name__ == "__main__":
    main()
