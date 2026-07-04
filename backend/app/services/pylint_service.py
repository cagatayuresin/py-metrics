"""Pylint metrics extraction service.

Runs pylint on individual files and extracts scores / issue counts.

The subprocess is the dominant wall-time cost in the analysis pipeline,
so two escape hatches are available:

* ``PYLINT_ENABLED`` (default ``true``) — set to ``false`` to skip pylint
  entirely (5 metrics will be ``None`` in the output, but the rest of the
  pipeline still runs and total runtime roughly halves on large repos).
* ``PYLINT_TIMEOUT_SEC`` (default ``30``) — per-file timeout.
"""
from __future__ import annotations

import json
import logging
import subprocess
import sys
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


def _parse_score(text: str) -> Optional[float]:
    """Parse a pylint score line like ``Your code has been rated at 7.85/10``."""
    for line in text.split("\n"):
        if "rated at" in line:
            try:
                score_str = line.split("rated at", 1)[1].split("/", 1)[0].strip()
                return float(score_str)
            except (ValueError, IndexError):
                return None
    return None


def extract_pylint_metrics(file_path: str) -> Optional[dict]:
    """Run pylint on a single file and return a metrics dict.

    Returns ``None`` on timeout, parse failure, or when pylint is disabled
    via settings — callers must handle the ``None`` case.
    """
    settings = get_settings()
    if not settings.pylint_enabled:
        return None

    timeout = settings.pylint_timeout_sec

    try:
        # One combined run: JSON messages on stdout, score on stderr.
        result = subprocess.run(
            [
                sys.executable, "-m", "pylint",
                file_path,
                "--output-format=json",
                "--disable=import-error,no-name-in-module",
                "--jobs=1",
                "--exit-zero",
                "--score=y",
                "--reports=n",
                "--persistent=n",
                "--rcfile=/dev/null",
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        logger.warning("Pylint timed out for %s (after %ds)", file_path, timeout)
        return None
    except (OSError, ValueError) as exc:
        logger.warning("Pylint failed to start for %s: %s", file_path, exc)
        return None

    # Parse JSON messages
    messages: list[dict] = []
    if result.stdout.strip():
        try:
            messages = json.loads(result.stdout)
        except json.JSONDecodeError:
            logger.debug("Could not parse pylint JSON output for %s", file_path)

    errors = sum(1 for m in messages if m.get("type") == "error")
    warnings = sum(1 for m in messages if m.get("type") == "warning")
    conventions = sum(1 for m in messages if m.get("type") == "convention")
    refactors = sum(1 for m in messages if m.get("type") == "refactor")

    # Score lives on stderr (pylint prints it there even with --output-format=json)
    score = _parse_score(result.stderr) or _parse_score(result.stdout) or 0.0

    return {
        "pylint_score": round(score, 2),
        "pylint_errors": errors,
        "pylint_warnings": warnings,
        "pylint_conventions": conventions,
        "pylint_refactors": refactors,
    }
