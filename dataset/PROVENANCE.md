# Provenance

Each dataset row comes from one PyMetrics analysis run.

| Field | Source |
| --- | --- |
| `repo_url` | URL submitted from `dataset/repos.yaml` or the API |
| `commit_hash` | Commit checked out after the snapshot clone |
| `analysis_date` | UTC timestamp when the analysis row was created |
| Tool versions | Backend image packages in `backend/requirements.txt` |

Default clones are snapshots (`CLONE_SHALLOW=true`, `CLONE_DEPTH=1`). The
dataset records the resolved commit and does not include git-history metrics.

Record the PyMetrics version, image tag, and the filled `repos.yaml` next to
any published release.
