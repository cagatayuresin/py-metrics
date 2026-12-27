#!/usr/bin/env python3
"""Merge per-analysis CSV files into a versioned release."""
from __future__ import annotations

import argparse
from pathlib import Path

from _common import ROOT, ensure_dir, read_csv, write_csv

TABLES = {
    "file": "metrics_file.csv",
    "class": "metrics_class.csv",
    "function": "metrics_function.csv",
    "summary": "metrics_summary.csv",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(ROOT / "output"))
    parser.add_argument("--release-dir", default=str(ROOT / "release"))
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    release_dir = ensure_dir(Path(args.release_dir))
    run_dirs = sorted(p for p in output_dir.iterdir() if p.is_dir())
    if not run_dirs:
        raise SystemExit("No analysis output directories to merge.")

    for level, filename in TABLES.items():
        rows = []
        fieldnames = None
        for run_dir in run_dirs:
            path = run_dir / filename
            if not path.exists():
                continue
            chunk = read_csv(path)
            if chunk and fieldnames is None:
                fieldnames = list(chunk[0].keys())
            rows.extend(chunk)
        dest = release_dir / f"pymetrics_{args.version}_{level}.csv"
        write_csv(dest, rows, fieldnames)
        print(f"Wrote {dest} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
