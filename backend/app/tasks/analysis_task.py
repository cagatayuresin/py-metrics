"""Celery pipeline that drives a full repository analysis end-to-end.

The task is intentionally synchronous (Celery worker context) and uses a
dedicated sync SQLAlchemy engine because the rest of the web app uses an
async engine that is not safe to share across event loops.

High-level flow::

    1. Clone repo (pinned commit or branch)
    2. Discover .py files
    3. Build global AST registry  (cross-file class resolution)
    4. Extract per-file / class / function metrics in parallel
    5. Aggregate project-level summary
    6. Export CSV bundle (local + optional S3/MinIO)
    7. Invalidate per-analysis summary cache
"""

from __future__ import annotations

import gc
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime

import redis
from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import create_engine, event, insert
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.database import Base, _ensure_sqlite_columns
from app.models.db_models import (
    Analysis,
    AnalysisLog,
    ClassMetric,
    FileMetric,
    FunctionMetric,
)
from app.models.user_model import User  # noqa: F401
from app.services import (
    ast_service,
    cache_service,
    csv_service,
    dependency_audit_service,
    dependency_service,
    git_service,
    maintainability_service,
    storage_service,
)
from app.tasks.file_processor import process_file_metrics

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Synchronous SQLAlchemy engine for the Celery worker
# --------------------------------------------------------------------------
_settings = get_settings()
SYNC_DATABASE_URL = _settings.database_url.replace("sqlite+aiosqlite://", "sqlite://")
_ENGINE_KWARGS: dict = {"connect_args": {"check_same_thread": False, "timeout": 30}}
if SYNC_DATABASE_URL in {"sqlite://", "sqlite:///:memory:"}:
    _ENGINE_KWARGS["poolclass"] = StaticPool
