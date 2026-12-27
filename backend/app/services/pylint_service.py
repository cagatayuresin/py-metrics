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
import re
import subprocess
import sys

from app.config import get_settings

logger = logging.getLogger(__name__)
_MESSAGE_RE = re.compile(r":\s*([A-Z]\d+):")


def _parse_score(text: str) -> float | None:
    """Parse a pylint score line like ``Your code has been rated at 7.85/10``."""
    for line in text.split("\n"):
        if "rated at" in line:
            try:
                score_str = line.split("rated at", 1)[1].split("/", 1)[0].strip()
                return float(score_str)
            except (ValueError, IndexError):
                return None
    return None


def extract_pylint_metrics(file_path: str) -> dict | None:
    """Run pylint on a single file and return a metrics dict.

    Returns ``None`` on timeout, parse failure, or when pylint is disabled
    via settings — callers must handle the ``None`` case.
    """
    settings = get_settings()
    if not settings.pylint_enabled:
        return None

    timeout = settings.pylint_timeout_sec

    try:
        # Pylint 3 JSON output omits the score line, so use text output and
        # recover both message IDs and the rated-at score from stdout.
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pylint",
                file_path,
                "--output-format=text",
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

    errors = warnings = conventions = refactors = 0
    stdout = result.stdout or ""
    if stdout.lstrip().startswith("["):
        try:
            messages = json.loads(stdout)
        except json.JSONDecodeError:
            logger.debug("Could not parse pylint JSON output for %s", file_path)
            messages = []
        errors = sum(1 for m in messages if m.get("type") == "error")
        warnings = sum(1 for m in messages if m.get("type") == "warning")
        conventions = sum(1 for m in messages if m.get("type") == "convention")
        refactors = sum(1 for m in messages if m.get("type") == "refactor")
    else:
        for match in _MESSAGE_RE.finditer(stdout):
            kind = match.group(1)[0]
            if kind in {"E", "F"}:
                errors += 1
            elif kind == "W":
                warnings += 1
            elif kind == "C":
                conventions += 1
            elif kind == "R":
                refactors += 1

    parsed_score = _parse_score(result.stderr)
    if parsed_score is None:
        parsed_score = _parse_score(stdout)

    return {
        "pylint_score": round(parsed_score, 2) if parsed_score is not None else None,
        "pylint_errors": errors,
        "pylint_warnings": warnings,
        "pylint_conventions": conventions,
        "pylint_refactors": refactors,
    }
