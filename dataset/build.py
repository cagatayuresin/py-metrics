#!/usr/bin/env python3
"""Submit repositories from repos.yaml and download completed CSV artifacts."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from _common import ROOT, api_request, download_file, ensure_dir, load_repos


TERMINAL = {"done", "failed"}


def wait_for_analysis(base_url: str, analysis_id: int, timeout_sec: int) -> dict:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        payload = api_request(base_url, "GET", f"/api/analyses/{analysis_id}")
        if payload.get("status") in TERMINAL:
            return payload
        time.sleep(5)
    raise SystemExit(f"Timed out waiting for analysis {analysis_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--repos", default=str(ROOT / "repos.yaml"))
    parser.add_argument("--output-dir", default=str(ROOT / "output"))
    parser.add_argument("--timeout-sec", type=int, default=3600)
    parser.add_argument("--tag", default="dataset")
    args = parser.parse_args()

    repos = load_repos(Path(args.repos))
    if not repos:
        raise SystemExit("dataset/repos.yaml has no repositories yet.")

    output_dir = ensure_dir(Path(args.output_dir))
    manifest = []

    for entry in repos:
        url = entry.get("url")
        if not url:
            raise SystemExit(f"Repository entry is missing url: {entry}")
        payload = {
            "repo_url": url,
            "tag": args.tag,
        }
        if entry.get("ref"):
            payload["ref"] = entry["ref"]
        created = api_request(args.base_url, "POST", "/api/analyses", payload)
        analysis_id = created["id"]
        finished = wait_for_analysis(args.base_url, analysis_id, args.timeout_sec)
        record = {
            "id": analysis_id,
            "url": url,
            "status": finished.get("status"),
            "commit_hash": finished.get("commit_hash"),
            "error_message": finished.get("error_message"),
            "category": entry.get("category"),
            "license": entry.get("license"),
        }
        manifest.append(record)
        if finished.get("status") != "done":
            print(f"FAILED {url}: {finished.get('error_message')}")
            continue

        repo_dir = ensure_dir(output_dir / f"{analysis_id}_{finished.get('repo_name', 'repo')}")
        for kind in ("file", "class", "function", "summary", "all"):
            suffix = "zip" if kind == "all" else "csv"
            download_file(
                args.base_url,
                f"/api/analyses/{analysis_id}/download/{kind}",
                repo_dir / f"metrics_{kind}.{suffix}" if kind != "all" else repo_dir / "all_metrics.zip",
            )
        print(f"OK {url} -> {repo_dir}")

    manifest_path = output_dir / "build_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {manifest_path}")


if __name__ == "__main__":
    main()
