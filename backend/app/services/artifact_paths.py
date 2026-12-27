"""Helpers for deterministic analysis artifact paths."""

from __future__ import annotations

import os
import re
from datetime import UTC
from typing import Any

_SAFE_CHARS_RE = re.compile(r"[^A-Za-z0-9._-]+")


def slug_component(value: Any, fallback: str = "unknown", max_length: int = 80) -> str:
    """Return a filesystem- and object-key-safe slug component."""
    text = str(value or "").strip()
    text = re.sub(r"\.git$", "", text, flags=re.IGNORECASE)
    text = _SAFE_CHARS_RE.sub("-", text)
    text = text.strip("._-").lower()
    if not text:
        text = fallback
    return text[:max_length].strip("._-") or fallback


_DOWNLOAD_SUFFIX = {
    "file": "file.csv",
    "class": "class.csv",
    "function": "function.csv",
    "summary": "summary.csv",
    "all": "all.zip",
}

_ZIP_MEMBERS = {
    "metrics_file.csv": "file",
    "metrics_class.csv": "class",
    "metrics_function.csv": "function",
    "metrics_summary.csv": "summary",
}


def analysis_artifact_slug(analysis: Any) -> str:
    """Build a stable, human-readable artifact prefix for an analysis run."""
    repo = slug_component(getattr(analysis, "repo_name", None), "repo", 72)
    ref = slug_component(
        getattr(analysis, "branch", None) or getattr(analysis, "tag", None),
        "default",
        72,
    )

    created_at = getattr(analysis, "created_at", None)
    if created_at:
        if getattr(created_at, "tzinfo", None):
            created_at = created_at.astimezone(UTC)
        created = created_at.strftime("%Y%m%d-%H%M%S")
    else:
        created = "undated"

    analysis_id = getattr(analysis, "id", None) or "x"
    parts = [repo, created, f"ref-{ref}", f"a{analysis_id}"]

    label = getattr(analysis, "tag", None)
    if label:
        parts.append(f"label-{slug_component(label, 'label', 48)}")

    commit_hash = getattr(analysis, "commit_hash", None)
    if commit_hash:
        parts.append(f"sha-{slug_component(str(commit_hash)[:12], 'unknown', 12)}")

    return "__".join(parts)


def legacy_analysis_slug(analysis_id: int) -> str:
    """Return the pre-0.1 artifact directory prefix."""
    return f"analysis_{analysis_id}"


def analysis_output_dir(base_dir: str, analysis: Any) -> str:
    return os.path.join(base_dir, analysis_artifact_slug(analysis))


def legacy_analysis_output_dir(base_dir: str, analysis_id: int) -> str:
    return os.path.join(base_dir, legacy_analysis_slug(analysis_id))


def output_dir_candidates(base_dir: str, analysis: Any) -> list[str]:
    """Return the preferred directory followed by the legacy fallback."""
    preferred = analysis_output_dir(base_dir, analysis)
    legacy = legacy_analysis_output_dir(base_dir, analysis.id)
    return [preferred] if preferred == legacy else [preferred, legacy]


def object_prefix(analysis: Any) -> str:
    return f"{analysis_artifact_slug(analysis)}/"


def legacy_object_prefix(analysis_id: int) -> str:
    return f"{legacy_analysis_slug(analysis_id)}/"


def object_key(analysis: Any, filename: str) -> str:
    return f"{object_prefix(analysis)}{filename}"


def object_key_candidates(analysis: Any, filename: str) -> list[str]:
    preferred = object_key(analysis, filename)
    legacy = f"{legacy_object_prefix(analysis.id)}{filename}"
    return [preferred] if preferred == legacy else [preferred, legacy]


def download_filename(analysis: Any, file_type: str) -> str:
    """Return a download name that identifies repo, date, ref, and commit."""
    suffix = _DOWNLOAD_SUFFIX.get(file_type)
    if suffix is None:
        raise ValueError(f"Unknown download type: {file_type}")
    return f"{analysis_artifact_slug(analysis)}__{suffix}"


def zip_member_name(analysis: Any, stored_name: str) -> str:
    """Map an on-disk CSV name to the descriptive name used inside ZIP exports."""
    file_type = _ZIP_MEMBERS.get(stored_name)
    if file_type is None:
        return stored_name
    return download_filename(analysis, file_type)
