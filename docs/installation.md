# Installation

PyMetrics ships as a Docker Compose stack. The default profile starts backend (FastAPI), worker (Celery), frontend (nginx), and Redis. Flower and MinIO are optional and start with `--profile full`. A one-shot `data-init` container normalizes bind-mount permissions.

## Prerequisites

- Docker 24+ with Compose V2.
- Roughly 3 GB free disk for images and extra space for analysis data.
- Ports `3000` and `8000` free on the host. The `full` profile also uses `5555`, `9000`, and `9001`.

## Quick start

```bash
git clone https://github.com/cagatayuresin/py-metrics.git
cd py-metrics
cp .env.example .env
docker compose up -d --build
```

To run the published GHCR images instead of building locally:

```bash
cp .env.example .env
docker compose pull
docker compose up -d --no-build
```

`PYMETRICS_VERSION` must match a published tag such as `1.1.0` or `latest`. Images appear on GHCR after a `v*.*.*` release tag is pushed.

Wait until `docker compose ps` shows the default services as `healthy`. Then open:

- **http://localhost:3000** — React UI
- **http://localhost:8000/docs** — Swagger (FastAPI)

Optional dashboards:

```bash
docker compose --profile full up -d --build
```

- **http://localhost:5555** — Flower
- **http://localhost:9001** — MinIO console

## Raspberry Pi notes

The checked-in `.env.example` is conservative for a Pi overnight run:

- two concurrent analyses
- two file-processing threads per analysis
- snapshot clones
- a longer analysis timeout
- Redis kept off the host network

## Environment variables

The most relevant knobs (full list in [.env.example](https://github.com/cagatayuresin/py-metrics/blob/main/.env.example)):

| Variable | Default | Purpose |
| --- | --- | --- |
| `CLONE_SHALLOW` | `true` | Fetch a snapshot only. |
| `CLONE_DEPTH` | `1` | Depth passed to shallow clone or SHA fetch. |
| `PYLINT_ENABLED` | `true` | Toggle Pylint. |
| `RUFF_ENABLED` | `true` | Toggle Ruff. |
| `BANDIT_ENABLED` | `true` | Toggle Bandit. |
| `PIP_AUDIT_ENABLED` | `false` | Optional dependency vulnerability audit. |
| `MAX_REPO_SIZE_MB` | `500` | Reject larger repositories before and after clone. |
| `MAX_FILE_COUNT` | `5000` | Hard cap on Python files analyzed per repo. |
| `ANALYSIS_TIMEOUT_SEC` | `3600` | Per-analysis timeout. |
| `AUTH_ENABLED` | `false` | When `true`, `SECRET_KEY` must be set to a real secret. |
| `S3_ENDPOINT_URL` | empty | Optional object storage endpoint. |