engine = create_engine(SYNC_DATABASE_URL, **_ENGINE_KWARGS)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@event.listens_for(engine, "connect")
def _configure_sqlite_connection(dbapi_connection, _connection_record):
    """Match the API engine's SQLite settings for concurrent reads/writes."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def _ensure_worker_schema() -> None:
    with engine.begin() as conn:
        Base.metadata.create_all(conn)
        _ensure_sqlite_columns(conn)


_redis_client: redis.Redis | None = None


def _get_redis_client() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(get_settings().celery_broker_url)
    return _redis_client


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _elapsed(start_time: float) -> str:
    elapsed = time.time() - start_time
    if elapsed < 60:
        return f"{elapsed:.1f}s"
    return f"{int(elapsed // 60)}m {int(elapsed % 60)}s"


def _publish_progress(
    analysis_id: int,
    status: str,
    progress: float,
    message: str,
    current_file: str | None = None,
    files_processed: int = 0,
    total_files: int = 0,
    *,
    write_log: bool = True,
    persist_status: bool = True,
) -> None:
    """Update status row, append a log entry, and publish to the SSE channel."""
    db = None
    try:
        if persist_status or write_log:
            db = SessionLocal()
            if persist_status:
                analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
                if analysis:
                    analysis.status = status
                    db.commit()
            if write_log:
                _log(db, analysis_id, message, step=status)

        payload = json.dumps(
            {
                "status": status,
                "progress": progress,
                "message": message,
                "current_file": current_file,
                "files_processed": files_processed,
                "total_files": total_files,
            }
        )
        r = _get_redis_client()
        r.publish(f"analysis:{analysis_id}", payload)
        r.setex(f"analysis:{analysis_id}:progress", 86400, payload)
    except Exception as exc:
        global _redis_client
        _redis_client = None
        logger.error("Failed to publish progress: %s", exc)
    finally:
        if db is not None:
            db.close()


def _log(db, analysis_id: int, message: str, step: str | None = None, level: str = "INFO") -> None:
    logger.info("[Analysis %s] %s", analysis_id, message)
    db.add(AnalysisLog(analysis_id=analysis_id, level=level, message=message, step=step))
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Cannot write log to DB: %s", exc)


# --------------------------------------------------------------------------
# Row builders (bulk-insert friendly)
# --------------------------------------------------------------------------
_RAW_KEYS = ("loc", "sloc", "lloc", "cloc", "blank", "comments_ratio")
_CC_KEYS = (
    "cc_mean",
    "cc_max",
    "cc_min",
    "cc_sum",
    "cc_rank",
    "num_functions",
    "num_classes",
    "num_methods",
)
_MI_KEYS = ("mi_score", "mi_rank")
_HAL_KEYS = (
    "h1",
    "h2",
    "n1",
    "n2",
    "vocabulary",
    "length",
    "calculated_length",
    "volume",
    "difficulty",
    "effort",
    "time",
    "bugs_halstead",
)
_PYL_KEYS = (
    "pylint_score",
    "pylint_errors",
    "pylint_warnings",
    "pylint_conventions",
    "pylint_refactors",
)
_DEP_KEYS = (
    "imports_count",
    "stdlib_imports",
    "third_party_imports",
    "internal_imports",
    "fan_out",
)
_RUFF_KEYS = ("ruff_issues", "ruff_errors", "ruff_warnings")
_BANDIT_KEYS = ("bandit_issues", "bandit_high", "bandit_medium", "bandit_low")
_CLASS_KEYS = (
    "wmc",
    "dit",
    "noc",
    "cbo",
    "rfc",
    "lcom",
    "nom",
    "nof",
    "nosf",
    "nosm",
    "norm",
    "noc_methods",
    "loc_class",
    "cc_mean",
    "cc_max",
    "cc_sum",
)


def _build_file_row(analysis_id: int, fm_data: dict) -> dict:
    row: dict = {
        "analysis_id": analysis_id,
        "file_path": fm_data["file_path"],
        "relative_path": fm_data["relative_path"],
    }
    for bucket, keys in (
        (fm_data.get("raw"), _RAW_KEYS),
        (fm_data.get("cc"), _CC_KEYS),
        (fm_data.get("mi"), _MI_KEYS),
        (fm_data.get("hal"), _HAL_KEYS),
        (fm_data.get("pyl"), _PYL_KEYS),
        (fm_data.get("dep"), _DEP_KEYS),
        (fm_data.get("ruff"), _RUFF_KEYS),
        (fm_data.get("bandit"), _BANDIT_KEYS),
    ):
        if bucket:
            row.update({k: bucket.get(k) for k in keys})
    return row


def _build_class_row(analysis_id: int, c_data: dict) -> dict:
    row = {
        "analysis_id": analysis_id,
        "file_path": c_data["file_path"],
        "relative_path": c_data["relative_path"],
        "class_name": c_data["class_name"],
    }
    row.update({k: c_data.get(k) for k in _CLASS_KEYS})
    return row


def _build_function_row(analysis_id: int, f_data: dict) -> dict:
    row = {
        "analysis_id": analysis_id,
        "file_path": f_data["file_path"],
        "relative_path": f_data["relative_path"],
        "class_name": f_data.get("class_name"),
        "function_name": f_data["function_name"],
        "start_line": f_data.get("start_line"),
        "end_line": f_data.get("end_line"),
        "cc": f_data.get("cc"),
        "cc_rank": f_data.get("cc_rank"),
    }
    if "vocabulary" in f_data:
        row.update({k: f_data.get(k) for k in _HAL_KEYS})
    return row


def _bulk_insert(db, model, rows: list[dict], chunk_size: int = 500) -> None:
    """Chunked bulk INSERT — avoids SQLite's parameter limit (~999)."""
    if not rows:
        return
    for start in range(0, len(rows), chunk_size):
        db.execute(insert(model), rows[start : start + chunk_size])
    db.commit()


