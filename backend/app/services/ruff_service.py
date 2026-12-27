"""Ruff lint metrics for a single Python file."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import sys

from app.config import get_settings

logger = logging.getLogger(__name__)

_ERROR_PREFIXES = ("E", "F")


def _ruff_command(file_path: str) -> list[str]:
    """Prefer the installed Ruff binary; ``python -m ruff`` misses prefix installs."""
    binary = shutil.which("ruff")
    prefix = [binary] if binary else [sys.executable, "-m", "ruff"]
    return [
        *prefix,
        "check",
        file_path,
        "--output-format=json",
        "--exit-zero",
        "--no-cache",
        "--isolated",
    ]


def extract_ruff_metrics(file_path: str) -> dict | None:
    """Run Ruff on one file and return issue counts.

    Returns ``None`` when Ruff is disabled or the subprocess fails.
    """
    settings = get_settings()
    if not settings.ruff_enabled:
        return None

    try:
        result = subprocess.run(
            _ruff_command(file_path),
            capture_output=True,
            text=True,
            timeout=settings.ruff_timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        logger.warning("Ruff timed out for %s", file_path)
        return None
    except (OSError, ValueError) as exc:
        logger.warning("Ruff failed to start for %s: %s", file_path, exc)
        return None

    stdout = (result.stdout or "").strip()
    if getattr(result, "returncode", 0) != 0 and not stdout:
        logger.warning(
            "Ruff failed for %s: %s",
            file_path,
            (result.stderr or "").strip() or f"exit {result.returncode}",
        )
        return None

    issues: list[dict] = []
    if stdout:
        try:
            parsed = json.loads(stdout)
            if isinstance(parsed, list):
                issues = parsed
            else:
                logger.debug("Unexpected Ruff JSON for %s", file_path)
                return None
        except json.JSONDecodeError:
            logger.debug("Could not parse Ruff JSON for %s", file_path)
            return None

    errors = 0
    warnings = 0
    for issue in issues:
        code = str(issue.get("code") or "")
        if code.startswith(_ERROR_PREFIXES):
            errors += 1
        else:
            warnings += 1

    return {
        "ruff_issues": len(issues),
        "ruff_errors": errors,
        "ruff_warnings": warnings,
    }
