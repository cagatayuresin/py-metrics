# Contributing to PyMetrics

Thanks for your interest in improving **PyMetrics**! This document describes
how to propose changes, the development workflow, and the quality bars we keep.

- 🐛 **Bug reports** → open an issue with the `Bug report` template.
- ✨ **Feature requests** → open an issue with the `Feature request` template.
- 🔒 **Security issues** → **do not open a public issue.** Follow [SECURITY.md](SECURITY.md).
- 💬 **Questions / dataset usage** → use [GitHub Discussions](https://github.com/cagatayuresin/py-metrics/discussions).

## Quick start (development)

Requirements: Python 3.11+, Node 20+, Docker (optional but recommended).

```bash
git clone https://github.com/cagatayuresin/py-metrics.git
cd py-metrics
cp .env.example .env

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend (separate shell)
cd frontend
npm install
npm run dev

# Pre-commit hooks
pip install pre-commit
pre-commit install
```

Or just `docker compose up --build` to spin up the full stack.

## Development workflow

1. **Fork** the repository and create a topic branch off `main`:
   `git checkout -b feat/heatmap-viz` or `fix/summary-cache-invalidation`.
2. Make focused changes; keep unrelated refactors in separate PRs.
3. Run the quality gates locally (see below).
4. Update or add entries in `CHANGELOG.md` under `## [Unreleased]`.
5. Push and open a pull request against `main`. Fill in the PR template.
6. A maintainer will review within ~5 business days.

### Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(frontend): add metric heatmap component
fix(backend): invalidate summary cache on analysis completion
docs(readme): add kaggle dataset badge
chore(ci): bump actions/checkout to v5
```

Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
`build`, `ci`, `chore`, `revert`. Breaking changes: append `!` and add
`BREAKING CHANGE:` in the body.

## Quality gates (must pass before merge)

```bash
# Backend
cd backend
ruff check .
ruff format --check .
bandit -r app -ll
pytest --cov=app --cov-report=term-missing --cov-fail-under=80

# Frontend
cd frontend
npm run build
```

CI runs Ruff, Bandit, backend tests, the frontend production build, and CodeQL.
Container images are published to GHCR by the GHCR workflow, not by CI.
A PR cannot merge with failing gates.

### Adding a new metric

1. Implement the extractor in `backend/app/services/<domain>_service.py`.
2. Add corresponding columns to `backend/app/models/db_models.py` and an
   Alembic migration (`alembic revision --autogenerate -m "add <metric>"`).
3. Expose the field in the relevant Pydantic schema under
   `backend/app/schemas/`.
4. Update the CSV writer in `backend/app/services/csv_service.py`.
5. **Document the metric** in `dataset/DATA_DICTIONARY.md` AND `docs/metrics.md`.
6. Add a unit test in `backend/tests/test_<domain>_service.py`.

### Adding a frontend chart or page

1. Components go under `frontend/src/components/`, pages under `frontend/src/pages/`.
2. Reuse the existing design tokens in `frontend/src/index.css`
   (`var(--primary)`, `var(--bg)`, …) — do not hard-code colors.
3. Make sure it works in both light and dark themes.
4. For charts, prefer the existing Recharts setup; keep the Python-blue /
   Python-yellow palette for brand consistency.

## Code style

- **Python** — [Ruff](https://docs.astral.sh/ruff) for linting and formatting,
  type hints on public functions, docstrings for services and routers.
- **JavaScript/JSX** — ESLint, 2-space indent, function components + hooks,
  no default exports except for pages/components.
- **YAML / JSON** — 2-space indent.

## Dataset contributions

If you want to add a repository to the curated Kaggle dataset, edit
[`dataset/repos.yaml`](dataset/repos.yaml) with:

```yaml
repositories:
  - url: https://github.com/pallets/click
    ref: 2.32.3          # optional branch, tag, or commit SHA
    category: devtools
    license: BSD-3-Clause
    star_count_at_pick: 15000
    note: "CLI framework — representative of small-surface-area libraries"
```

The repo must be **permissively licensed** (MIT, BSD, Apache-2.0) and have
`> 500` stars at pick time.

## License

By contributing, you agree that your contributions will be licensed under the
project's [MIT license](LICENSE).
