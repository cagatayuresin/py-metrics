# Development

The repo is a single Docker Compose stack with three independently-developable pieces: the FastAPI/Celery backend, the React/Vite frontend, and the dataset pipeline. Project verification is Docker-first: CI and local smoke tests use Compose rather than host virtualenvs or host `node_modules`.

## Setup

```bash
git clone https://github.com/cagatayuresin/py-metrics.git
cd py-metrics
cp .env.example .env
docker compose up -d              # brings the full stack up
```

For quick syntax-only editor work you can still run tools locally, but Docker results are authoritative. Keep host `.venv` and `node_modules` out of the repo.

```bash
# Rebuild one service after code changes
docker compose build backend
docker compose build frontend
```

## Quality checks

```bash
# Backend tests
docker compose run --rm --no-deps backend pytest

# Frontend production build
docker compose build frontend

# Full stack smoke test
docker compose up -d --build
docker compose ps
docker compose logs --tail=120 backend worker frontend
```

CI runs the Docker build/test commands on every push (see [.github/workflows/ci.yml](https://github.com/cagatayuresin/py-metrics/blob/main/.github/workflows/ci.yml)).

## Commit / PR workflow

- Conventional Commits — `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`, `ci:`.
- One concern per PR. Attach a short screenshot for any UI change.
- Update [`CHANGELOG.md`](https://github.com/cagatayuresin/py-metrics/blob/main/CHANGELOG.md) for user-visible changes.
- The PR template has a checklist — follow it.

Full details in [CONTRIBUTING.md](https://github.com/cagatayuresin/py-metrics/blob/main/CONTRIBUTING.md).

## Project structure cheat-sheet

| Where | What |
| --- | --- |
| [backend/app/routers/](https://github.com/cagatayuresin/py-metrics/tree/main/backend/app/routers) | HTTP route handlers (FastAPI). |
| [backend/app/services/](https://github.com/cagatayuresin/py-metrics/tree/main/backend/app/services) | Metric extractors (radon, pylint, pydriller), storage, cache, auth. |
| [backend/app/tasks/](https://github.com/cagatayuresin/py-metrics/tree/main/backend/app/tasks) | Celery entry point + `analysis_task` pipeline + `file_processor`. |
| [backend/app/models/](https://github.com/cagatayuresin/py-metrics/tree/main/backend/app/models) | SQLAlchemy models. |
| [backend/app/schemas/](https://github.com/cagatayuresin/py-metrics/tree/main/backend/app/schemas) | Pydantic v2 request / response models. |
| [frontend/src/pages/](https://github.com/cagatayuresin/py-metrics/tree/main/frontend/src/pages) | Top-level React pages (Home, History, AnalysisDetail, Compare, References, auth pages). |
| [frontend/src/components/](https://github.com/cagatayuresin/py-metrics/tree/main/frontend/src/components) | Reusable UI bits — charts, tables, forms. |
| [dataset/](https://github.com/cagatayuresin/py-metrics/tree/main/dataset) | Kaggle dataset pipeline (build, validate, merge, notebooks). |
| [docs/](https://github.com/cagatayuresin/py-metrics/tree/main/docs) | This MkDocs site. |

## Releasing

- Bump [`VERSION`](https://github.com/cagatayuresin/py-metrics/blob/main/VERSION), [`backend/app/__init__.py`](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/__init__.py), and [`frontend/package.json`](https://github.com/cagatayuresin/py-metrics/blob/main/frontend/package.json).
- Add a `## [X.Y.Z] — YYYY-MM-DD` section to `CHANGELOG.md`.
- Tag and push: `git tag v0.1.0 && git push --tags`.
- `docker-publish.yml` pushes `ghcr.io/cagatayuresin/py-metrics-{backend,frontend}:X.Y.Z` when a `v*.*.*` tag is pushed or the workflow is run manually.

## Debugging tips

- `docker compose logs -f backend worker` — follow both at once.
- `docker compose exec backend sqlite3 /data/db/metrics.db ".tables"` — poke at the DB.
- `docker compose exec worker celery -A app.tasks.celery_app inspect active` — see running tasks.
- Flower at `http://localhost:5555` for a friendlier view.
- Add `LOG_FORMAT=json` to `.env` to emit structured logs (`request_id`, `analysis_id`, levels) ready for an aggregator.
- Inspect generated artifacts under `data/outputs/<repo>__<date>__ref-...__a<id>__sha-.../`.
