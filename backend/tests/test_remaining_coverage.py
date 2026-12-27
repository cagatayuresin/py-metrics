"""Targeted tests that close remaining backend coverage gaps."""

from __future__ import annotations

import json
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from app.main import _configure_logging, _JsonFormatter
from app.models.db_models import Analysis, ClassMetric, FileMetric, FunctionMetric
from app.services import (
    bandit_service,
    cache_service,
    dependency_audit_service,
    git_service,
    pylint_service,
    radon_service,
    ruff_service,
    storage_service,
)
from app.tasks import analysis_task


def test_pylint_extracts_counts_and_score(monkeypatch, tmp_path):
    settings = SimpleNamespace(pylint_enabled=True, pylint_timeout_sec=1)
    monkeypatch.setattr(pylint_service, "get_settings", lambda: settings)
    completed = SimpleNamespace(
        stdout=(
            "a.py:1:0: E0001: syntax error (syntax-error)\n"
            "a.py:2:0: W0611: unused import (unused-import)\n"
            "a.py:3:0: C0114: missing docstring (missing-module-docstring)\n"
            "a.py:4:0: R0903: too few methods (too-few-public-methods)\n"
            "Your code has been rated at 7.50/10\n"
        ),
        stderr="",
    )
    monkeypatch.setattr(pylint_service.subprocess, "run", lambda *a, **k: completed)
    result = pylint_service.extract_pylint_metrics(str(tmp_path / "a.py"))
    assert result["pylint_score"] == 7.5
    assert result["pylint_errors"] == 1
    assert result["pylint_warnings"] == 1
    assert result["pylint_conventions"] == 1
    assert result["pylint_refactors"] == 1


def test_pylint_timeout_and_bad_json(monkeypatch, tmp_path):
    settings = SimpleNamespace(pylint_enabled=True, pylint_timeout_sec=1)
    monkeypatch.setattr(pylint_service, "get_settings", lambda: settings)
    monkeypatch.setattr(
        pylint_service.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(
            pylint_service.subprocess.TimeoutExpired("pylint", 1)
        ),
    )
    assert pylint_service.extract_pylint_metrics(str(tmp_path / "a.py")) is None

    monkeypatch.setattr(
        pylint_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="[{bad", stderr="no score"),
    )
    result = pylint_service.extract_pylint_metrics(str(tmp_path / "a.py"))
    assert result["pylint_score"] is None
    assert pylint_service._parse_score("Your code has been rated at xx/10") is None


def test_ruff_and_bandit_error_paths(monkeypatch, tmp_path):
    ruff_settings = SimpleNamespace(ruff_enabled=True, ruff_timeout_sec=1)
    monkeypatch.setattr(ruff_service, "get_settings", lambda: ruff_settings)
    monkeypatch.setattr(
        ruff_service.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(OSError("missing")),
    )
    assert ruff_service.extract_ruff_metrics(str(tmp_path / "a.py")) is None
    monkeypatch.setattr(
        ruff_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="{bad", stderr=""),
    )
    assert ruff_service.extract_ruff_metrics(str(tmp_path / "a.py")) is None

    bandit_settings = SimpleNamespace(bandit_enabled=False, bandit_timeout_sec=1)
    monkeypatch.setattr(bandit_service, "get_settings", lambda: bandit_settings)
    assert bandit_service.extract_bandit_metrics(str(tmp_path / "a.py")) is None

    bandit_settings.bandit_enabled = True
    monkeypatch.setattr(
        bandit_service.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(
            bandit_service.subprocess.TimeoutExpired("bandit", 1)
        ),
    )
    assert bandit_service.extract_bandit_metrics(str(tmp_path / "a.py")) is None
    monkeypatch.setattr(
        bandit_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="{bad", stderr=""),
    )
    assert bandit_service.extract_bandit_metrics(str(tmp_path / "a.py")) is None
    monkeypatch.setattr(
        bandit_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(
            stdout=json.dumps({"results": [{"issue_severity": "MEDIUM"}]}),
            stderr="",
        ),
    )
    result = bandit_service.extract_bandit_metrics(str(tmp_path / "a.py"))
    assert result["bandit_medium"] == 1


