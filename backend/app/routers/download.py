"""
Download router — CSV file downloads.
Serves files from local disk or S3-compatible storage (MinIO).
"""
import os
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.db_models import Analysis
from app.config import get_settings
from app.services import storage_service
from app.services.artifact_paths import object_key_candidates, output_dir_candidates

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analyses", tags=["download"])

FILE_MAP = {
    "file": "metrics_file.csv",
    "class": "metrics_class.csv",
    "function": "metrics_function.csv",
    "summary": "metrics_summary.csv",
    "all": "all_metrics.zip",
}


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
    download_name = f"{analysis.repo_name}_{filename}"

    # Try local file first
    for analysis_dir in output_dir_candidates(settings.outputs_dir, analysis):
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
