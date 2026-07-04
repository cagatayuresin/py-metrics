import re
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any
from datetime import datetime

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
    branch: Optional[str] = Field(
        "main",
        description=(
            "Branch, tag, or commit-like ref to analyze. Falls back to the "
            "repository default branch if the named branch is missing."
        ),
        examples=["main"],
    )
    ref: Optional[str] = Field(
        None,
        description="Explicit branch, tag, or commit SHA. Takes precedence over `branch`.",
        examples=["v2.32.3"],
    )
    commit: Optional[str] = Field(
        None,
        description="Backward-compatible alias for `ref`, used by the dataset builder.",
        examples=["93bf5331a70cd2c77ac3ba43f85c918cae67c69f"],
    )
    tag: Optional[str] = Field(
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
    branch: Optional[str] = Field(
        "main",
        description="Branch, tag, or commit-like ref to analyze for all URLs.",
        examples=["main"],
    )
    ref: Optional[str] = Field(
        None,
        description="Explicit branch, tag, or commit SHA. Takes precedence over `branch`.",
        examples=["v2.32.3"],
    )
    commit: Optional[str] = Field(
        None,
        description="Backward-compatible alias for `ref`.",
        examples=["93bf5331a70cd2c77ac3ba43f85c918cae67c69f"],
    )
    tag: Optional[str] = Field(
        "Batch",
        description="Human label attached to each queued run.",
        examples=["batch-2026-05"],
    )


class AnalysisResponse(BaseModel):
    id: int = Field(..., description="Auto-incrementing primary key.")
    repo_url: str = Field(..., description="Original repository URL as submitted.")
    repo_name: str = Field(..., description="Repository name derived from the URL.")
    branch: str = Field(..., description="Ref actually checked out (branch, tag, or commit SHA).")
    tag: Optional[str] = Field(None, description="Optional human label for the run.")
    commit_hash: Optional[str] = Field(None, description="Full SHA of the analyzed commit.")
    status: str = Field(
        ...,
        description=(
            "Lifecycle state: `pending`, `cloning`, `discovering`, "
            "`building_registry`, `analyzing`, `git_analysis`, `generating`, "
            "`done`, or `failed`."
        ),
    )
    error_message: Optional[str] = Field(None, description="Populated when `status=FAILED`.")
    total_files: int = Field(..., description="Python files discovered and analyzed.")
    total_classes: int = Field(..., description="Classes extracted from those files.")
    total_functions: int = Field(..., description="Top-level + nested functions analyzed.")
    created_at: datetime = Field(..., description="UTC timestamp when the run was queued.")
    completed_at: Optional[datetime] = Field(None, description="UTC timestamp when the run finished.")
    analysis_duration_sec: Optional[float] = Field(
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
    tag: Optional[str] = None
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
    mean: Optional[float] = Field(None, description="Arithmetic mean across files.")
    median: Optional[float] = Field(None, description="Median across files.")
    min: Optional[float] = Field(None, description="Minimum value observed.")
    max: Optional[float] = Field(None, description="Maximum value observed.")
    std: Optional[float] = Field(None, description="Sample standard deviation.")
    count: int = Field(..., description="Non-null observation count.")


class SummaryResponse(BaseModel):
    repo_url: str
    repo_name: str
    commit_hash: Optional[str]
    analysis_date: Optional[datetime]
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
    step: Optional[str] = Field(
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
    current_file: Optional[str] = Field(None, description="File being processed, if applicable.")
    files_processed: int = Field(0, description="Count of files already analyzed.")
    total_files: int = Field(0, description="Total files to analyze.")
