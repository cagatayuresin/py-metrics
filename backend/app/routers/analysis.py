"""
Analysis router — CRUD operations and SSE progress streaming.
"""

import asyncio
import json
import logging

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import case, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.db_models import Analysis, AnalysisLog, ClassMetric, FileMetric, FunctionMetric
from app.rate_limit import limiter
from app.schemas.schemas import (
    ActiveAnalysesResponse,
    AnalysisBatchCreate,
    AnalysisBatchResponse,
    AnalysisCreate,
    AnalysisListResponse,
    AnalysisResponse,
    LogEntry,
    normalize_github_url,
)
from app.services.artifact_paths import output_dir_candidates
from app.tasks.analysis_task import run_analysis

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analyses", tags=["analyses"])


@router.post("", response_model=AnalysisResponse, status_code=201)
@limiter.limit("10/minute")
async def create_analysis(
    request: Request,
    payload: AnalysisCreate,
    db: AsyncSession = Depends(get_db),
    _current_user=Depends(get_current_user),
):
    """Create a new analysis and dispatch Celery task."""
    # Extract repo name from URL
    repo_name = payload.repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    requested_ref = payload.commit or payload.ref or payload.branch or "main"

    analysis = Analysis(
        repo_url=payload.repo_url,
        repo_name=repo_name,
        branch=requested_ref,
        tag=payload.tag,
        status="pending",
    )
    db.add(analysis)
    await db.commit()
    await db.refresh(analysis)

    # Dispatch Celery task
    run_analysis.delay(analysis.id)
    logger.info(f"Analysis {analysis.id} dispatched for {payload.repo_url}")

    return analysis


@router.post("/batch", response_model=AnalysisBatchResponse, status_code=201)
@limiter.limit("5/minute")
async def create_batch_analysis(
    request: Request,
    payload: AnalysisBatchCreate,
    db: AsyncSession = Depends(get_db),
    _current_user=Depends(get_current_user),
):
    """Create many analyses with one DB transaction and one HTTP request."""
    settings = get_settings()
    if len(payload.repo_urls) > settings.batch_max_repositories:
        raise HTTPException(
            status_code=413,
            detail=f"Batch size exceeds configured limit ({settings.batch_max_repositories}).",
        )

    requested_ref = payload.commit or payload.ref or payload.branch or "main"
    tag = payload.tag or "Batch"
    seen: set[str] = set()
    rejected_repositories: list[dict[str, str]] = []
    analyses: list[Analysis] = []

    for raw_url in payload.repo_urls:
        try:
            repo_url = normalize_github_url(raw_url)
        except ValueError as exc:
            rejected_repositories.append({"repo_url": raw_url, "reason": str(exc)})
            continue

        if repo_url in seen:
            rejected_repositories.append({"repo_url": raw_url, "reason": "Duplicate URL in batch."})
            continue
        seen.add(repo_url)

        repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
        analyses.append(
            Analysis(
                repo_url=repo_url,
                repo_name=repo_name,
                branch=requested_ref,
                tag=tag,
                status="pending",
            )
        )

    if not analyses:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "No valid repository URLs were provided.",
                "rejected_repositories": rejected_repositories,
            },
        )

    db.add_all(analyses)
    await db.flush()
    analysis_ids = [analysis.id for analysis in analyses]
    await db.commit()

    for analysis_id in analysis_ids:
        run_analysis.delay(analysis_id)

    logger.info(
        "Batch dispatched %s analyses; rejected %s.", len(analyses), len(rejected_repositories)
    )

    return AnalysisBatchResponse(
        analyses=[AnalysisResponse.model_validate(analysis) for analysis in analyses],
        accepted=len(analyses),
        rejected=len(rejected_repositories),
        rejected_repositories=rejected_repositories,
    )


