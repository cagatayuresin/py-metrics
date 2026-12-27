import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

_GITHUB_URL_RE = re.compile(
    r"^https?://(www\.)?github\.com/[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+(\.git)?/?$"
)


def normalize_github_url(value: str) -> str:
    """Normalize and validate a public GitHub repository URL."""
    normalized = value.strip().rstrip("/")
    if not _GITHUB_URL_RE.match(normalized + "/"):
        raise ValueError(
            "Invalid repository URL. Only public GitHub URLs are supported "
            "(e.g. https://github.com/owner/repo)"
        )
    return normalized


# ─── Analysis Request/Response ────────────────────────────────────────


class AnalysisCreate(BaseModel):
    repo_url: str = Field(
        ...,
        description="Public GitHub repository URL, e.g. `https://github.com/pallets/flask`.",
        examples=["https://github.com/pallets/flask"],
    )
    branch: str | None = Field(
        "main",
        description=(
            "Branch, tag, or commit-like ref to analyze. Falls back to the "
            "repository default branch if the named branch is missing."
        ),
        examples=["main"],
    )
    ref: str | None = Field(
        None,
        description="Explicit branch, tag, or commit SHA. Takes precedence over `branch`.",
        examples=["v2.32.3"],
    )
    commit: str | None = Field(
        None,
        description="Backward-compatible alias for `ref`, used by the dataset builder.",
        examples=["93bf5331a70cd2c77ac3ba43f85c918cae67c69f"],
    )
    tag: str | None = Field(
        None,
        description="Optional human label attached to the run (appears in listings).",
        examples=["baseline-2026-04"],
    )

    @field_validator("repo_url")
    @classmethod
    def validate_repo_url(cls, v: str) -> str:
        return normalize_github_url(v)


class AnalysisBatchCreate(BaseModel):
    repo_urls: list[str] = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="GitHub repository URLs to enqueue in one request.",
        examples=[["https://github.com/pallets/flask", "https://github.com/psf/requests"]],
    )
    branch: str | None = Field(
        "main",
        description="Branch, tag, or commit-like ref to analyze for all URLs.",
        examples=["main"],
    )
    ref: str | None = Field(
        None,
        description="Explicit branch, tag, or commit SHA. Takes precedence over `branch`.",
        examples=["v2.32.3"],
    )
    commit: str | None = Field(
        None,
        description="Backward-compatible alias for `ref`.",
        examples=["93bf5331a70cd2c77ac3ba43f85c918cae67c69f"],
    )
    tag: str | None = Field(
        "Batch",
        description="Human label attached to each queued run.",
        examples=["batch-2026-05"],
    )


class AnalysisResponse(BaseModel):
    id: int = Field(..., description="Auto-incrementing primary key.")
    repo_url: str = Field(..., description="Original repository URL as submitted.")
    repo_name: str = Field(..., description="Repository name derived from the URL.")
    branch: str = Field(..., description="Ref actually checked out (branch, tag, or commit SHA).")
    tag: str | None = Field(None, description="Optional human label for the run.")
    commit_hash: str | None = Field(None, description="Full SHA of the analyzed commit.")
    status: str = Field(
        ...,
        description=(
            "Lifecycle state: `pending`, `cloning`, `discovering`, "
            "`building_registry`, `analyzing`, `git_analysis`, `generating`, "
            "`done`, or `failed`."
        ),
    )
    error_message: str | None = Field(None, description="Populated when `status=FAILED`.")
    total_files: int = Field(..., description="Python files discovered and analyzed.")
    total_classes: int = Field(..., description="Classes extracted from those files.")
    total_functions: int = Field(..., description="Top-level + nested functions analyzed.")
    declared_dependencies: int | None = Field(
        None, description="Declared third-party dependencies found in a manifest."
    )
    dependency_manifest: str | None = Field(
        None, description="Manifest used for dependency discovery."
    )
    dependency_audit_status: str | None = Field(
        None, description="pip-audit status: ok, skipped, no_manifest, timeout, or error."
    )
    dependency_vuln_count: int | None = Field(
        None, description="Known vulnerabilities reported by pip-audit."
    )
    total_ruff_issues: int | None = Field(
        None, description="Total Ruff issues across analyzed files."
    )
    total_bandit_high: int | None = Field(None, description="Total high-severity Bandit findings.")
    maintainability_score: float | None = Field(
        None, description="Project-level maintainability roll-up from 0 to 100."
    )
    created_at: datetime = Field(..., description="UTC timestamp when the run was queued.")
    completed_at: datetime | None = Field(None, description="UTC timestamp when the run finished.")
    analysis_duration_sec: float | None = Field(
        None, description="Wall-clock duration of the analysis phase."
    )

    class Config:
        from_attributes = True


