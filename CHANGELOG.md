# Changelog

All notable changes to **PyMetrics** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Removed

- Git-history metrics (`age_days`, `revisions`, `authors`, churn) are no longer collected or exported.

### Changed

- Insights now explains how to read each chart and adds summary cards, rank distributions, and ranked file lists.
- File, class, and function names open the analyzed GitHub file at the recorded commit. Function links include the measured line range.
- CI runs backend tests and the frontend build on GitHub-hosted runners. Container images are published to GHCR by the GHCR workflow.
- GHCR release tags use the numeric version (`1.1.0`) so they match `PYMETRICS_VERSION`.

### Fixed

- Opening a page or tab after a frontend rebuild no longer stops on the error screen when an old script chunk is gone. The app reloads once and picks up the new files.
- Ruff runs with `--isolated`, so a repository config that this Ruff version cannot parse no longer drops the file scan.
- Insights loads file metrics again. The tab requested 500 rows while the API rejected any page larger than 200.
- CSV and ZIP downloads are named with repository, analysis date, branch, and commit.
- Ruff now runs from the installed binary, so findings are counted instead of stored as zero.
- Per-function Halstead metrics are stored. Radon returns each function as a name and report pair.
- File, class, function, and summary CSVs include `branch` and `tag` next to the commit and analysis date.

## [1.1.0] — 2026-12-27

### Added

- Snapshot-only clones, including pinned commit SHAs, with isolated `owner__repo__a{id}` checkout paths.
- Ruff, Bandit, fan-in, declared dependency counts, and a project maintainability score.
- Dataset pipeline skeleton: `repos.yaml`, `build.py`, `validate.py`, `merge.py`, dictionary, schema, provenance, and license.
- Backend coverage gate of 80% in CI.
- Dedicated Processes page, toast notifications, and History search/filter.
- CI quality job for Ruff lint/format and Bandit.

### Changed

- Default Compose profile no longer publishes Redis or starts Flower/MinIO. Use `docker compose --profile full up` for those services.
- Pinned Kombu 5.4.2 so Celery keeps working with the locked redis-py 5.2.1 client.
- Pylint extraction now reads the score from text output, because Pylint 3 JSON mode omits it.
- GitHub Pages documentation is English-only.
- Documentation under `docs/` for installation, usage, API, architecture, metrics, dataset, and development.
- Observability via `X-Request-ID` middleware and optional JSON logs.
- Optional MinIO profile and `data-init` bind-mount permission helper.
- Frontend Insights tab with heatmap, quality gate, PDF, and share-card exports.
- Preset demo repos on Home (Flask, Requests, FastAPI, Typer, Rich).
- UI palette, logo, and light/dark themes now use navy, mint, sand, and cream.
- Background analysis progress no longer overlays History actions.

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

[Unreleased]: https://github.com/cagatayuresin/py-metrics/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/cagatayuresin/py-metrics/compare/v0.1.0...v1.1.0
[0.1.0]: https://github.com/cagatayuresin/py-metrics/releases/tag/v0.1.0
