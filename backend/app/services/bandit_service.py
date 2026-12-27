"""Bandit security metrics for a single Python file."""

from __future__ import annotations

import json
import logging
import subprocess
import sys

from app.config import get_settings

logger = logging.getLogger(__name__)


def extract_bandit_metrics(file_path: str) -> dict | None:
    """Run Bandit on one file and return severity counts.

    Returns ``None`` when Bandit is disabled or the subprocess fails.
    """
    settings = get_settings()
    if not settings.bandit_enabled:
        return None

    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "bandit",
                "-f",
                "json",
                "-q",
                file_path,
            ],
            capture_output=True,
            text=True,
            timeout=settings.bandit_timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        logger.warning("Bandit timed out for %s", file_path)
        return None
    except (OSError, ValueError) as exc:
        logger.warning("Bandit failed to start for %s: %s", file_path, exc)
        return None

    payload_text = result.stdout.strip() or result.stderr.strip()
    if not payload_text:
        return {
            "bandit_issues": 0,
            "bandit_high": 0,
            "bandit_medium": 0,
            "bandit_low": 0,
        }

    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError:
        logger.debug("Could not parse Bandit JSON for %s", file_path)
        return None

    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        results = []

    high = medium = low = 0
    for item in results:
        severity = str(item.get("issue_severity") or "").upper()
        if severity == "HIGH":
            high += 1
        elif severity == "MEDIUM":
            medium += 1
        elif severity == "LOW":
            low += 1

    return {
        "bandit_issues": high + medium + low,
        "bandit_high": high,
        "bandit_medium": medium,
        "bandit_low": low,
    }
