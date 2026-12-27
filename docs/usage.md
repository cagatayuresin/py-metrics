# Usage

PyMetrics accepts a public GitHub URL, clones a snapshot of the repository, and runs Radon, AST, Pylint, Ruff, Bandit, and import analysis over every non-test Python file. Results are stored at file / class / function / summary level in SQLite. CSV and ZIP downloads are served from local disk, or from object storage when S3 is configured.

## From the web UI

1. Paste a GitHub URL on the **Home** page (`https://github.com/<owner>/<repo>`) and optionally a branch.
2. Click **Analyze**. The page subscribes to the server-sent-events stream and reports stages such as `pending`, `cloning`, `discovering`, `analyzing`, `generating`, and `done`.
3. When the run completes, the dashboard opens with KPI cards, a file-level table, and per-class / per-function drill-downs. File, class, and function names open the analyzed GitHub snapshot at that commit.
4. Use the download buttons to export CSVs or the full ZIP bundle, and open **Insights** for reading notes, distributions, ranked files, heatmap, scatter, quality-gate, PDF, and share-card views.
5. Follow queued and running jobs on **Processes**. Search and filter completed work on **History**.

## From the REST API

Trigger an analysis:

```bash
curl -X POST http://localhost:8000/api/analyses \
     -H "Content-Type: application/json" \
     -d '{"repo_url": "https://github.com/pallets/flask", "branch": "main"}'
```

Pin a tag or commit:

```bash
curl -X POST http://localhost:8000/api/analyses \
     -H "Content-Type: application/json" \
     -d '{"repo_url": "https://github.com/psf/requests", "ref": "v2.32.3"}'
```

Stream progress:

```bash
curl -N http://localhost:8000/api/analyses/<id>/stream
```

Download the CSV for a granularity level:

```bash
curl -o file.csv http://localhost:8000/api/analyses/<id>/download/file
curl -o all.zip  http://localhost:8000/api/analyses/<id>/download/all
```

On disk, completed runs are written under `data/outputs/` with descriptive prefixes:

```text
<repo>__<UTC timestamp>__ref-<branch-or-tag-or-sha>__a<analysis id>__sha-<commit>/
```

Example:

```text
flask__20260503-002114__ref-main__a3__sha-1a2b3c4d5e6f/
```

List recent runs:

```bash
curl http://localhost:8000/api/analyses?limit=20
```

See `/docs` for the full OpenAPI schema.

## Configuration knobs that change behavior

| Setting | Effect on output |
| --- | --- |
| `PYLINT_ENABLED=false` | `pylint_*` columns are `null`. Analysis completes ~50 % faster. |
| `SKIP_TEST_FILES=true` | `test_*.py`, `*_test.py`, and files under `tests/` are excluded. |
| `MAX_FILE_COUNT` | Discovery stops past this cap and logs a warning. |
| `MAX_REPO_SIZE_MB` | Rejects repositories that exceed the configured size after clone. |

## Quality gates

The Insights tab explains how to read each chart, then lets you pass thresholds and see which files fail:

- Maintainability Index ≥ 20 (A-tier)
- Cyclomatic complexity max ≤ 10
- Pylint score ≥ 7.0
- Ruff findings ≤ 10
- Bandit high-severity findings ≤ 0

These are presentation-only — they do not influence the stored metrics.
