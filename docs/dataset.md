# Dataset

PyMetrics includes a companion dataset pipeline for curated Python repositories. The generation scripts live in [`dataset/`](https://github.com/cagatayuresin/py-metrics/tree/main/dataset); generated artifacts are meant to be published on Kaggle or another dataset host, not committed to this repository.

- **Name:** PyMetrics — Python Software Metrics Dataset
- **License:** CC-BY-4.0 (data). Code remains MIT.
- **Format:** CSV tables for file / class / function / summary metrics.
- **Provenance:** every run records the repository URL and resolved commit SHA. Optional refs can be set in [`dataset/repos.yaml`](https://github.com/cagatayuresin/py-metrics/blob/main/dataset/repos.yaml).

## Reproduce locally

```bash
cp .env.example .env
docker compose up -d --build
pip install -r dataset/requirements.txt
python dataset/build.py --base-url http://localhost:8000
python dataset/validate.py --output-dir dataset/output --strict
python dataset/merge.py --output-dir dataset/output --release-dir dataset/release --version v1
```

Fill `dataset/repos.yaml` before running `build.py`. A pinned commit is optional. When `ref` is omitted, the analyzer clones the default-branch snapshot.

## What's inside

- `pymetrics_v1_file.csv` — one row per Python file.
- `pymetrics_v1_class.csv` — CK / OO metrics per class.
- `pymetrics_v1_function.csv` — CC + Halstead per function.
- `pymetrics_v1_summary.csv` — one row per repository.
- `DATA_DICTIONARY.md`, `schema.json`, `PROVENANCE.md`, `LICENSE.md`.

See the dataset [README](https://github.com/cagatayuresin/py-metrics/blob/main/dataset/README.md) for column groupings and rebuild notes.

## What the dataset does not include

- No machine-learning model, no labels, no bug-prediction target.
- No source code — only the computed metrics.
- No contributor identities and no git-history metrics.
