"""
Tests for Metrics API endpoints.
"""

import pytest
from httpx import AsyncClient

from app.models.db_models import Analysis, ClassMetric, FileMetric, FunctionMetric


@pytest.mark.asyncio
async def test_get_file_metrics_empty(client: AsyncClient, db_session):
    """File metrics for a valid analysis with no files should return empty."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    response = await client.get(f"/api/analyses/{a.id}/metrics/files")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_get_file_metrics_with_data(client: AsyncClient, db_session):
    """File metrics should return paginated results."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    fm = FileMetric(
        analysis_id=a.id,
        file_path="/repo/main.py",
        relative_path="main.py",
        loc=100,
        sloc=80,
        cc_mean=3.5,
        mi_score=72.0,
        pylint_score=8.5,
    )
    db_session.add(fm)
    await db_session.commit()

    response = await client.get(f"/api/analyses/{a.id}/metrics/files")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["relative_path"] == "main.py"
    assert data["items"][0]["loc"] == 100


@pytest.mark.asyncio
async def test_file_metrics_search(client: AsyncClient, db_session):
    """Search should filter file metrics by path."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    for name in ["main.py", "utils.py", "test_main.py"]:
        db_session.add(FileMetric(analysis_id=a.id, file_path=f"/repo/{name}", relative_path=name))
    await db_session.commit()

    response = await client.get(f"/api/analyses/{a.id}/metrics/files", params={"search": "main"})
    data = response.json()
    assert data["total"] == 2  # main.py and test_main.py


@pytest.mark.asyncio
async def test_file_metrics_sorting(client: AsyncClient, db_session):
    """Sorting should order results by the specified column."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    for name, loc in [("a.py", 50), ("b.py", 200), ("c.py", 10)]:
        db_session.add(
            FileMetric(analysis_id=a.id, file_path=f"/repo/{name}", relative_path=name, loc=loc)
        )
    await db_session.commit()

    response = await client.get(
        f"/api/analyses/{a.id}/metrics/files", params={"sort_by": "loc", "sort_dir": "desc"}
    )
    items = response.json()["items"]
    assert items[0]["loc"] == 200
    assert items[2]["loc"] == 10


@pytest.mark.asyncio
async def test_file_metrics_pagination(client: AsyncClient, db_session):
    """Pagination should work correctly."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    for i in range(5):
        db_session.add(
            FileMetric(analysis_id=a.id, file_path=f"/repo/f{i}.py", relative_path=f"f{i}.py")
        )
    await db_session.commit()

    response = await client.get(
        f"/api/analyses/{a.id}/metrics/files", params={"page": 1, "per_page": 2}
    )
    data = response.json()
    assert data["total"] == 5
    assert data["total_pages"] == 3
    assert len(data["items"]) == 2

    wide = await client.get(
        f"/api/analyses/{a.id}/metrics/files", params={"page": 1, "per_page": 500}
    )
    assert wide.status_code == 200
    assert len(wide.json()["items"]) == 5


@pytest.mark.asyncio
async def test_get_class_metrics(client: AsyncClient, db_session):
    """Class metrics endpoint should return results."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    cm = ClassMetric(
        analysis_id=a.id,
        file_path="/repo/models.py",
        relative_path="models.py",
        class_name="User",
        wmc=10,
        dit=1,
        cbo=3,
        rfc=15,
        lcom=0.5,
    )
    db_session.add(cm)
    await db_session.commit()

    response = await client.get(f"/api/analyses/{a.id}/metrics/classes")
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["class_name"] == "User"


@pytest.mark.asyncio
async def test_get_function_metrics(client: AsyncClient, db_session):
    """Function metrics endpoint should return results."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    func = FunctionMetric(
        analysis_id=a.id,
        file_path="/repo/main.py",
        relative_path="main.py",
        function_name="process",
        start_line=10,
        end_line=30,
        cc=5,
        cc_rank="B",
    )
    db_session.add(func)
    await db_session.commit()

    response = await client.get(f"/api/analyses/{a.id}/metrics/functions")
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["function_name"] == "process"


@pytest.mark.asyncio
async def test_get_summary(client: AsyncClient, db_session):
    """Summary endpoint should return aggregated metrics."""
    a = Analysis(
        repo_url="https://github.com/test/repo",
        repo_name="repo",
        branch="main",
        status="done",
        total_files=2,
        total_classes=1,
        total_functions=5,
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    for name, loc, mi in [("a.py", 100, 80.0), ("b.py", 200, 60.0)]:
        db_session.add(
            FileMetric(
                analysis_id=a.id,
                file_path=f"/repo/{name}",
                relative_path=name,
                loc=loc,
                mi_score=mi,
                pylint_score=9.0,
            )
        )
    await db_session.commit()

    response = await client.get(f"/api/analyses/{a.id}/metrics/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total_files"] == 2
    assert data["repo_name"] == "repo"

    # Check metrics aggregation
    loc_metric = next(m for m in data["metrics"] if m["metric"] == "loc")
    assert loc_metric["mean"] == 150.0
    assert loc_metric["min"] == 100.0
    assert loc_metric["max"] == 200.0
    assert loc_metric["count"] == 2


@pytest.mark.asyncio
async def test_metrics_analysis_not_found(client: AsyncClient):
    """Metrics endpoints should return 404 for nonexistent analysis."""
    response = await client.get("/api/analyses/999/metrics/files")
    assert response.status_code == 404

    response = await client.get("/api/analyses/999/metrics/summary")
    assert response.status_code == 404
