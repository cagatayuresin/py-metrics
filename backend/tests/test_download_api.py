"""
Tests for Download API endpoints.
"""

import io
import os
import zipfile

import pytest
from httpx import AsyncClient

from app.models.db_models import Analysis
from app.services.artifact_paths import analysis_output_dir


@pytest.mark.asyncio
async def test_download_invalid_type(client: AsyncClient, db_session):
    """Invalid file type should return 400."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    response = await client.get(f"/api/analyses/{a.id}/download/invalid")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_download_analysis_not_found(client: AsyncClient):
    """Download for nonexistent analysis should return 404."""
    response = await client.get("/api/analyses/999/download/file")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_download_not_completed(client: AsyncClient, db_session):
    """Download for incomplete analysis should return 400."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="analyzing"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    response = await client.get(f"/api/analyses/{a.id}/download/file")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_download_file_not_on_disk(client: AsyncClient, db_session):
    """Download when file doesn't exist should return 404."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    response = await client.get(f"/api/analyses/{a.id}/download/file")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_download_file_success(client: AsyncClient, db_session, tmp_path):
    """Download should return the CSV file when it exists."""
    a = Analysis(
        repo_url="https://github.com/test/repo", repo_name="repo", branch="main", status="done"
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    # Create the expected file
    os.environ["OUTPUTS_DIR"] = str(tmp_path)
    analysis_dir = tmp_path / f"analysis_{a.id}"
    analysis_dir.mkdir()
    csv_file = analysis_dir / "metrics_file.csv"
    csv_file.write_text("col1,col2\nval1,val2")

    # Need to clear settings cache since we changed env var
    from app.config import get_settings

    get_settings.cache_clear()

    response = await client.get(f"/api/analyses/{a.id}/download/file")
    assert response.status_code == 200
    assert "text/csv" in response.headers.get("content-type", "")
    disposition = response.headers.get("content-disposition", "")
    assert "repo__" in disposition
    assert "ref-main" in disposition
    assert disposition.endswith('__file.csv"') or "__file.csv" in disposition

    # Restore
    os.environ["OUTPUTS_DIR"] = "/tmp/test_outputs"
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_download_file_success_with_descriptive_artifact_dir(
    client: AsyncClient, db_session, tmp_path
):
    """Download should use the repo/ref/date artifact directory for new runs."""
    a = Analysis(
        repo_url="https://github.com/pallets/flask",
        repo_name="flask",
        branch="v3.0.0",
        commit_hash="0123456789abcdef0123456789abcdef01234567",
        status="done",
    )
    db_session.add(a)
    await db_session.commit()
    await db_session.refresh(a)

    os.environ["OUTPUTS_DIR"] = str(tmp_path)
    analysis_dir = analysis_output_dir(str(tmp_path), a)
    os.makedirs(analysis_dir)
    csv_file = os.path.join(analysis_dir, "metrics_file.csv")
    with open(csv_file, "w", encoding="utf-8") as f:
        f.write("col1,col2\nval1,val2")

    from app.config import get_settings

    get_settings.cache_clear()

    response = await client.get(f"/api/analyses/{a.id}/download/file")
    assert response.status_code == 200
    assert "flask" in analysis_dir
    assert "ref-v3.0.0" in analysis_dir
    assert "sha-0123456789ab" in analysis_dir
    disposition = response.headers.get("content-disposition", "")
    assert "flask__" in disposition
    assert "ref-v3.0.0" in disposition
    assert "sha-0123456789ab" in disposition
    assert "__file.csv" in disposition

    zip_response = await client.get(f"/api/analyses/{a.id}/download/all")
    assert zip_response.status_code == 200
    assert "__all.zip" in zip_response.headers.get("content-disposition", "")
    with zipfile.ZipFile(io.BytesIO(zip_response.content)) as archive:
        members = archive.namelist()
    assert any(name.endswith("__file.csv") and "ref-v3.0.0" in name for name in members)

    os.environ["OUTPUTS_DIR"] = "/tmp/test_outputs"
    get_settings.cache_clear()
