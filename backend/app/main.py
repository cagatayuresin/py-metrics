"""
Python Metrics Platform — FastAPI Application
"""

import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app import __version__
from app.config import get_settings
from app.database import init_db
from app.middleware import RequestIdLogFilter, RequestLoggingMiddleware
from app.rate_limit import limiter
from app.routers import analysis, auth, download, metrics

_settings = get_settings()


class _JsonFormatter(logging.Formatter):
    """Minimal JSON log formatter. request_id is injected by RequestIdLogFilter."""

    _STD_ATTRS = {
        "name",
        "msg",
        "args",
        "levelname",
        "levelno",
        "pathname",
        "filename",
        "module",
        "exc_info",
        "exc_text",
        "stack_info",
        "lineno",
        "funcName",
        "created",
        "msecs",
        "relativeCreated",
        "thread",
        "threadName",
        "processName",
        "process",
        "message",
        "request_id",
        "asctime",
    }

    def format(self, record: logging.LogRecord) -> str:  # type: ignore[override]
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        for key, value in record.__dict__.items():
            if key not in self._STD_ATTRS and not key.startswith("_"):
                payload[key] = value
        return json.dumps(payload, default=str)


def _configure_logging(settings) -> None:
    level = logging.DEBUG if settings.environment == "development" else logging.INFO
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler()
    if settings.log_format.lower() == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] [%(request_id)s] %(name)s: %(message)s")
        )
    handler.addFilter(RequestIdLogFilter())
    root.addHandler(handler)
    root.setLevel(level)


_configure_logging(_settings)
logger = logging.getLogger(__name__)

# Sentry (optional)
if _settings.sentry_dsn:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.celery import CeleryIntegration
        from sentry_sdk.integrations.fastapi import FastApiIntegration

        sentry_sdk.init(
            dsn=_settings.sentry_dsn,
            environment=_settings.environment,
            integrations=[FastApiIntegration(), CeleryIntegration()],
            traces_sample_rate=0.1,
        )
        logger.info("Sentry initialized")
    except ImportError:
        logger.warning("sentry-sdk not installed, skipping Sentry initialization")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info("Starting Python Metrics Platform...")
    await init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down...")


_OPENAPI_TAGS = [
    {
        "name": "analyses",
        "description": (
            "Create, monitor, and cancel repository analyses. Includes the "
            "Server-Sent-Events endpoint used by the UI for live progress."
        ),
    },
    {
        "name": "metrics",
        "description": (
            "Read-only access to persisted metrics at file, class, function, "
            "and summary granularity. Supports pagination and filtering."
        ),
    },
    {
        "name": "download",
        "description": (
            "CSV and ZIP artifact downloads. When MinIO/S3 is configured, "
            "responses are presigned URLs; otherwise the file is streamed."
        ),
    },
    {
        "name": "auth",
        "description": (
            "JWT authentication. Only mounted when `AUTH_ENABLED=true`. "
            "Login returns a bearer token; protected routes require "
            "`Authorization: Bearer <token>`."
        ),
    },
    {
        "name": "health",
        "description": "Liveness probe used by Docker, Kubernetes, and the UI.",
    },
]

app = FastAPI(
    title="PyMetrics — Python Software Metrics Platform",
    description=(
        "Extract 50+ software-metric columns from any public GitHub repository and "
        "generate ML-ready CSV/Parquet datasets for software-quality research."
    ),
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "Cagatay Uresin",
        "url": "https://github.com/cagatayuresin/py-metrics",
        "email": "cagatayuresin@gmail.com",
    },
    license_info={"name": "MIT", "url": "https://opensource.org/license/mit"},
    openapi_tags=_OPENAPI_TAGS,
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Request logging middleware
app.add_middleware(RequestLoggingMiddleware)

# CORS
_allowed_origins = _settings.cors_origins.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(metrics.router)
app.include_router(download.router)


@app.get("/api/health", tags=["health"])
async def health_check():
    return {"status": "ok", "service": "python-metrics-platform"}
