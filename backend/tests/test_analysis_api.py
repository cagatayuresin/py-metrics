"""
Tests for Analysis API endpoints.
"""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.models.db_models import Analysis


@pytest.mark.asyncio
async def test_create_analysis(client: AsyncClient):
    """POST /api/analyses should create a new analysis and return 201."""
    with patch("app.routers.analysis.run_analysis") as mock_task:
        mock_task.delay.return_value = None
        response = await client.post(
            "/api/analyses",
            json={
                "repo_url": "https://github.com/psf/requests",
                "branch": "main",
                "tag": "test",
            },
        )
    assert response.status_code == 201
    data = response.json()
    assert data["repo_name"] == "requests"
    assert data["branch"] == "main"
    assert data["status"] == "pending"
    assert data["tag"] == "test"


@pytest.mark.asyncio
async def test_create_analysis_extracts_repo_name(client: AsyncClient):
    """Repo name should be extracted from the URL."""
    with patch("app.routers.analysis.run_analysis") as mock_task:
        mock_task.delay.return_value = None
        response = await client.post(
            "/api/analyses",
            json={
                "repo_url": "https://github.com/pallets/flask.git",
            },
        )
    assert response.status_code == 201
    assert response.json()["repo_name"] == "flask"


@pytest.mark.asyncio
async def test_create_analysis_accepts_pinned_ref(client: AsyncClient):
    """Dataset builds can pin a tag or commit-like ref."""
    with patch("app.routers.analysis.run_analysis") as mock_task:
        mock_task.delay.return_value = None
        response = await client.post(
            "/api/analyses",
            json={
                "repo_url": "https://github.com/psf/requests",
                "ref": "v2.32.3",
            },
        )

    assert response.status_code == 201
    assert response.json()["branch"] == "v2.32.3"


@pytest.mark.asyncio
async def test_create_batch_analysis_queues_valid_unique_urls(client: AsyncClient):
    """POST /api/analyses/batch should bulk-create valid unique analyses."""
    with patch("app.routers.analysis.run_analysis") as mock_task:
        mock_task.delay.return_value = None
        response = await client.post(
            "/api/analyses/batch",
            json={
                "repo_urls": [
                    "https://github.com/pallets/flask",
                    "https://github.com/psf/requests",
                    "https://github.com/pallets/flask",
                    "not-a-url",
                ],
                "branch": "main",
                "tag": "nightly-batch",
            },
        )

    assert response.status_code == 201
    data = response.json()
    assert data["accepted"] == 2
    assert data["rejected"] == 2
    assert [a["repo_name"] for a in data["analyses"]] == ["flask", "requests"]
    assert all(a["tag"] == "nightly-batch" for a in data["analyses"])
    assert mock_task.delay.call_count == 2


@pytest.mark.asyncio
async def test_active_progress_lists_only_running_analyses(client: AsyncClient, db_session):
    """GET /api/analyses/active-progress should be a compact polling endpoint."""
    active = Analysis(
        repo_url="https://github.com/test/active",
        repo_name="active",
        branch="main",
        status="analyzing",
    )
    pending = Analysis(
        repo_url="https://github.com/test/pending",
        repo_name="pending",
        branch="main",
        status="pending",
    )
    done = Analysis(
        repo_url="https://github.com/test/done", repo_name="done", branch="main", status="done"
    )
    db_session.add_all([active, pending, done])
    await db_session.commit()

    response = await client.get("/api/analyses/active-progress")

    assert response.status_code == 200
    data = response.json()
    assert data["total_active"] == 2
    assert {a["repo_name"] for a in data["analyses"]} == {"active", "pending"}
    assert all(0 <= a["progress"] <= 1 for a in data["analyses"])


@pytest.mark.asyncio
async def test_list_analyses_empty(client: AsyncClient):
    """GET /api/analyses should return empty list initially."""
    response = await client.get("/api/analyses")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["analyses"] == []


@pytest.mark.asyncio
async def test_list_analyses_with_data(client: AsyncClient, db_session):
    """GET /api/analyses should return created analyses."""
    # Insert directly
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()

    response = await client.get("/api/analyses")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["analyses"][0]["repo_name"] == "repo"


@pytest.mark.asyncio
async def test_list_analyses_filters_by_status(client: AsyncClient, db_session):
    """GET /api/analyses?status=done should return only completed analyses."""
    done = Analysis(
        repo_url="https://github.com/test/done", repo_name="done", branch="main", status="done"
    )
    pending = Analysis(
        repo_url="https://github.com/test/pending",
        repo_name="pending",
        branch="main",
        status="pending",
    )
    db_session.add_all([done, pending])
    await db_session.commit()

    response = await client.get("/api/analyses", params={"status": "done"})

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["analyses"][0]["repo_name"] == "done"
    assert data["analyses"][0]["status"] == "done"


@pytest.mark.asyncio
async def test_list_analyses_search_and_active_filter(client: AsyncClient, db_session):
    """GET /api/analyses should search text fields and filter running jobs."""
    flask = Analysis(
        repo_url="https://github.com/pallets/flask",
        repo_name="flask",
        branch="main",
        tag="Batch",
        status="done",
    )
    requests_repo = Analysis(
        repo_url="https://github.com/psf/requests",
        repo_name="requests",
        branch="main",
        tag="Nightly",
        status="analyzing",
    )
    db_session.add_all([flask, requests_repo])
    await db_session.commit()

    search = await client.get("/api/analyses", params={"q": "flask"})
    assert search.status_code == 200
    search_data = search.json()
    assert search_data["total"] == 1
    assert search_data["analyses"][0]["repo_name"] == "flask"

    active = await client.get("/api/analyses", params={"status": "active"})
    assert active.status_code == 200
    active_data = active.json()
    assert active_data["total"] == 1
    assert active_data["analyses"][0]["repo_name"] == "requests"


@pytest.mark.asyncio
async def test_get_analysis(client: AsyncClient, db_session):
    """GET /api/analyses/{id} should return the analysis."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="dev", status="pending"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    response = await client.get(f"/api/analyses/{a.id}")
    assert response.status_code == 200
    assert response.json()["branch"] == "dev"


@pytest.mark.asyncio
async def test_get_analysis_not_found(client: AsyncClient):
    """GET /api/analyses/999 should return 404."""
    response = await client.get("/api/analyses/999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_analysis(client: AsyncClient, db_session):
    """DELETE /api/analyses/{id} should remove the analysis."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    response = await client.delete(f"/api/analyses/{a.id}")
    assert response.status_code == 204

    # Verify deleted
    response = await client.get(f"/api/analyses/{a.id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_rerun_analysis(client: AsyncClient, db_session):
    """POST /api/analyses/{id}/rerun should create a new analysis."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    with patch("app.routers.analysis.run_analysis") as mock_task:
        mock_task.delay.return_value = None
        response = await client.post(f"/api/analyses/{a.id}/rerun")

    assert response.status_code == 200
    data = response.json()
    assert data["repo_name"] == "repo"
    assert data["status"] == "pending"
    assert data["id"] != a.id
