"""Project-level declared dependency discovery and optional vulnerability audit."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys

from app.config import get_settings

logger = logging.getLogger(__name__)

_REQUIREMENT_LINE = re.compile(r"^[A-Za-z0-9_.-]+")
_PYPROJECT_DEP = re.compile(r"""^\s*["']?([A-Za-z0-9_.-]+)""")


def _read_text(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def _count_requirements(path: str) -> int:
    count = 0
    for raw in _read_text(path).splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        if _REQUIREMENT_LINE.match(line):
            count += 1
    return count


def _count_pyproject_dependencies(path: str) -> int:
    text = _read_text(path)
    in_deps = False
    count = 0
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("dependencies") and "=" in line and "[" in line:
            in_deps = True
            if "]" in line and line.endswith("]"):
                inner = line.split("[", 1)[1].rsplit("]", 1)[0]
                count += len([p for p in inner.split(",") if p.strip().strip("\"'")])
                in_deps = False
            continue
        if in_deps:
            if line.startswith("]"):
                break
            if _PYPROJECT_DEP.match(line):
                count += 1
    return count


def find_dependency_manifest(repo_path: str) -> tuple[str | None, int]:
    """Return ``(relative_manifest, declared_count)``."""
    candidates = [
        "requirements.txt",
        "requirements/prod.txt",
        "requirements/base.txt",
        "pyproject.toml",
    ]
    for rel in candidates:
        path = os.path.join(repo_path, rel)
        if not os.path.isfile(path):
            continue
        if rel.endswith(".txt"):
            return rel, _count_requirements(path)
        return rel, _count_pyproject_dependencies(path)
    return None, 0


def audit_project_dependencies(repo_path: str) -> dict:
    """Inspect declared dependencies and optionally run pip-audit."""
    manifest, declared = find_dependency_manifest(repo_path)
    result = {
        "declared_dependencies": declared,
        "dependency_manifest": manifest,
        "dependency_audit_status": "no_manifest" if manifest is None else "skipped",
        "dependency_vuln_count": None,
    }
    settings = get_settings()
    if not settings.pip_audit_enabled:
        if manifest is not None:
            result["dependency_audit_status"] = "skipped"
        return result
    if manifest is None:
        return result

    manifest_path = os.path.join(repo_path, manifest)
    command = [sys.executable, "-m", "pip_audit", "-f", "json", "--progress-spinner", "off"]
    if manifest.endswith(".txt"):
        command.extend(["-r", manifest_path])
    else:
        command.extend(["--path", repo_path])

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=settings.pip_audit_timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        result["dependency_audit_status"] = "timeout"
        return result
    except (OSError, ValueError) as exc:
        logger.warning("pip-audit failed to start: %s", exc)
        result["dependency_audit_status"] = "error"
        return result

    payload_text = completed.stdout.strip()
    if not payload_text:
        result["dependency_audit_status"] = "error"
        return result
    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError:
        result["dependency_audit_status"] = "error"
        return result

    vulns = 0
    dependencies = payload.get("dependencies") if isinstance(payload, dict) else payload
    if isinstance(dependencies, list):
        for dep in dependencies:
            vulns += len(dep.get("vulns") or [])
    result["dependency_vuln_count"] = vulns
    result["dependency_audit_status"] = "ok"
    return result
