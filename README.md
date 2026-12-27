<div align="center">

<img src="assets/logo.svg" alt="PyMetrics logo" width="120" />

# PyMetrics

**A self-hosted platform that clones GitHub repositories and extracts Python code metrics.**

Built for software-quality research, defect-prediction datasets, and code-health dashboards.

[![CI](https://github.com/cagatayuresin/py-metrics/actions/workflows/ci.yml/badge.svg)](https://github.com/cagatayuresin/py-metrics/actions/workflows/ci.yml)
[![GHCR](https://github.com/cagatayuresin/py-metrics/actions/workflows/ghcr.yml/badge.svg)](https://github.com/cagatayuresin/py-metrics/actions/workflows/ghcr.yml)
[![CodeQL](https://github.com/cagatayuresin/py-metrics/actions/workflows/codeql.yml/badge.svg)](https://github.com/cagatayuresin/py-metrics/actions/workflows/codeql.yml)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=cagatayuresin_py-metrics&metric=alert_status)](https://sonarcloud.io/summary/overall?id=cagatayuresin_py-metrics)
[![Reliability](https://sonarcloud.io/api/project_badges/measure?project=cagatayuresin_py-metrics&metric=reliability_rating)](https://sonarcloud.io/summary/overall?id=cagatayuresin_py-metrics)
[![Security](https://sonarcloud.io/api/project_badges/measure?project=cagatayuresin_py-metrics&metric=security_rating)](https://sonarcloud.io/summary/overall?id=cagatayuresin_py-metrics)
[![Maintainability](https://sonarcloud.io/api/project_badges/measure?project=cagatayuresin_py-metrics&metric=sqale_rating)](https://sonarcloud.io/summary/overall?id=cagatayuresin_py-metrics)
[![Bugs](https://sonarcloud.io/api/project_badges/measure?project=cagatayuresin_py-metrics&metric=bugs)](https://sonarcloud.io/summary/overall?id=cagatayuresin_py-metrics)
[![Vulnerabilities](https://sonarcloud.io/api/project_badges/measure?project=cagatayuresin_py-metrics&metric=vulnerabilities)](https://sonarcloud.io/summary/overall?id=cagatayuresin_py-metrics)
[![Ruff](https://img.shields.io/badge/lint-ruff-313C6E)](https://github.com/astral-sh/ruff)
[![Bandit](https://img.shields.io/badge/security-bandit-87CEB4)](https://github.com/PyCQA/bandit)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![ghcr.io](https://img.shields.io/badge/ghcr.io-py--metrics-0db7ed?logo=docker)](https://github.com/cagatayuresin/py-metrics/pkgs/container/py-metrics-backend)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Kaggle dataset](https://img.shields.io/badge/Kaggle-dataset-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/datasets/cagatayuresin/pymetrics-python-software-metrics)
[![Kaggle notebook](https://img.shields.io/badge/Kaggle-notebook-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/code/cagatayuresin/pymetrics-starter-analysis)

[Quick start](#quick-start) · [Dataset pipeline](dataset/README.md) · [Kaggle dataset](https://www.kaggle.com/datasets/cagatayuresin/pymetrics-python-software-metrics) · [Kaggle notebook](https://www.kaggle.com/code/cagatayuresin/pymetrics-starter-analysis) · [Documentation](https://cagatayuresin.github.io/py-metrics/) · [Cite this project](#-citation)

</div>

---

## Table of contents

- [What is PyMetrics?](#what-is-pymetrics)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Collected metrics](#collected-metrics)
- [CSV outputs](#csv-outputs)
- [Dataset pipeline](#dataset-pipeline)
- [Use cases](#-use-cases)
- [Configuration](#configuration)
- [Tech stack](#tech-stack)
- [Running tests](#running-tests)
- [Contributing](#-contributing)
- [Security](#-security)
- [Citation](#-citation)
- [License](#license)

---

## What is PyMetrics?

**PyMetrics** is a reproducible, open-source pipeline that:

1. **Clones** a public GitHub repository at a branch, tag, or pinned commit.
2. **Analyzes** every `.py` file with Radon, Pylint, Ruff, Bandit, and a custom AST walker. Snapshot clones are the default.
3. **Persists** results in SQLite, optionally mirrors artifacts to S3/MinIO, and streams live progress over SSE.
4. **Exports** four ML-ready CSVs and a ZIP bundle per analysis.
5. **Builds** a curated, multi-repo dataset published on Kaggle: [PyMetrics Python Software Metrics](https://www.kaggle.com/datasets/cagatayuresin/pymetrics-python-software-metrics), with a [starter notebook](https://www.kaggle.com/code/cagatayuresin/pymetrics-starter-analysis).

The project targets three audiences:

- 🎓 **Researchers** who need a reproducible metric pipeline for defect-prediction, code-smell, or software-evolution studies.
- 👷 **Engineering teams** who want a self-hostable dashboard for code-health monitoring across repos.
- 📊 **Data scientists** on Kaggle who want a ready-to-use, documented dataset of Python-metric observations.

## Architecture

```text
┌──────────────────────────────────────────────────────────────┐
│                      Docker Compose                          │
│                                                              │
│  ┌───────────┐    ┌───────────┐    ┌──────────┐              │
│  │ Frontend  │    │  Backend  │    │  Redis   │              │
│  │  (Nginx)  │───▶│ (FastAPI) │───▶│ (Broker) │              │
│  │  :3000    │    │  :8000    │    │  :6379   │              │
│  └───────────┘    └─────┬─────┘    └────┬─────┘              │
│                         │               │                    │
│                    ┌────┴────┐   ┌──────┴───────┐            │
│                    │ SQLite  │   │Celery Worker │            │
│                    │ (data)  │   └──────────────┘            │
│                    └─────────┘                               │
│                                                              │
│  Optional --profile full: Flower :5555, MinIO :9000/:9001    │
│  Volumes: ./data/repos, ./data/outputs, ./data/db            │
└──────────────────────────────────────────────────────────────┘
```

Detailed diagrams and data flow in [docs/architecture.md](docs/architecture.md).

## Quick start

### Option A — Docker Compose (recommended)

```bash
git clone https://github.com/cagatayuresin/py-metrics.git
cd py-metrics
cp .env.example .env
docker compose up --build
```

- **Frontend** → <http://localhost:3000>
- **Swagger UI** → <http://localhost:8000/docs>

Flower (`:5555`) and MinIO (`:9000` / `:9001`) start with `docker compose --profile full up --build`.

### Option B — Pull prebuilt images from GHCR

Images are published to GitHub Container Registry when a `v*.*.*` tag is pushed. `PYMETRICS_VERSION` in `.env` must match the image tag (`1.1.0`, `1.1`, or `latest`).

```bash
git clone https://github.com/cagatayuresin/py-metrics.git
cd py-metrics
cp .env.example .env
docker compose pull
docker compose up -d --no-build
```

### Option C — Local development

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend (separate shell)
cd frontend
npm install && npm run dev
```

## Collected metrics

### 1. Raw / Size (6) — `radon raw`
| Metric | Description |
|--------|-------------|
| `loc` | Total lines of code |
| `sloc` | Source lines of code |
| `lloc` | Logical lines of code |
| `cloc` | Comment lines of code |
| `blank` | Blank lines |
| `comments_ratio` | Comment ratio (cloc/loc) |

### 2. Cyclomatic Complexity (9) — `radon cc`
| Metric | Description |
|--------|-------------|
| `cc` / `cc_mean` | Cyclomatic complexity (average) |
| `cc_max`, `cc_min`, `cc_sum` | CC statistics |
| `cc_rank` | Complexity grade (A–F) |
| `num_functions`, `num_classes`, `num_methods` | Entity counts |

### 3. Maintainability Index (2) — `radon mi`
| Metric | Description |
|--------|-------------|
| `mi_score` | Maintainability score (0–100) |
| `mi_rank` | Maintainability grade (A/B/C) |

### 4. Halstead (12) — `radon hal`
| Metric | Description |
|--------|-------------|
| `h1`, `h2` | Distinct operators / operands |
| `N1`, `N2` | Total operators / operands |
| `vocabulary`, `length` | Program vocabulary and length |
| `calculated_length` | Expected length |
| `volume`, `difficulty`, `effort` | Information content / difficulty / effort |
| `time`, `bugs_halstead` | Estimated time (s), estimated bug count |

### 5. Object-Oriented / CK (13) — Custom AST walker
| Metric | Description |
|--------|-------------|
| `wmc` | Weighted Methods per Class |
| `dit` | Depth of Inheritance Tree |
| `noc` | Number of Children |
| `cbo` | Coupling Between Objects |
| `rfc` | Response for a Class |
| `lcom` | Lack of Cohesion of Methods |
| `nom`, `nof`, `nosf`, `nosm`, `norm`, `noc_methods`, `loc_class` | Method / field / override counts |

### 6. Pylint (5) — `pylint`
| Metric | Description |
|--------|-------------|
| `pylint_score` | Code quality score (0–10) |
| `pylint_errors` / `pylint_warnings` | Error / warning counts |
| `pylint_conventions` / `pylint_refactors` | Convention / refactor-suggestion counts |

### 7. Dependency (6) — AST import classification
| Metric | Description |
|--------|-------------|
| `imports_count` | Total import statements |
| `stdlib_imports`, `third_party_imports`, `internal_imports` | Classification |
| `fan_out` | Number of distinct imported modules |
| `fan_in` | Number of analyzed files that import this module |

### 8. Ruff (3) — `ruff check`
| Metric | Description |
|--------|-------------|
| `ruff_issues` | Total Ruff findings |
| `ruff_errors` / `ruff_warnings` | Error-like (`E`/`F`) and other findings |

### 9. Bandit (4) — `bandit`
| Metric | Description |
|--------|-------------|
| `bandit_issues` | Total Bandit findings |
| `bandit_high` / `bandit_medium` / `bandit_low` | Severity counts |

Full definitions, formulas, and references: [dataset/DATA_DICTIONARY.md](dataset/DATA_DICTIONARY.md) · [docs/metrics.md](docs/metrics.md).

## CSV outputs

| File | Granularity | Content |
|------|-------------|---------|
| `metrics_file.csv` | File | Raw, CC, MI, Halstead, Pylint, Ruff, Bandit, Dependency |
| `metrics_class.csv` | Class | CK / OO metrics |
| `metrics_function.csv` | Function | CC, Halstead per function |
| `metrics_summary.csv` | Project | Aggregated statistics |

Per-analysis outputs are written to descriptive directories under `data/outputs/`, for example:

```text
data/outputs/flask__20260503-002114__ref-main__a3__sha-1a2b3c4d5e6f/
```

The directory name includes repository, UTC timestamp, requested branch/tag/commit ref, analysis id, and the resolved commit when available. Browser downloads use the same identity in the file name, for example `flask__20260503-002114__ref-main__a3__sha-1a2b3c4d5e6f__file.csv`. CSV rows also carry `branch`, `tag`, `commit_hash`, and `analysis_date`. Artifacts are mirrored to S3/MinIO using the same prefix if object storage is configured.

## Dataset pipeline

The `dataset/` directory contains a reproducible pipeline for collecting metrics from a repository list you provide. Generated release files are intentionally ignored by Git and should be published through Kaggle or another data-hosting platform instead of being committed to this repository.

The release pipeline produces:

- `pymetrics_v1_file.csv` — per-file metrics.
- `pymetrics_v1_class.csv` — per-class CK metrics.
- `pymetrics_v1_function.csv` — per-function complexity/Halstead.
- `pymetrics_v1_summary.csv` — per-project aggregates.
- [`DATA_DICTIONARY.md`](dataset/DATA_DICTIONARY.md), [`schema.json`](dataset/schema.json), [`PROVENANCE.md`](dataset/PROVENANCE.md), [`LICENSE.md`](dataset/LICENSE.md).

The published release is on Kaggle:

- Dataset: [PyMetrics Python Software Metrics](https://www.kaggle.com/datasets/cagatayuresin/pymetrics-python-software-metrics)
- Starter notebook: [PyMetrics starter analysis](https://www.kaggle.com/code/cagatayuresin/pymetrics-starter-analysis)

See [dataset/README.md](dataset/README.md) for rebuild commands, schema, provenance, validation, and packaging notes.

## 💡 Use cases

- **Defect-prediction models** — join the metric tables with an external bug-fix oracle or future-window target.
- **Code-quality dashboards** — self-host an internal dashboard to track metric trends across your organization's repos.
- **Teaching software engineering** — materialize abstract concepts (cyclomatic complexity, maintainability index) on real codebases.
- **Code review triage** — sort PR diffs by complexity delta or CK metric changes.
- **Comparative research** — benchmark Python frameworks (Django vs. Flask vs. FastAPI) on a common metric footing.
- **Refactoring prioritization** — quality-gate filters (`MI < 20 AND CC_max > 10`) surface high-risk files first.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MAX_REPO_SIZE_MB` | `500` | Maximum repository size (MB) |
| `ANALYSIS_TIMEOUT_SEC` | `3600` | Analysis timeout (seconds) |
| `SKIP_TEST_FILES` | `true` | Skip `test*/` directories during analysis |
| `MAX_FILE_COUNT` | `5000` | Maximum Python files to analyze |
| `BATCH_MAX_REPOSITORIES` | `1000` | Maximum repository URLs accepted by one batch request |
| `CLONE_SHALLOW` | `true` | Fetch a snapshot only |
| `PYLINT_ENABLED` | `true` | Toggle Pylint metric extraction |
| `RUFF_ENABLED` | `true` | Toggle Ruff metric extraction |
| `BANDIT_ENABLED` | `true` | Toggle Bandit security extraction |
| `PIP_AUDIT_ENABLED` | `false` | Optional dependency vulnerability audit |
| `PROCESS_WORKERS` | `2` | Parallel file-processing threads inside one analysis task |
| `CELERY_WORKER_CONCURRENCY` | `2` | Analyses processed concurrently by the worker container |
| `AUTH_ENABLED` | `false` | Enable JWT auth (set `true` in production) |
| `SECRET_KEY` | *(required if auth enabled)* | JWT signing key |
| `SENTRY_DSN` | *(empty)* | Optional Sentry error tracking |
| `S3_ENDPOINT_URL` | *(empty)* | MinIO/S3 endpoint |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed CORS origins (comma-separated) |

See [`.env.example`](.env.example) for the complete list.

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI, SQLAlchemy 2 (async), Celery, Redis, slowapi, sse-starlette |
| Frontend | React 18, Vite, Bulma, Recharts, Tabler Icons |
| Metrics | Radon, Pylint, Ruff, Bandit, GitPython, custom AST walker |
| Infrastructure | Docker Compose, Nginx, optional Flower and MinIO |
| Database | SQLite (aiosqlite), Alembic migrations |
| Testing | pytest, pytest-asyncio, pytest-cov, httpx |
| Docs | MkDocs Material (`cagatayuresin.github.io/py-metrics`) |

## Running tests

CI runs Ruff, Bandit, backend pytest with an 80% coverage gate, and the frontend production build. Container images are published separately to GHCR.

```bash
# Backend
cd backend
pip install -r requirements.txt
pytest --cov=app --cov-report=term-missing --cov-fail-under=80

# Frontend
cd frontend
npm ci
npm run build
```

## 🤝 Contributing

We welcome issues, PRs, and dataset contributions! Start here:

- [CONTRIBUTING.md](CONTRIBUTING.md) — development setup, code style, commit convention
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [Good first issues](https://github.com/cagatayuresin/py-metrics/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22)

## 🔒 Security

Please report vulnerabilities privately — see [SECURITY.md](SECURITY.md). Do **not** open a public issue.

## 📚 Citation

If you use PyMetrics or the [Kaggle dataset](https://www.kaggle.com/datasets/cagatayuresin/pymetrics-python-software-metrics) in academic work, please cite:

```bibtex
@software{uresin_pymetrics_2026,
  author    = {Uresin, Cagatay},
  title     = {{PyMetrics}: A Python Software Metrics Extraction Platform},
  year      = {2026},
  version   = {1.1.0},
  url       = {https://github.com/cagatayuresin/py-metrics},
  license   = {MIT}
}
```

See [CITATION.cff](CITATION.cff) for machine-readable citation metadata (GitHub auto-renders the "Cite this repository" button).

## License

Code is licensed under the [MIT License](LICENSE). The [Kaggle dataset](https://www.kaggle.com/datasets/cagatayuresin/pymetrics-python-software-metrics) is released under [CC BY 4.0](dataset/LICENSE.md). See per-repo licenses in [dataset/PROVENANCE.md](dataset/PROVENANCE.md).