class AnalysisListResponse(BaseModel):
    analyses: list[AnalysisResponse] = Field(..., description="Page of analyses, newest first.")
    total: int = Field(..., description="Total number of analyses in the database.")


class BatchRejectedRepository(BaseModel):
    repo_url: str = Field(..., description="Original submitted value.")
    reason: str = Field(..., description="Why this URL was not queued.")


class AnalysisBatchResponse(BaseModel):
    analyses: list[AnalysisResponse] = Field(..., description="Successfully queued analyses.")
    accepted: int = Field(..., description="Number of repositories queued.")
    rejected: int = Field(..., description="Number of repositories skipped.")
    rejected_repositories: list[BatchRejectedRepository] = Field(
        default_factory=list,
        description="Invalid or duplicate URLs skipped by the batch endpoint.",
    )


class AnalysisProgressItem(BaseModel):
    id: int
    repo_name: str
    branch: str
    tag: str | None = None
    status: str
    created_at: datetime
    progress: float = Field(..., ge=0.0, le=1.0)
    message: str
    files_processed: int = 0
    total_files: int = 0


class ActiveAnalysesResponse(BaseModel):
    analyses: list[AnalysisProgressItem]
    total_active: int


# ─── Metrics Response ─────────────────────────────────────────────────


class MetricsPage(BaseModel):
    items: list[dict[str, Any]] = Field(..., description="Metric rows for the current page.")
    total: int = Field(..., description="Total row count matching the query.")
    page: int = Field(..., description="1-indexed page number.")
    per_page: int = Field(..., description="Rows per page.")
    total_pages: int = Field(..., description="Total number of pages.")


class SummaryMetric(BaseModel):
    metric: str = Field(..., description="Metric column name.")
    mean: float | None = Field(None, description="Arithmetic mean across files.")
    median: float | None = Field(None, description="Median across files.")
    min: float | None = Field(None, description="Minimum value observed.")
    max: float | None = Field(None, description="Maximum value observed.")
    std: float | None = Field(None, description="Sample standard deviation.")
    count: int = Field(..., description="Non-null observation count.")


class SummaryResponse(BaseModel):
    repo_url: str
    repo_name: str
    commit_hash: str | None
    analysis_date: datetime | None
    total_files: int
    total_classes: int
    total_functions: int
    metrics: list[SummaryMetric] = Field(
        ..., description="Repo-level roll-up (one entry per numeric metric)."
    )


# ─── Log Entry ─────────────────────────────────────────────────────────


class LogEntry(BaseModel):
    timestamp: datetime = Field(..., description="UTC timestamp of the log record.")
    level: str = Field(..., description="Log severity (`INFO`, `WARNING`, `ERROR`).")
    message: str = Field(..., description="Human-readable message.")
    step: str | None = Field(
        None,
        description="Pipeline stage tag (`clone`, `discover`, `radon`, `pylint`, `git`, `finalize`).",
    )

    class Config:
        from_attributes = True


# ─── Progress Event (SSE) ─────────────────────────────────────────────


class ProgressEvent(BaseModel):
    status: str = Field(..., description="Current analysis status.")
    step: str = Field(..., description="Current pipeline step.")
    progress: float = Field(..., ge=0.0, le=1.0, description="Fractional progress (0.0–1.0).")
    message: str = Field(..., description="Human-readable status message.")
    current_file: str | None = Field(None, description="File being processed, if applicable.")
    files_processed: int = Field(0, description="Count of files already analyzed.")
    total_files: int = Field(0, description="Total files to analyze.")