def test_dependency_audit_enabled_paths(monkeypatch, tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\ndependencies = ["flask>=3", "radon"]\n',
        encoding="utf-8",
    )
    manifest, count = dependency_audit_service.find_dependency_manifest(str(tmp_path))
    assert manifest == "pyproject.toml"
    assert count == 2

    settings = SimpleNamespace(pip_audit_enabled=True, pip_audit_timeout_sec=1)
    monkeypatch.setattr(dependency_audit_service, "get_settings", lambda: settings)
    monkeypatch.setattr(
        dependency_audit_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(
            stdout=json.dumps({"dependencies": [{"name": "flask", "vulns": [{"id": "X"}]}]}),
            stderr="",
        ),
    )
    result = dependency_audit_service.audit_project_dependencies(str(tmp_path))
    assert result["dependency_audit_status"] == "ok"
    assert result["dependency_vuln_count"] == 1

    monkeypatch.setattr(
        dependency_audit_service.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(
            dependency_audit_service.subprocess.TimeoutExpired("pip-audit", 1)
        ),
    )
    assert (
        dependency_audit_service.audit_project_dependencies(str(tmp_path))[
            "dependency_audit_status"
        ]
        == "timeout"
    )

    monkeypatch.setattr(
        dependency_audit_service.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="", stderr=""),
    )
    assert (
        dependency_audit_service.audit_project_dependencies(str(tmp_path))[
            "dependency_audit_status"
        ]
        == "error"
    )

    empty = tmp_path / "empty"
    empty.mkdir()
    skipped = dependency_audit_service.audit_project_dependencies(str(empty))
    assert skipped["dependency_audit_status"] == "no_manifest"


@pytest.mark.asyncio
async def test_cache_roundtrip_with_fake_redis(monkeypatch):
    store: dict[str, str] = {}

    class _Redis:
        async def ping(self):
            return True

        async def get(self, key):
            return store.get(key)

        async def setex(self, key, ttl, value):
            store[key] = value

        async def scan_iter(self, pattern):
            prefix = pattern.rstrip("*")
            for key in list(store):
                if key.startswith(prefix):
                    yield key

        async def delete(self, *keys):
            for key in keys:
                store.pop(key, None)
            return len(keys)

    cache_service._redis_client = None
    monkeypatch.setattr(cache_service.aioredis, "from_url", lambda *a, **k: _Redis())
    assert await cache_service.set_cached("summary:1", {"ok": True}) is True
    assert await cache_service.get_cached("summary:1") == {"ok": True}
    assert await cache_service.invalidate("summary:*") == 1
    cache_service._redis_client = None


def test_invalidate_sync_deletes_keys(monkeypatch):
    client = MagicMock()
    client.scan_iter.return_value = ["cache:summary:1"]
    client.delete.return_value = 1
    monkeypatch.setattr("redis.from_url", lambda *a, **k: client)
    assert cache_service.invalidate_sync("summary:*") == 1


def test_storage_s3_client_paths(monkeypatch, tmp_path):
    storage_service._s3_client = None
    settings = SimpleNamespace(
        s3_endpoint_url="http://minio:9000",
        s3_access_key="k",
        s3_secret_key="s",
        s3_region="us-east-1",
        s3_bucket="pymetrics",
    )
    monkeypatch.setattr(storage_service, "get_settings", lambda: settings)
    client = MagicMock()
    client.head_bucket.side_effect = storage_service.ClientError(
        {"Error": {"Code": "404"}}, "HeadBucket"
    )
    monkeypatch.setattr(storage_service.boto3, "client", lambda *a, **k: client)
    assert storage_service._get_client() is client
    client.create_bucket.assert_called()

    local = tmp_path / "all_metrics.zip"
    local.write_bytes(b"zip")
    client.upload_file.side_effect = storage_service.ClientError({"Error": {"Code": "500"}}, "Put")
    assert storage_service.upload_file(str(local), "all_metrics.zip") is False

    client.get_object.return_value = {"Body": SimpleNamespace(read=lambda: b"csv")}
    assert storage_service.download_file("metrics.csv") == b"csv"
    client.get_object.side_effect = storage_service.ClientError({"Error": {"Code": "404"}}, "Get")
    assert storage_service.download_file("missing.csv") is None

    client.generate_presigned_url.return_value = "http://example/file"
    assert storage_service.generate_presigned_url("metrics.csv") == "http://example/file"

    analysis = SimpleNamespace(
        id=9, repo_name="flask", branch="main", tag=None, created_at=None, commit_hash="a" * 40
    )
    client.list_objects_v2.return_value = {"Contents": [{"Key": "flask/metrics.csv"}]}
    assert storage_service.delete_analysis_outputs(analysis) is True

    out = tmp_path / "outputs"
    from app.services.artifact_paths import analysis_output_dir

    analysis_dir = analysis_output_dir(str(out), analysis)
    import os

    os.makedirs(analysis_dir)
    with open(os.path.join(analysis_dir, "metrics_file.csv"), "w", encoding="utf-8") as handle:
        handle.write("a\n")
    monkeypatch.setattr(storage_service, "is_s3_enabled", lambda: True)
    monkeypatch.setattr(storage_service, "upload_file", lambda *a, **k: True)
    assert storage_service.upload_analysis_outputs(analysis, str(out)) is True
    storage_service._s3_client = None


