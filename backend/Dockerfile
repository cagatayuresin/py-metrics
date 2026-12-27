# syntax=docker/dockerfile:1.7
# --------------------------------------------------------------------
# PyMetrics backend — FastAPI + Celery worker image
# --------------------------------------------------------------------

# ---- Stage 1: builder ---------------------------------------------------
FROM python:3.15-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

COPY requirements.lock .
RUN pip install --no-cache-dir --only-binary ':all:' --require-hashes --prefix=/install -r requirements.lock


# ---- Stage 2: runtime ---------------------------------------------------
FROM python:3.15-slim AS runtime

ARG VERSION=1.1.0
ARG VCS_REF
ARG BUILD_DATE

# OCI image labels
LABEL org.opencontainers.image.title="PyMetrics backend" \
      org.opencontainers.image.description="FastAPI + Celery service that extracts 50+ Python software-metric columns from GitHub repositories." \
      org.opencontainers.image.source="https://github.com/cagatayuresin/py-metrics" \
      org.opencontainers.image.url="https://github.com/cagatayuresin/py-metrics" \
      org.opencontainers.image.documentation="https://cagatayuresin.github.io/py-metrics/" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.authors="Cagatay Uresin <cagatayuresin@gmail.com>" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.vendor="cagatayuresin"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/install/bin:${PATH}" \
    PYTHONPATH="/install/lib/python3.11/site-packages"

# OS deps: git is required by GitPython; curl by the HEALTHCHECK.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git curl \
    && rm -rf /var/lib/apt/lists/*

# Non-root user with a stable UID/GID (1000) so bind-mounted data
# keeps ownership consistent across hosts.
RUN groupadd --system --gid 1000 app \
    && useradd  --system --uid 1000 --gid app --home-dir /home/app --shell /usr/sbin/nologin app

# Bring in the prebuilt dependency tree
COPY --from=builder /install /install

WORKDIR /app
COPY --chown=app:app alembic.ini .
COPY --chown=app:app alembic ./alembic
COPY --chown=app:app app ./app

# Runtime data directories
RUN mkdir -p /data/repos /data/outputs /data/db \
    && chown -R app:app /data /app

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl --fail --silent http://127.0.0.1:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
