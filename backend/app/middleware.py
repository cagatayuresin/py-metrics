"""
Custom middleware for request logging and monitoring.
"""
import time
import uuid
import logging
import contextvars

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("app.requests")

# Propagates the per-request identifier into downstream loggers (services,
# tasks) via the `RequestIdLogFilter` attached in `app.main`.
request_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)


class RequestIdLogFilter(logging.Filter):
    """Injects the current request_id into every LogRecord as `%(request_id)s`."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get()
        return True


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Attach a request_id, log method/path/status/duration, echo the id back."""

    HEADER = "X-Request-ID"

    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get(self.HEADER)
        rid = incoming or uuid.uuid4().hex
        token = request_id_ctx.set(rid)
        start = time.time()
        try:
            response = await call_next(request)
            duration_ms = round((time.time() - start) * 1000)
            response.headers[self.HEADER] = rid

            path = request.url.path
            is_quiet = (
                path in ("/api/health",)
                or path.startswith("/docs")
                or path.startswith("/redoc")
            )
            if not is_quiet:
                logger.info(
                    "%s %s -> %d (%dms)",
                    request.method,
                    path,
                    response.status_code,
                    duration_ms,
                )
            return response
        finally:
            request_id_ctx.reset(token)