def test_git_helpers_cover_edge_cases(tmp_path):
    with pytest.raises(ValueError):
        git_service.parse_github_owner_repo("https://github.com/only-owner")
    assert git_service.fetch_github_repo_size_mb("https://github.com/only-owner") is None

    class _Resp:
        def read(self):
            return b'{"size": "big"}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    with patch("app.services.git_service.urllib.request.urlopen", return_value=_Resp()):
        assert git_service.fetch_github_repo_size_mb("https://github.com/pallets/flask") is None

    (tmp_path / "a.py").write_text("x=1\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("y=2\n", encoding="utf-8")
    found = git_service.discover_python_files(str(tmp_path), skip_tests=False, max_files=1)
    assert len(found) == 1
    git_service.cleanup_repo(str(tmp_path / "missing"))


def test_radon_error_and_rank_paths():
    assert radon_service.extract_cc_metrics("def broken(") is None
    assert radon_service.extract_cc_for_functions("def broken(") == []
    assert radon_service.extract_mi_metrics("def broken(") is None
    low = radon_service.extract_mi_metrics("x=1\n" * 200)
    assert low is None or low["mi_rank"] in {"A", "B", "C"}
    empty_hal = radon_service.extract_halstead_metrics("")
    assert empty_hal is None or isinstance(empty_hal, dict)


def test_analysis_task_helpers_and_progress(monkeypatch):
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

    redis_client = MagicMock()
    monkeypatch.setattr(analysis_task, "_get_redis_client", lambda: redis_client)
    analysis_task._publish_progress(analysis_id, "cloning", 0.05, "clone")
    redis_client.publish.assert_called()

    class_row = analysis_task._build_class_row(
        analysis_id,
        {
            "file_path": "/tmp/a.py",
            "relative_path": "a.py",
            "class_name": "A",
            "wmc": 1,
        },
    )
    func_row = analysis_task._build_function_row(
        analysis_id,
        {
            "file_path": "/tmp/a.py",
            "relative_path": "a.py",
            "function_name": "main",
            "vocabulary": 2,
            "h1": 1,
        },
    )
    assert class_row["class_name"] == "A"
    assert func_row["function_name"] == "main"

    db = analysis_task.SessionLocal()
    analysis_task._bulk_insert(db, FileMetric, [])
    db.close()

    monkeypatch.setattr(
        analysis_task, "_get_redis_client", lambda: (_ for _ in ()).throw(RuntimeError("down"))
    )
    analysis_task._publish_progress(analysis_id, "failed", 1.0, "no redis")


def test_json_logging_formatter():
    record = logging.LogRecord("app", logging.INFO, __file__, 1, "hello", (), None)
    record.request_id = "abc"
    payload = json.loads(_JsonFormatter().format(record))
    assert payload["message"] == "hello"
    _configure_logging(SimpleNamespace(environment="production", log_format="json"))
    _configure_logging(SimpleNamespace(environment="development", log_format="text"))


@pytest.mark.asyncio
async def test_batch_rejects_empty_and_oversize(client: AsyncClient):
    response = await client.post("/api/analyses/batch", json={"repo_urls": ["not-a-url"]})
    assert response.status_code == 400

    too_many = [f"https://github.com/org/repo{i}" for i in range(1001)]
    response = await client.post("/api/analyses/batch", json={"repo_urls": too_many})
    assert response.status_code in {413, 422}


@pytest.mark.asyncio
async def test_rerun_missing_and_class_search(client: AsyncClient, db_session):
    response = await client.post("/api/analyses/999/rerun")
    assert response.status_code == 404

    analysis = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(analysis)
    await db_session.commit()
    await db_session.refresh(analysis)
    db_session.add(
        ClassMetric(
            analysis_id=analysis.id,
            file_path="/tmp/a.py",
            relative_path="a.py",
            class_name="Widget",
            wmc=2,
        )
    )
    db_session.add(
        FunctionMetric(
            analysis_id=analysis.id,
            file_path="/tmp/a.py",
            relative_path="a.py",
            function_name="build",
            cc=1,
        )
    )
    await db_session.commit()

    classes = await client.get(
        f"/api/analyses/{analysis.id}/metrics/classes",
        params={"search": "Widget", "sort_by": "wmc", "sort_dir": "asc"},
    )
    assert classes.status_code == 200
    assert classes.json()["total"] == 1
    functions = await client.get(
        f"/api/analyses/{analysis.id}/metrics/functions",
        params={"search": "build"},
    )
    assert functions.json()["total"] == 1


@pytest.mark.asyncio
async def test_summary_uses_cache(client: AsyncClient, db_session):
    analysis = Analysis(
        repo_url="https://github.com/test/repo",
        repo_name="repo",
        branch="main",
        status="done",
        total_files=0,
        total_classes=0,
        total_functions=0,
    )
    db_session.add(analysis)
    await db_session.commit()
    await db_session.refresh(analysis)
    cached = {
        "repo_url": analysis.repo_url,
        "repo_name": analysis.repo_name,
        "commit_hash": None,
        "analysis_date": analysis.created_at.isoformat() if analysis.created_at else None,
        "total_files": 0,
        "total_classes": 0,
        "total_functions": 0,
        "metrics": [],
    }
    with patch("app.routers.metrics.cache_service.get_cached", AsyncMock(return_value=cached)):
        response = await client.get(f"/api/analyses/{analysis.id}/metrics/summary")
    assert response.status_code == 200
    assert response.json()["repo_name"] == "repo"


@pytest.mark.asyncio
async def test_download_s3_fallback(client: AsyncClient, db_session):
    analysis = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(analysis)
    await db_session.commit()
    await db_session.refresh(analysis)

    with (
        patch("app.routers.download.storage_service.is_s3_enabled", return_value=True),
        patch(
            "app.routers.download.storage_service.generate_presigned_url",
            return_value="http://minio/file",
        ),
    ):
        response = await client.get(
            f"/api/analyses/{analysis.id}/download/file", follow_redirects=False
        )
    assert response.status_code in {307, 302}

    with (
        patch("app.routers.download.storage_service.is_s3_enabled", return_value=True),
        patch(
            "app.routers.download.storage_service.generate_presigned_url",
            return_value=None,
        ),
        patch(
            "app.routers.download.storage_service.download_file",
            return_value=b"col\n1\n",
        ),
    ):
        streamed = await client.get(f"/api/analyses/{analysis.id}/download/file")
    assert streamed.status_code == 200
    assert streamed.content.startswith(b"col")


@pytest.mark.asyncio
async def test_auth_inactive_user(client: AsyncClient, db_session):
    import os

    from app.config import get_settings
    from app.models.user_model import User
    from app.services.auth_service import hash_password

    prev_enabled = os.environ.get("AUTH_ENABLED")
    prev_secret = os.environ.get("SECRET_KEY")
    os.environ["AUTH_ENABLED"] = "true"
    os.environ["SECRET_KEY"] = "test-secret-" + "a" * 50
    get_settings.cache_clear()
    try:
        db_session.add(
            User(
                email="off@example.com",
                hashed_password=hash_password("secret123"),
                is_active=False,
            )
        )
        await db_session.commit()
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "off@example.com",
                "password": "secret123",
            },
        )
        assert response.status_code == 403
    finally:
        if prev_enabled is None:
            os.environ.pop("AUTH_ENABLED", None)
        else:
            os.environ["AUTH_ENABLED"] = prev_enabled
        if prev_secret is None:
            os.environ.pop("SECRET_KEY", None)
        else:
            os.environ["SECRET_KEY"] = prev_secret
        get_settings.cache_clear()
