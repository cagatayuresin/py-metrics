"""
Metrics router — paginated, sortable, filterable metric endpoints.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.db_models import Analysis, ClassMetric, FileMetric, FunctionMetric
from app.schemas.schemas import MetricsPage, SummaryMetric, SummaryResponse
from app.services import cache_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analyses", tags=["metrics"])


async def _paginated_query(
    db: AsyncSession,
    model,
    analysis_id: int,
    page: int,
    per_page: int,
    sort_by: str | None,
    sort_dir: str,
    search: str | None,
):
    """Generic paginated query with sorting and search."""
    # Verify analysis exists
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Base query
    base = select(model).where(model.analysis_id == analysis_id)

    # Search filter (search in file_path or relative_path)
    if search:
        search_filter = model.relative_path.ilike(f"%{search}%")
        if hasattr(model, "class_name"):
            search_filter = search_filter | model.class_name.ilike(f"%{search}%")
        if hasattr(model, "function_name"):
            search_filter = search_filter | model.function_name.ilike(f"%{search}%")
        base = base.where(search_filter)

    # Count total
    count_query = select(func.count()).select_from(base.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Sorting
    if sort_by and hasattr(model, sort_by):
        col = getattr(model, sort_by)
        if sort_dir == "desc":
            base = base.order_by(col.desc().nullslast())
        else:
            base = base.order_by(col.asc().nullsfirst())
    else:
        base = base.order_by(model.id.asc())

    # Pagination
    offset = (page - 1) * per_page
    base = base.offset(offset).limit(per_page)

    result = await db.execute(base)
    records = result.scalars().all()

    # Convert to dicts
    items = []
    for record in records:
        row = {}
        for col in record.__table__.columns:
            val = getattr(record, col.name)
            row[col.name] = val
        items.append(row)

    return MetricsPage(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page if per_page > 0 else 0,
    )


@router.get("/{analysis_id}/metrics/files", response_model=MetricsPage)
async def get_file_metrics(
    analysis_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
    sort_by: str | None = None,
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Get paginated file-level metrics."""
    return await _paginated_query(
        db, FileMetric, analysis_id, page, per_page, sort_by, sort_dir, search
    )


@router.get("/{analysis_id}/metrics/classes", response_model=MetricsPage)
async def get_class_metrics(
    analysis_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    sort_by: str | None = None,
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Get paginated class-level metrics."""
    return await _paginated_query(
        db, ClassMetric, analysis_id, page, per_page, sort_by, sort_dir, search
    )


@router.get("/{analysis_id}/metrics/functions", response_model=MetricsPage)
async def get_function_metrics(
    analysis_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    sort_by: str | None = None,
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Get paginated function-level metrics."""
    return await _paginated_query(
        db, FunctionMetric, analysis_id, page, per_page, sort_by, sort_dir, search
    )


@router.get("/{analysis_id}/metrics/summary", response_model=SummaryResponse)
async def get_summary(analysis_id: int, db: AsyncSession = Depends(get_db)):
    """Get project-level aggregated summary (cached)."""
    # Check cache first
    cache_key = f"summary:{analysis_id}"
    cached = await cache_service.get_cached(cache_key)
    if cached:
        return SummaryResponse(**cached)

    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Get file metrics for aggregation
    file_result = await db.execute(select(FileMetric).where(FileMetric.analysis_id == analysis_id))
    file_metrics = file_result.scalars().all()

    # Get class metrics
    class_result = await db.execute(
        select(ClassMetric).where(ClassMetric.analysis_id == analysis_id)
    )
    class_metrics = class_result.scalars().all()

    def _agg(values, name):
        filtered = [v for v in values if v is not None]
        if not filtered:
            return SummaryMetric(
                metric=name, mean=None, median=None, min=None, max=None, std=None, count=0
            )
        import statistics

        sorted_vals = sorted(filtered)
        n = len(sorted_vals)
        median = (
            sorted_vals[n // 2]
            if n % 2 == 1
            else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
        )
        mean = statistics.mean(sorted_vals)
        std = statistics.stdev(sorted_vals) if n > 1 else 0.0
        return SummaryMetric(
            metric=name,
            mean=round(mean, 2),
            median=round(median, 2),
            min=round(min(sorted_vals), 2),
            max=round(max(sorted_vals), 2),
            std=round(std, 2),
            count=n,
        )

    metrics_list = [
        _agg([f.loc for f in file_metrics], "loc"),
        _agg([f.sloc for f in file_metrics], "sloc"),
        _agg([f.cc_mean for f in file_metrics], "cc_mean"),
        _agg([f.mi_score for f in file_metrics], "mi_score"),
        _agg([f.volume for f in file_metrics], "halstead_volume"),
        _agg([f.effort for f in file_metrics], "halstead_effort"),
        _agg([f.pylint_score for f in file_metrics], "pylint_score"),
        _agg([f.ruff_issues for f in file_metrics], "ruff_issues"),
        _agg([f.bandit_high for f in file_metrics], "bandit_high"),
        _agg([f.fan_in for f in file_metrics], "fan_in"),
        _agg([f.fan_out for f in file_metrics], "fan_out"),
        _agg([c.wmc for c in class_metrics], "wmc"),
        _agg([c.dit for c in class_metrics], "dit"),
        _agg([c.cbo for c in class_metrics], "cbo"),
        _agg([c.rfc for c in class_metrics], "rfc"),
        _agg([c.lcom for c in class_metrics], "lcom"),
    ]

    response = SummaryResponse(
        repo_url=analysis.repo_url,
        repo_name=analysis.repo_name,
        commit_hash=analysis.commit_hash,
        analysis_date=analysis.created_at,
        total_files=analysis.total_files,
        total_classes=analysis.total_classes,
        total_functions=analysis.total_functions,
        metrics=metrics_list,
    )

    # Cache the result
    settings = get_settings()
    await cache_service.set_cached(cache_key, response.model_dump(), ttl=settings.cache_ttl_seconds)

    return response
