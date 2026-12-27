# PyMetrics

**PyMetrics** is a self-hostable platform that turns any Python repository
into software-metric tables for dashboards, research, or downstream ML.

<figure markdown>
  ![PyMetrics logo](assets/logo.svg){ width="140" }
</figure>

## What it does

- Accepts a GitHub URL, clones a snapshot of the repository, and produces per-file,
  per-class, and per-function metrics.
- Combines Radon, a custom AST walker, Pylint, Ruff, Bandit, and import analysis
  into CSV tables.
- Streams live progress over Server-Sent Events; results land in SQLite.
- Exports CSV / ZIP artifacts under descriptive repo/ref/date folders.
- Ships a dataset pipeline so you can analyze a repository list and merge the
  resulting tables.

## Why it exists

Metrics pipelines are everywhere and yet nowhere: every lab re-implements
"clone → measure → aggregate" in a notebook that no one can reproduce.
PyMetrics makes the pipeline a reproducible service.

## Getting started

- [Install](installation.md) — `docker compose up` or native Python.
- [Usage](usage.md) — analyze your first repo via UI or REST.
- [Metrics reference](metrics.md) — every metric, its units, and references.
- [Dataset](dataset.md) — the dataset pipeline and how to rebuild a release.
- [Architecture](architecture.md) — how the pieces fit together.

## Citing

Both the analyzer and any published metric tables are citable. See `CITATION.cff`
at the repository root.
