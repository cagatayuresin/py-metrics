"""
Download router — CSV file downloads.
Serves files from local disk or S3-compatible storage (MinIO).
"""

import io
import logging
import os
import zipfile

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.db_models import Analysis
from app.services import storage_service
from app.services.artifact_paths import (
    download_filename,
    object_key_candidates,
    output_dir_candidates,
    zip_member_name,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analyses", tags=["download"])

FILE_MAP = {
    "file": "metrics_file.csv",
    "class": "metrics_class.csv",
    "function": "metrics_function.csv",
    "summary": "metrics_summary.csv",
    "all": "all_metrics.zip",
}

_ZIP_SOURCES = (
    "metrics_file.csv",
    "metrics_class.csv",
    "metrics_function.csv",
    "metrics_summary.csv",
)


def _named_zip_bytes(analysis_dir: str, analysis: Analysis) -> bytes | None:
    """Build a ZIP whose members carry the repo, date, ref, and commit."""
    found = False
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for stored_name in _ZIP_SOURCES:
            path = os.path.join(analysis_dir, stored_name)
            if os.path.exists(path):
                archive.write(path, zip_member_name(analysis, stored_name))
                found = True
    if not found:
        return None
    return buffer.getvalue()


@router.get("/{analysis_id}/download/{file_type}")
async def download_file(
    analysis_id: int,
    file_type: str,
    db: AsyncSession = Depends(get_db),
):
    """Download a specific CSV or ZIP file."""
    if file_type not in FILE_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file_type}. Options: {list(FILE_MAP.keys())}",
        )

    # Verify analysis exists and is done
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    if analysis.status != "done":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")

    settings = get_settings()
    filename = FILE_MAP[file_type]
    media_type = "application/zip" if file_type == "all" else "text/csv"
    download_name = download_filename(analysis, file_type)

    # Try local file first
    for analysis_dir in output_dir_candidates(settings.outputs_dir, analysis):
        if file_type == "all":
            payload = _named_zip_bytes(analysis_dir, analysis)
            if payload is not None:
                return StreamingResponse(
                    iter([payload]),
                    media_type=media_type,
                    headers={"Content-Disposition": f'attachment; filename="{download_name}"'},
                )

        filepath = os.path.join(analysis_dir, filename)
        if os.path.exists(filepath):
            return FileResponse(
                path=filepath,
                media_type=media_type,
                filename=download_name,
            )

    # Fall back to S3 if configured
    if storage_service.is_s3_enabled():
        for object_key in object_key_candidates(analysis, filename):
            presigned = storage_service.generate_presigned_url(object_key)
            if presigned:
                return RedirectResponse(url=presigned)

            # If presigned URL fails, try streaming
            data = storage_service.download_file(object_key)
            if data:
                return StreamingResponse(
                    iter([data]),
                    media_type=media_type,
                    headers={"Content-Disposition": f'attachment; filename="{download_name}"'},
                )

    raise HTTPException(status_code=404, detail=f"File not found: {filename}")
