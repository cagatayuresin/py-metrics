# PyMetrics dataset pipeline

This directory turns a list of GitHub repositories into mergeable CSV tables.
You choose the repositories, run the analyzer, then publish the release files
wherever you want, including Kaggle.

Generated artifacts stay out of Git:

- `dataset/output/` — per-run downloads
- `dataset/release/` — merged `pymetrics_v1_*` tables

## Fill the repository list

Edit [`repos.yaml`](repos.yaml). Each entry needs a public GitHub `url`.
`ref` is optional. When it is omitted, PyMetrics analyzes the default-branch
snapshot and stores the resolved commit SHA in the output tables.

```yaml
repositories:
  - url: https://github.com/pallets/click
    category: devtools
    license: BSD-3-Clause
    star_count_at_pick: 15000
    note: "CLI framework"
```

## Rebuild

Start the API, then run the pipeline from the repository root:

```bash
cp .env.example .env
docker compose up -d --build
pip install -r dataset/requirements.txt
python dataset/build.py --base-url http://localhost:8000
python dataset/validate.py --output-dir dataset/output --strict
python dataset/merge.py --output-dir dataset/output --release-dir dataset/release --version v1
```

`build.py` submits each repository, waits for completion, and downloads the
four CSV files plus the ZIP bundle.

## Release files

- `pymetrics_v1_file.csv`
- `pymetrics_v1_class.csv`
- `pymetrics_v1_function.csv`
- `pymetrics_v1_summary.csv`

See [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md), [`schema.json`](schema.json),
[`PROVENANCE.md`](PROVENANCE.md), and [`LICENSE.md`](LICENSE.md).
