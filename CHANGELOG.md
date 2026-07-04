# Changelog

All notable changes to **PyMetrics** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Dataset pipeline (`dataset/`).** Curated 60 pinned Python repos (`repos.yaml`), batch runner (`build.py`), schema + NaN validator, parquet/CSV merger, per-level auto-cards.
- **Kaggle-ready documentation.** `DATA_DICTIONARY.md`, `schema.json` (JSON Schema Draft 2020-12), `PROVENANCE.md`, `LICENSE.md`, dataset `README.md`, `PUBLISH_TO_KAGGLE.md`.
- **EDA notebooks.** `01_exploratory_analysis.ipynb` (14 descriptive cells) + `02_kaggle_getting_started.ipynb` starter template.
- **CI/CD expansion.** `docker-publish.yml` (GHCR, semver tags, Trivy SARIF), `release.yml` (tag-driven), `codeql.yml`, `docs.yml` (MkDocs → Pages), `dataset-validate.yml`.
- **MkDocs Material site** under `docs/` — installation, usage, API, architecture (Mermaid), metrics, dataset, development.
- **Observability.** `X-Request-ID` middleware with contextvar propagation; dual text/JSON log formatter switched by `LOG_FORMAT`.
- **OpenAPI polish.** Grouped tag descriptions + `Field(description=…, examples=…)` on every Pydantic schema.
- **MinIO in the stack.** One-shot `minio-init` bootstraps the bucket; backend/worker wait on `service_completed_successfully`.
- **Data bind-mount init.** `data-init` alpine container chowns `/data` to UID 1000 so non-root backend/worker can write on Windows/macOS.
- **Shallow clone toggle** via `CLONE_SHALLOW` + `CLONE_DEPTH`. Shallow by default; falls back to full history when git metrics are needed.
- **Frontend Insights tab** in `AnalysisDetail` — `TrendChart`, `MetricHeatmap`, `ScatterCCvsLOC`, `QualityGate`, plus one-click `PdfReport` and `ShareCard` exports.
- **Preset demo repos** on Home (Flask, Requests, FastAPI, Typer, Rich) for faster onboarding.

### Changed

- Healthchecks for flower / frontend / worker corrected (port, IPv4 bind, `$HOSTNAME` expansion).
- Frontend `package.json` version synced to `0.1.0` to match backend and `VERSION`.

## [0.1.0] — 2026-04-23

Initial public release.

### Added

- **Backend (FastAPI + Celery + SQLAlchemy async)**
  - `/api/analyses` CRUD endpoints with rate-limiting (slowapi + Redis).
  - `/api/analyses/{id}/stream` Server-Sent Events endpoint for real-time progress.
  - `/api/analyses/{id}/metrics/{files,classes,functions,summary}` paginated metric endpoints with sort/search.
  - `/api/analyses/{id}/download/{file|class|function|summary|all}` CSV/ZIP export with local-disk and S3/MinIO fallback.
  - Optional JWT authentication (`/api/auth/{register,login,me}`) controlled by `AUTH_ENABLED`.
  - Celery worker pipeline with 8 lifecycle stages (cloning → discovering → analyzing → generating → done).
  - Redis-backed summary caching with configurable TTL.
  - Alembic migrations and SQLite (aiosqlite) persistence.
- **Metric extraction (59 metrics)**
  - 6 raw/size metrics (Radon raw).
  - 9 cyclomatic-complexity metrics (Radon CC).
  - 2 maintainability-index metrics (Radon MI).
  - 12 Halstead metrics (Radon Hal).
  - 13 object-oriented / CK metrics (custom AST walker: WMC, DIT, NOC, CBO, RFC, LCOM, …).
  - 7 Git-history metrics via PyDriller (age, revisions, authors, bug-fix commits, `is_buggy` label).
  - 5 Pylint metrics (score, errors, warnings, conventions, refactors).
  - 5 dependency metrics (imports, stdlib/third-party/internal classification, fan-out).
- **Frontend (React 18 + Vite + Bulma + Recharts)**
  - Single and batch analysis submission.
  - Live SSE progress panel with reconnection.
  - Analysis history, delete, rerun.
  - Metric dashboard with KPI cards, bar charts, sortable/searchable tables.
  - Cross-analysis comparison view.
  - Metric-reference dictionary.
  - Full light/dark mode with persistence.
  - JWT-based auth pages.
- **Infrastructure**
  - `docker-compose.yml` orchestrates backend, Celery worker, Flower, frontend (Nginx), Redis, and optional MinIO.
  - GitHub Actions CI: ruff, black, pytest, npm build, docker build.
  - Pre-commit hooks (black, ruff, eslint).

### Known limitations

- Celery task uses a synchronous Pylint subprocess; a dedicated thread-pool refactor is planned in 0.2.0.
- Summary cache is not auto-invalidated when an analysis completes (workaround: manual `DELETE /api/cache`).
- Only `bar` charts are wired into the dashboard; trend/heatmap/scatter land in 0.2.0.
- TypeScript migration and automated frontend tests are not yet in place.

[Unreleased]: https://github.com/cagatayuresin/py-metrics/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/cagatayuresin/py-metrics/releases/tag/v0.1.0