# --------------------------------------------------------------------------
# Main Celery task
# --------------------------------------------------------------------------
@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    soft_time_limit=_settings.analysis_timeout_sec,
    time_limit=_settings.analysis_timeout_sec + 60,
)
def run_analysis(self, analysis_id: int) -> None:
    """Orchestrate the full analysis pipeline for a single repository."""
    _ensure_worker_schema()
    db = SessionLocal()
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()

    if not analysis:
        logger.error("Analysis %s not found in database.", analysis_id)
        db.close()
        return

    repo_url = analysis.repo_url
    branch = analysis.branch
    repo_name = analysis.repo_name

    settings = get_settings()
    work_dir = settings.repos_dir
    os.makedirs(work_dir, exist_ok=True)
    repo_path = os.path.join(work_dir, git_service.clone_directory_name(repo_url, analysis_id))

    analysis.status = "cloning"
    db.commit()

    start_time = time.time()
    _publish_progress(analysis_id, "cloning", 0.05, f"Cloning repository {repo_name}...")
    _log(db, analysis_id, f"Initiating clone for {repo_url} (branch: {branch})", "cloning")

    try:
        # ---- Step 1: Clone ------------------------------------------------
        step_timer = time.time()
        remote_size_mb = git_service.fetch_github_repo_size_mb(
            repo_url, timeout=settings.github_size_timeout_sec
        )
        if remote_size_mb is not None and remote_size_mb > settings.max_repo_size_mb:
            raise ValueError(
                f"Repository is too large ({remote_size_mb:.1f} MB reported by GitHub). "
                f"Configured limit is {settings.max_repo_size_mb} MB."
            )

        clone_info = git_service.clone_repo(
            repo_url,
            work_dir,
            branch,
            shallow=settings.clone_shallow,
            depth=settings.clone_depth,
            analysis_id=analysis_id,
        )
        repo_path = clone_info.get("path") or repo_path
        analysis.commit_hash = clone_info.get("commit_hash")
        analysis.branch = clone_info.get("branch")
        db.commit()

        repo_size_mb = git_service.get_repo_size_mb(repo_path)
        if repo_size_mb > settings.max_repo_size_mb:
            raise ValueError(
                f"Repository is too large ({repo_size_mb:.1f} MB). "
                f"Configured limit is {settings.max_repo_size_mb} MB."
            )
        _publish_progress(
            analysis_id,
            "discovering",
            0.10,
            f"Repository cloned in {_elapsed(step_timer)} ({repo_size_mb:.1f} MB).",
        )
        _log(db, analysis_id, f"Clone completed. Hash: {analysis.commit_hash}", "cloning")

        # ---- Step 2: Discover --------------------------------------------
        step_timer = time.time()
        _log(db, analysis_id, "Discovering Python files...", "discovering")
        py_files = git_service.discover_python_files(
            repo_path,
            skip_tests=settings.skip_test_files,
            max_files=settings.max_file_count,
            test_patterns=settings.test_patterns,
        )
        total_files = len(py_files)
        if total_files == 0:
            raise ValueError("No Python files found in the repository.")

        _publish_progress(
            analysis_id,
            "building_registry",
            0.12,
            f"Found {total_files} Python files ({_elapsed(step_timer)}).",
        )
        _log(
            db,
            analysis_id,
            f"Discovered {total_files} Python files. (skip tests: {settings.skip_test_files})",
            "discovering",
        )

        # ---- Step 3: Global AST registry ---------------------------------
        step_timer = time.time()
        file_sources: dict[str, str] = {}
        for fp in py_files:
            try:
                with open(fp, encoding="utf-8", errors="replace") as f:
                    file_sources[fp] = f.read()
            except OSError:
                continue

        registry = ast_service.build_registry(file_sources)
        reg_dict = {
            "classes": registry.classes,
            "children": dict(registry.children),
        }
        # Free the source dict — file_processor re-reads each file lazily and
        # the registry holds only the distilled class graph.
        file_sources.clear()
        del file_sources
        gc.collect()

        _publish_progress(
            analysis_id,
            "analyzing",
            0.15,
            f"AST Pass 1 completed: {len(registry.classes)} classes.",
        )
        _log(
            db,
            analysis_id,
            f"AST Registry built: {len(registry.classes)} classes found in {_elapsed(step_timer)}.",
            "building_registry",
        )

        # ---- Step 4: Extract metrics (parallel) --------------------------
        analysis.status = "analyzing"
        db.commit()
        step_timer = time.time()

        file_rows: list[dict] = []
        class_rows: list[dict] = []
        function_rows: list[dict] = []
        file_imports: dict[str, list[str]] = {}
        files_with_errors = 0

        _log(
            db,
            analysis_id,
            f"Starting parallel file extraction on {total_files} files.",
            "analyzing",
        )

        max_workers = int(os.getenv("PROCESS_WORKERS", str(settings.process_workers)))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(process_file_metrics, fp, repo_path, reg_dict) for fp in py_files
            ]
            processed = 0
            last_pub = time.time()

            for future in as_completed(futures):
                res = future.result()
                processed += 1

                if res.get("error"):
                    files_with_errors += 1
                    _log(
                        db,
                        analysis_id,
                        f"Error processing {res.get('rel_path')}: {res['error']}",
                        "analyzing",
                        "ERROR",
                    )
                    continue

                file_metric = res["file_metric"]
                dep = file_metric.get("dep") or {}
                file_imports[file_metric["relative_path"]] = list(dep.get("imported_modules") or [])
                file_rows.append(_build_file_row(analysis_id, file_metric))
                class_rows.extend(_build_class_row(analysis_id, c) for c in res["class_metrics"])
                function_rows.extend(
                    _build_function_row(analysis_id, f) for f in res["function_metrics"]
                )

                now = time.time()
                if (now - last_pub) > 1.5 or processed == total_files:
                    speed = processed / (now - step_timer) if now > step_timer else 0
                    eta = int((total_files - processed) / speed) if speed > 0 else 0
                    eta_str = f"{eta}s" if eta < 60 else f"{eta // 60}m {eta % 60}s"
                    progress_pct = 0.15 + (processed / total_files) * 0.55
                    _publish_progress(
                        analysis_id,
                        "analyzing",
                        progress_pct,
                        f"Processing {processed}/{total_files} files "
                        f"(Speed: {speed:.1f}/s, ETA: ~{eta_str})",
                        current_file=res.get("rel_path"),
                        files_processed=processed,
                        total_files=total_files,
                        write_log=False,
                        persist_status=False,
                    )
                    last_pub = now

        total_classes = len(class_rows)
        total_functions = len(function_rows)

        fan_in_map = dependency_service.compute_fan_in(file_imports)
        for row in file_rows:
            row["fan_in"] = fan_in_map.get(row["relative_path"], 0)

        # Bulk-insert all rows once; far faster than per-row db.add().
        _bulk_insert(db, FileMetric, file_rows)
        _bulk_insert(db, ClassMetric, class_rows)
        _bulk_insert(db, FunctionMetric, function_rows)

        _log(
            db,
            analysis_id,
            f"Parallel extraction completed in {_elapsed(step_timer)}. "
            f"Found {total_classes} classes, {total_functions} functions.",
            "analyzing",
        )

        # ---- Step 5: Project summary -------------------------------------
        analysis.total_files = total_files - files_with_errors
        analysis.total_classes = total_classes
        analysis.total_functions = total_functions
        audit = dependency_audit_service.audit_project_dependencies(repo_path)
        analysis.declared_dependencies = audit.get("declared_dependencies")
        analysis.dependency_manifest = audit.get("dependency_manifest")
        analysis.dependency_audit_status = audit.get("dependency_audit_status")
        analysis.dependency_vuln_count = audit.get("dependency_vuln_count")
        analysis.total_ruff_issues = sum(int(row.get("ruff_issues") or 0) for row in file_rows)
        analysis.total_bandit_high = sum(int(row.get("bandit_high") or 0) for row in file_rows)
        analysis.maintainability_score = maintainability_service.compute_maintainability_score(
            file_rows
        )
        db.commit()

        # ---- Step 6: CSV export + optional S3 upload ---------------------
        step_timer = time.time()
        analysis.status = "generating"
        db.commit()

        csv_service.generate_csvs(db, analysis_id, settings.outputs_dir)
        _log(db, analysis_id, "CSV dataset exports created successfully.", "generating_csv")

        if storage_service.is_s3_enabled():
            storage_service.upload_analysis_outputs(analysis, settings.outputs_dir)
            _log(db, analysis_id, "Outputs uploaded to object storage.", "generating_csv")

        # ---- Step 7: Finalize --------------------------------------------
        analysis.status = "done"
        analysis.completed_at = datetime.now(UTC)
        analysis.analysis_duration_sec = time.time() - start_time
        _log(db, analysis_id, "Pipeline complete.", "done")
        db.commit()

        # Invalidate any stale summary cache for this analysis — the summary
        # endpoint reads from Redis first, so without this users would keep
        # seeing partial/older aggregates for the configured TTL.
        removed = cache_service.invalidate_sync(f"summary:{analysis_id}")
        logger.debug("Invalidated %s summary cache entries for analysis %s.", removed, analysis_id)

        _publish_progress(analysis_id, "done", 1.0, "Analysis Complete!")

    except SoftTimeLimitExceeded:
        logger.exception("Pipeline timed out:")
        analysis.status = "failed"
        analysis.error_message = (
            f"Analysis exceeded timeout of {settings.analysis_timeout_sec} seconds."
        )
        analysis.completed_at = datetime.now(UTC)
        _log(db, analysis_id, analysis.error_message, "failed", "ERROR")
        _publish_progress(analysis_id, "failed", 1.0, analysis.error_message)
        db.commit()

    except Exception as exc:
        logger.exception("Pipeline Error:")
        analysis.status = "failed"
        analysis.error_message = str(exc)
        analysis.completed_at = datetime.now(UTC)
        _log(db, analysis_id, f"FATAL ERROR: {exc}", "failed", "ERROR")
        _publish_progress(analysis_id, "failed", 1.0, f"Error: {str(exc)[:100]}")
        db.commit()

    finally:
        git_service.cleanup_repo(repo_path)
        db.close()
