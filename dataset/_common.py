"""Shared helpers for the dataset pipeline."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent


def load_repos(path: Path | None = None) -> list[dict[str, Any]]:
    repos_path = path or (ROOT / "repos.yaml")
    text = repos_path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "PyYAML is required to read dataset/repos.yaml. "
            "Install it with: pip install -r dataset/requirements.txt"
        ) from exc
    payload = yaml.safe_load(text) or {}
    repos = payload.get("repositories") or []
    if not isinstance(repos, list):
        raise SystemExit("dataset/repos.yaml must contain a 'repositories' list.")
    return repos


def api_request(base_url: str, method: str, path: str, payload: dict | None = None) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        base_url.rstrip("/") + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=60) as response:
            body = response.read()
            if not body:
                return None
            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                return json.loads(body.decode("utf-8"))
            return body
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"{method} {path} failed: {exc.code} {detail}") from exc
    except URLError as exc:
        raise SystemExit(f"{method} {path} failed: {exc}") from exc


def download_file(base_url: str, path: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = Request(base_url.rstrip("/") + path, method="GET")
    with urlopen(request, timeout=120) as response:
        dest.write_bytes(response.read())


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path
