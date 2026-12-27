"""Broader pipeline, storage, scanner, and API coverage tests."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from httpx import AsyncClient

from app.models.db_models import Analysis, AnalysisLog
from app.services import bandit_service, pylint_service, ruff_service, storage_service
from app.tasks import analysis_task


def _file_result(rel_path: str = "mod.py") -> dict:
    return {
        "rel_path": rel_path,
        "error": None,
        "file_metric": {
            "file_path": f"/tmp/{rel_path}",
            "relative_path": rel_path,
            "raw": {"loc": 4, "sloc": 3, "lloc": 3, "cloc": 0, "blank": 1, "comments_ratio": 0.0},
            "cc": {
                "cc_mean": 1,
                "cc_max": 1,
                "cc_min": 1,
                "cc_sum": 1,
                "cc_rank": "A",
                "num_functions": 1,
                "num_classes": 0,
                "num_methods": 0,
            },
            "mi": {"mi_score": 80, "mi_rank": "A"},
            "hal": {
                "h1": 1,
                "h2": 1,
                "n1": 1,
                "n2": 1,
                "vocabulary": 2,
                "length": 2,
                "calculated_length": 2,
                "volume": 2,
                "difficulty": 1,
                "effort": 2,
                "time": 1,
                "bugs_halstead": 0,
            },
            "pyl": {
                "pylint_score": 9,
                "pylint_errors": 0,
                "pylint_warnings": 0,
                "pylint_conventions": 0,
                "pylint_refactors": 0,
            },
            "dep": {
                "imports_count": 1,
                "stdlib_imports": 1,
                "third_party_imports": 0,
                "internal_imports": 0,
                "fan_out": 1,
                "imported_modules": ["os"],
            },
            "ruff": {"ruff_issues": 0, "ruff_errors": 0, "ruff_warnings": 0},
            "bandit": {"bandit_issues": 0, "bandit_high": 0, "bandit_medium": 0, "bandit_low": 0},
        },
        "class_metrics": [],
        "function_metrics": [
            {
                "file_path": f"/tmp/{rel_path}",
                "relative_path": rel_path,
                "class_name": None,
                "function_name": "main",
                "start_line": 1,
                "end_line": 2,
                "cc": 1,
                "cc_rank": "A",
                "vocabulary": 2,
            }
        ],
    }


def test_run_analysis_happy_path(tmp_path, monkeypatch):
    analysis_task._ensure_worker_schema()
    db = analysis_task.SessionLocal()
    analysis = Analysis(
        repo_url="https://github.com/pallets/flask",
        repo_name="flask",
        branch="main",
        status="pending",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    analysis_id = analysis.id
    db.close()

    repo = tmp_path / "repo"
    repo.mkdir()
    source = repo / "mod.py"
    source.write_text("def main():\n    return 1\n", encoding="utf-8")

    monkeypatch.setattr(analysis_task.git_service, "fetch_github_repo_size_mb", lambda *a, **k: 1.0)
    monkeypatch.setattr(
        analysis_task.git_service,
        "clone_repo",
        lambda *a, **k: {
            "path": str(repo),
            "commit_hash": "a" * 40,
            "branch": "main",
            "repo_name": "flask",
            "shallow": True,
        },
    )
    monkeypatch.setattr(analysis_task.git_service, "get_repo_size_mb", lambda p: 1.0)
    monkeypatch.setattr(
        analysis_task.git_service, "discover_python_files", lambda *a, **k: [str(source)]
    )
    monkeypatch.setattr(analysis_task.git_service, "cleanup_repo", lambda p: None)
    monkeypatch.setattr(analysis_task, "process_file_metrics", lambda *a, **k: _file_result())
    monkeypatch.setattr(analysis_task, "_publish_progress", lambda *a, **k: None)
    monkeypatch.setattr(analysis_task.cache_service, "invalidate_sync", lambda *a, **k: 0)
    monkeypatch.setattr(
        analysis_task.dependency_audit_service,
        "audit_project_dependencies",
        lambda p: {
            "declared_dependencies": 1,
            "dependency_manifest": "requirements.txt",
            "dependency_audit_status": "skipped",
            "dependency_vuln_count": None,
        },
    )

    analysis_task.run_analysis(analysis_id)

    db = analysis_task.SessionLocal()
    done = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    assert done.status == "done"
    assert done.total_files == 1
    db.close()


def test_run_analysis_marks_failure_when_clone_fails(monkeypatch):
    analysis_task._ensure_worker_schema()
    db = analysis_task.SessionLocal()
    analysis = Analysis(
        repo_url="https://github.com/pallets/flask",
        repo_name="flask",
        branch="main",
        status="pending",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    analysis_id = analysis.id
    db.close()

    monkeypatch.setattr(analysis_task.git_service, "fetch_github_repo_size_mb", lambda *a, **k: 1.0)
    monkeypatch.setattr(
        analysis_task.git_service,
        "clone_repo",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("clone failed")),
    )
    monkeypatch.setattr(analysis_task.git_service, "cleanup_repo", lambda p: None)
    monkeypatch.setattr(analysis_task, "_publish_progress", lambda *a, **k: None)

    analysis_task.run_analysis(analysis_id)
    db = analysis_task.SessionLocal()
    failed = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    assert failed.status == "failed"
    db.close()


def test_pylint_disabled_returns_none():
    assert pylint_service.extract_pylint_metrics("/tmp/missing.py") is None


def test_ruff_disabled_and_timeout(monkeypatch, tmp_path):
    settings = SimpleNamespace(ruff_enabled=False, ruff_timeout_sec=1)
    monkeypatch.setattr(ruff_service, "get_settings", lambda: settings)
    assert ruff_service.extract_ruff_metrics(str(tmp_path / "a.py")) is None

    settings.ruff_enabled = True
    monkeypatch.setattr(
        ruff_service.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(ruff_service.subprocess.TimeoutExpired("ruff", 1)),
    )
    assert ruff_service.extract_ruff_metrics(str(tmp_path / "a.py")) is None


def test_bandit_empty_output(monkeypatch, tmp_path):
    settings = SimpleNamespace(bandit_enabled=True, bandit_timeout_sec=1)
    monkeypatch.setattr(bandit_service, "get_settings", lambda: settings)
    monkeypatch.setattr(
        bandit_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="", stderr=""),
    )
    result = bandit_service.extract_bandit_metrics(str(tmp_path / "a.py"))
    assert result["bandit_issues"] == 0


def test_storage_helpers_without_s3():
    assert storage_service.upload_file("/tmp/x.csv", "x.csv") is False
    assert storage_service.download_file("x.csv") is None
    assert storage_service.generate_presigned_url("x.csv") is None
    analysis = SimpleNamespace(
        id=1, repo_name="repo", branch="main", tag=None, created_at=None, commit_hash=None
    )
    assert storage_service.delete_analysis_outputs(analysis) is False
    assert storage_service.upload_analysis_outputs(analysis, "/tmp") is False


def test_storage_upload_with_mocked_client(tmp_path, monkeypatch):
    local = tmp_path / "metrics_file.csv"
    local.write_text("a,b\n", encoding="utf-8")
    client = MagicMock()
    monkeypatch.setattr(storage_service, "is_s3_enabled", lambda: True)
    monkeypatch.setattr(storage_service, "_get_client", lambda: client)
    monkeypatch.setattr(
        storage_service, "get_settings", lambda: SimpleNamespace(s3_bucket="pymetrics")
    )
    assert storage_service.upload_file(str(local), "metrics_file.csv") is True
    client.upload_file.assert_called()


@pytest.mark.asyncio
async def test_analysis_logs_endpoint(client: AsyncClient, db_session):
    analysis = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(analysis)
    await db_session.commit()
    await db_session.refresh(analysis)
    db_session.add(AnalysisLog(analysis_id=analysis.id, message="cloned", step="cloning"))
    await db_session.commit()

    response = await client.get(f"/api/analyses/{analysis.id}/logs")
    assert response.status_code == 200
    assert response.json()[0]["message"] == "cloned"


@pytest.mark.asyncio
async def test_summary_includes_new_metrics(client: AsyncClient, db_session):
    from app.models.db_models import FileMetric

    analysis = Analysis(
        repo_url="https://github.com/test/repo",
        repo_name="repo",
        branch="main",
        status="done",
        total_files=1,
        total_classes=0,
        total_functions=1,
    )
    db_session.add(analysis)
    await db_session.commit()
    await db_session.refresh(analysis)
    db_session.add(
        FileMetric(
            analysis_id=analysis.id,
            file_path="/tmp/a.py",
            relative_path="a.py",
            loc=10,
            sloc=8,
            cc_mean=1.0,
            mi_score=70.0,
            pylint_score=8.0,
            ruff_issues=1,
            bandit_high=0,
            fan_in=2,
            fan_out=3,
        )
    )
    await db_session.commit()

    response = await client.get(f"/api/analyses/{analysis.id}/metrics/summary")
    assert response.status_code == 200
    names = {item["metric"] for item in response.json()["metrics"]}
    assert "ruff_issues" in names
    assert "fan_in" in names
