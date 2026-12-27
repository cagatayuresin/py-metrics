"""Runtime configuration for the PyMetrics backend.

All settings are sourced from environment variables (or a `.env` file in the
working directory). Keep defaults safe for local development and *never* ship
a production-ready secret as a default value.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Placeholder value used both here and in .env.example so we can detect
# deployments that forgot to set a real SECRET_KEY.
_PLACEHOLDER_SECRET = "change-me-in-production-use-a-real-secret-key"  # noqa: S105


class Settings(BaseSettings):
    """Application settings loaded from the environment."""

    # ---- Repository analysis ---------------------------------------------
    max_repo_size_mb: int = 500
    analysis_timeout_sec: int = 600
    github_size_timeout_sec: int = 15
    skip_test_files: bool = True
    max_file_count: int = 5000
    clone_shallow: bool = Field(
        default=True,
        description=(
            "If True, clone repositories with --depth 1 (no history). Cuts "
            "clone time and disk use drastically. The analyzer stores the "
            "resolved commit and does not walk repository history."
        ),
    )
    clone_depth: int = Field(
        default=1,
        description=(
            "Depth passed to `git clone --depth` when CLONE_SHALLOW=true. "
            "Set >1 to sample N most recent commits for partial git metrics."
        ),
    )
    batch_max_repositories: int = Field(
        default=1000,
        ge=1,
        le=1000,
        description="Maximum repository URLs accepted by the batch queue endpoint.",
    )
    process_workers: int = Field(
        default=2,
        ge=1,
        le=16,
        description="Per-analysis file-processing threads inside each Celery task.",
    )

    # ---- Pylint subprocess ------------------------------------------------
    pylint_enabled: bool = Field(
        default=True,
        description="If False, skip pylint extraction entirely (faster, loses 5 metrics).",
    )
    pylint_timeout_sec: int = Field(
        default=30,
        description="Per-file timeout for the pylint subprocess.",
    )
    ruff_enabled: bool = Field(
        default=True,
        description="If False, skip Ruff lint extraction.",
    )
    ruff_timeout_sec: int = Field(
        default=20,
        description="Per-file timeout for the Ruff subprocess.",
    )
    bandit_enabled: bool = Field(
        default=True,
        description="If False, skip Bandit security extraction.",
    )
    bandit_timeout_sec: int = Field(
        default=20,
        description="Per-file timeout for the Bandit subprocess.",
    )
    pip_audit_enabled: bool = Field(
        default=False,
        description=(
            "If True, run pip-audit against a discovered requirements manifest. "
            "Disabled by default because it needs network access."
        ),
    )
    pip_audit_timeout_sec: int = Field(
        default=120,
        description="Timeout for the project-level pip-audit subprocess.",
    )

    # ---- Celery / Redis --------------------------------------------------
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/0"

    # ---- Database --------------------------------------------------------
    database_url: str = "sqlite+aiosqlite:////data/db/metrics.db"

    # ---- Backend ---------------------------------------------------------
    backend_host: str = "0.0.0.0"  # noqa: S104  # nosec B104
    backend_port: int = 8000

    # ---- Paths -----------------------------------------------------------
    repos_dir: str = "/data/repos"
    outputs_dir: str = "/data/outputs"
    db_dir: str = "/data/db"

    # ---- S3-compatible storage (MinIO) -----------------------------------
    s3_endpoint_url: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket: str = "pymetrics"
    s3_region: str = "us-east-1"

    # ---- Authentication --------------------------------------------------
    auth_enabled: bool = False
    secret_key: str = _PLACEHOLDER_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours

    # ---- Environment -----------------------------------------------------
    environment: str = "development"  # development | production

    # ---- Observability ---------------------------------------------------
    sentry_dsn: str = ""
    log_format: str = Field(
        default="text",
        description='"text" for human-readable dev logs, "json" for structured production logs.',
    )

    # ---- Cache -----------------------------------------------------------
    cache_ttl_seconds: int = 300

    # ---- CORS ------------------------------------------------------------
    cors_origins: str = "http://localhost:3000"

    # ---- Test file patterns ---------------------------------------------
    test_patterns: list[str] = [
        "tests/",
        "test/",
        "test_*.py",
        "*_test.py",
        "conftest.py",
        "**/tests/**",
        "**/test/**",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------
    @model_validator(mode="after")
    def _validate_production_secrets(self) -> Settings:
        """Refuse to start in a production + auth configuration using defaults."""
        is_production = self.environment.lower() == "production"
        using_placeholder = self.secret_key == _PLACEHOLDER_SECRET or not self.secret_key.strip()

        if self.auth_enabled and using_placeholder:
            raise ValueError(
                "SECRET_KEY is not set. When AUTH_ENABLED=true you must provide a "
                "strong random SECRET_KEY (e.g. `python -c 'import secrets; print(secrets.token_urlsafe(64))'`)."
            )

        if is_production and using_placeholder:
            raise ValueError(
                "SECRET_KEY is still the default placeholder but ENVIRONMENT=production. "
                "Set a real SECRET_KEY before deploying."
            )

        if is_production and self.cors_origins.strip() in {"", "*"}:
            # Fail loudly rather than ship an open CORS policy to production.
            raise ValueError(
                "CORS_ORIGINS must be an explicit allow-list in production "
                "(e.g. 'https://pymetrics.example.com')."
            )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
