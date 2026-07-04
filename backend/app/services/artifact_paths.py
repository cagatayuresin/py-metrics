"""Helpers for deterministic analysis artifact paths."""
from __future__ import annotations

import os
import re
from datetime import timezone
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
            created_at = created_at.astimezone(timezone.utc)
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
    legacy = legacy_analysis_output_dir(base_dir, getattr(analysis, "id"))
    return [preferred] if preferred == legacy else [preferred, legacy]


def object_prefix(analysis: Any) -> str:
    return f"{analysis_artifact_slug(analysis)}/"


def legacy_object_prefix(analysis_id: int) -> str:
    return f"{legacy_analysis_slug(analysis_id)}/"


def object_key(analysis: Any, filename: str) -> str:
    return f"{object_prefix(analysis)}{filename}"


def object_key_candidates(analysis: Any, filename: str) -> list[str]:
    preferred = object_key(analysis, filename)
    legacy = f"{legacy_object_prefix(getattr(analysis, 'id'))}{filename}"
    return [preferred] if preferred == legacy else [preferred, legacy]
