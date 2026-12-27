"""Tests for artifact path helpers."""

from datetime import UTC, datetime
from types import SimpleNamespace

from app.services.artifact_paths import (
    analysis_artifact_slug,
    download_filename,
    object_key_candidates,
    output_dir_candidates,
    slug_component,
    zip_member_name,
)


def test_slug_component_sanitizes():
    assert slug_component("Flask.git") == "flask"
    assert slug_component("!!!") == "unknown"


def test_analysis_artifact_slug_contains_repo_and_id():
    analysis = SimpleNamespace(
        repo_name="flask",
        branch="main",
        tag="baseline",
        created_at=datetime(2026, 5, 3, 0, 21, 14, tzinfo=UTC),
        id=3,
        commit_hash="1a2b3c4d5e6f9999",
    )
    slug = analysis_artifact_slug(analysis)
    assert slug.startswith("flask__20260503-002114__ref-main__a3")
    assert "label-baseline" in slug
    assert "sha-1a2b3c4d5e6f" in slug


def test_output_dir_candidates_include_legacy():
    analysis = SimpleNamespace(
        repo_name="repo",
        branch="main",
        tag=None,
        created_at=None,
        id=9,
        commit_hash=None,
    )
    dirs = output_dir_candidates("/data/outputs", analysis)
    assert dirs[-1].endswith("analysis_9")
    keys = object_key_candidates(analysis, "metrics_file.csv")
    assert keys[-1] == "analysis_9/metrics_file.csv"


def test_download_filename_includes_repo_date_ref_and_commit():
    analysis = SimpleNamespace(
        repo_name="flask",
        branch="main",
        tag="baseline",
        created_at=datetime(2026, 5, 3, 0, 21, 14, tzinfo=UTC),
        id=3,
        commit_hash="1a2b3c4d5e6f9999",
    )
    name = download_filename(analysis, "file")
    assert name.startswith("flask__20260503-002114__ref-main__a3")
    assert "label-baseline" in name
    assert name.endswith("__sha-1a2b3c4d5e6f__file.csv")
    assert zip_member_name(analysis, "metrics_class.csv").endswith("__class.csv")
    assert zip_member_name(analysis, "notes.txt") == "notes.txt"