@router.get("", response_model=AnalysisListResponse)
async def list_analyses(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    status: str | None = Query(
        None,
        pattern="^(pending|cloning|discovering|building_registry|analyzing|git_analysis|generating|done|failed|active)$",
    ),
    q: str | None = Query(
        None, max_length=200, description="Search repo name, URL, branch, or tag."
    ),
    db: AsyncSession = Depends(get_db),
):
    """List all analyses with pagination, optional status filter, and text search."""
    filters = []
    if status == "active":
        filters.append(Analysis.status.notin_(("done", "failed")))
    elif status:
        filters.append(Analysis.status == status)
    if q and q.strip():
        like = f"%{q.strip()}%"
        filters.append(
            or_(
                Analysis.repo_name.ilike(like),
                Analysis.repo_url.ilike(like),
                Analysis.branch.ilike(like),
                Analysis.tag.ilike(like),
            )
        )

    # Count
    count_result = await db.execute(select(func.count(Analysis.id)).where(*filters))
    total = count_result.scalar()

    # Fetch
    result = await db.execute(
        select(Analysis)
        .where(*filters)
        .order_by(Analysis.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    analyses = result.scalars().all()

    return AnalysisListResponse(analyses=analyses, total=total)


@router.get("/active-progress", response_model=ActiveAnalysesResponse)
async def list_active_progress(
    limit: int = Query(5, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Return active analyses and their latest cached progress in one pollable response."""
    active_filter = Analysis.status.notin_(("done", "failed"))

    count_result = await db.execute(select(func.count(Analysis.id)).where(active_filter))
    total_active = count_result.scalar() or 0

    result = await db.execute(
        select(Analysis)
        .where(active_filter)
        .order_by(
            case((Analysis.status == "pending", 1), else_=0),
            Analysis.created_at.asc(),
        )
        .limit(limit)
    )
    analyses = result.scalars().all()

    progress_by_id: dict[int, dict] = {}
    if analyses:
        r = None
        try:
            r = aioredis.from_url(get_settings().celery_broker_url, decode_responses=True)
            keys = [f"analysis:{analysis.id}:progress" for analysis in analyses]
            values = await r.mget(keys)
            for analysis, value in zip(analyses, values, strict=False):
                if value:
                    try:
                        progress_by_id[analysis.id] = json.loads(value)
                    except json.JSONDecodeError:
                        logger.debug(
                            "Invalid cached progress payload for analysis %s.", analysis.id
                        )
        except Exception as exc:
            logger.debug("Could not fetch cached progress from Redis: %s", exc)
        finally:
            if r is not None:
                await r.close()

    default_progress = {
        "pending": 0.0,
        "cloning": 0.05,
        "discovering": 0.10,
        "building_registry": 0.12,
        "analyzing": 0.15,
        "git_analysis": 0.70,
        "generating": 0.85,
    }
    items = []
    for analysis in analyses:
        cached = progress_by_id.get(analysis.id, {})
        status = cached.get("status") or analysis.status
        progress = cached.get("progress", default_progress.get(analysis.status, 0.0))
        items.append(
            {
                "id": analysis.id,
                "repo_name": analysis.repo_name,
                "branch": analysis.branch,
                "tag": analysis.tag,
                "status": status,
                "created_at": analysis.created_at,
                "progress": progress,
                "message": cached.get("message") or status.replace("_", " ").title(),
                "files_processed": cached.get("files_processed") or 0,
                "total_files": cached.get("total_files") or 0,
            }
        )

    return ActiveAnalysesResponse(analyses=items, total_active=total_active)


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(analysis_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single analysis by ID."""
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return analysis


@router.delete("/{analysis_id}", status_code=204)
@limiter.limit("20/minute")
async def delete_analysis(
    request: Request,
    analysis_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user=Depends(get_current_user),
):
    """Delete an analysis and all associated data."""
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    # First delete all related metric records from sub-tables
    await db.execute(delete(FileMetric).where(FileMetric.analysis_id == analysis_id))
    await db.execute(delete(ClassMetric).where(ClassMetric.analysis_id == analysis_id))
    await db.execute(delete(FunctionMetric).where(FunctionMetric.analysis_id == analysis_id))
    await db.execute(delete(AnalysisLog).where(AnalysisLog.analysis_id == analysis_id))

    # Finally delete the main analysis record
    await db.execute(delete(Analysis).where(Analysis.id == analysis_id))
    await db.commit()

    # Clean up CSV files on disk
    import os
    import shutil

    settings = get_settings()
    if analysis:
        for output_dir in output_dir_candidates(settings.outputs_dir, analysis):
            if os.path.exists(output_dir):
                shutil.rmtree(output_dir, ignore_errors=True)

    # Clean up S3 objects if configured
    from app.services import storage_service

    if analysis and storage_service.is_s3_enabled():
        storage_service.delete_analysis_outputs(analysis)


@router.post("/{analysis_id}/rerun", response_model=AnalysisResponse)
async def rerun_analysis(
    analysis_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user=Depends(get_current_user),
):
    """Re-run an existing analysis."""
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    old_analysis = result.scalar_one_or_none()
    if not old_analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Create new analysis with same params
    new_analysis = Analysis(
        repo_url=old_analysis.repo_url,
        repo_name=old_analysis.repo_name,
        branch=old_analysis.branch,
        tag=f"{old_analysis.tag or ''} (rerun)" if old_analysis.tag else "Rerun analysis",
        status="pending",
    )
    db.add(new_analysis)
    await db.commit()
    await db.refresh(new_analysis)

    run_analysis.delay(new_analysis.id)
    return new_analysis


@router.get("/{analysis_id}/logs")
async def get_analysis_logs(
    analysis_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get analysis logs."""
    result = await db.execute(
        select(AnalysisLog)
        .where(AnalysisLog.analysis_id == analysis_id)
        .order_by(AnalysisLog.timestamp.asc())
    )
    logs = result.scalars().all()
    return [LogEntry.model_validate(entry) for entry in logs]


@router.get("/{analysis_id}/stream")
async def stream_analysis_progress(analysis_id: int):
    """SSE endpoint for real-time analysis progress."""
    settings = get_settings()

    async def event_generator():
        redis_url = settings.celery_broker_url
        r = aioredis.from_url(redis_url)
        pubsub = r.pubsub()
        await pubsub.subscribe(f"analysis:{analysis_id}")

        try:
            while True:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )
                if message and message["type"] == "message":
                    data = message["data"]
                    if isinstance(data, bytes):
                        data = data.decode("utf-8")
                    yield {"event": "progress", "data": data}

                    # Check if done or failed
                    try:
                        parsed = json.loads(data)
                        if parsed.get("status") in ("done", "failed"):
                            yield {"event": "complete", "data": data}
                            break
                    except json.JSONDecodeError:
                        pass
                else:
                    # Send keepalive
                    yield {"event": "ping", "data": ""}
                    await asyncio.sleep(1)
        finally:
            await pubsub.unsubscribe(f"analysis:{analysis_id}")
            await r.close()

    return EventSourceResponse(event_generator())
