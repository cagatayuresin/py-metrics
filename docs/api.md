# API reference

The backend exposes a small REST surface plus a Server-Sent-Events stream for progress. Full schemas with examples live at [`/docs`](http://localhost:8000/docs) (Swagger) and [`/redoc`](http://localhost:8000/redoc).

## Routers at a glance

| Prefix | Source | Purpose |
| --- | --- | --- |
| `/api/health` | [backend/app/main.py](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/main.py) | Liveness probe. |
| `/api/analyses` | [backend/app/routers/analysis.py](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/routers/analysis.py) | Create / list / inspect runs, subscribe to SSE. |
| `/api/analyses/{id}/metrics/*` | [backend/app/routers/metrics.py](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/routers/metrics.py) | Query persisted metrics by granularity level. |
| `/api/analyses/{id}/download/*` | [backend/app/routers/download.py](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/routers/download.py) | CSV / ZIP artifact downloads (with optional S3 presign). |
| `/api/auth` | [backend/app/routers/auth.py](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/routers/auth.py) | JWT login / user management. Routes are mounted; protected write routes enforce auth only when `AUTH_ENABLED=true`. |

## Core endpoints

### Create analysis

```http
POST /api/analyses
Content-Type: application/json

{"repo_url": "https://github.com/pallets/flask", "branch": "main"}
```

Response:

```json
{"id": 1, "status": "pending", "created_at": "2026-04-24T12:00:00Z"}
```

Use `ref` to pin a tag or commit:

```json
{"repo_url": "https://github.com/psf/requests", "ref": "v2.32.3"}
```

### List analyses

```http
GET /api/analyses?skip=0&limit=50&status=done&q=flask
```

`status` accepts a lifecycle value or `active` for unfinished jobs. `q` searches repository name, URL, branch, and tag.

### Subscribe to progress

```http
GET /api/analyses/{id}/stream
Accept: text/event-stream
```

Emits `progress` events with `status`, `progress`, `message`, and current-file metadata. The stream closes after `done` or `failed`.

### Fetch metrics

```http
GET /api/analyses/{id}/metrics/files?page=1&per_page=100
GET /api/analyses/{id}/metrics/classes?page=1&per_page=100
GET /api/analyses/{id}/metrics/functions?page=1&per_page=100
GET /api/analyses/{id}/metrics/summary
```

The table endpoints support `sort_by`, `sort_dir`, and `search`. Responses are paginated with `total` + `items` envelopes.

### Download artifacts

```http
GET /api/analyses/{id}/download/file
GET /api/analyses/{id}/download/class
GET /api/analyses/{id}/download/function
GET /api/analyses/{id}/download/summary
GET /api/analyses/{id}/download/all
```

The backend first checks the local artifact directory under `data/outputs/<descriptive-run-prefix>/`. Download filenames include the repository, UTC timestamp, branch or tag, analysis id, and commit, for example `flask__20260503-002114__ref-main__a3__sha-1a2b3c4d5e6f__file.csv`. When MinIO is configured and the local file is unavailable, downloads fall back to the matching object-storage key and may redirect to a presigned URL.

## Authentication

Disabled by default (`AUTH_ENABLED=false`). When enabled:

```http
POST /api/auth/register     -> user profile
POST /api/auth/login        -> {access_token, token_type}
GET  /api/auth/me           (Bearer <token>)
```

Tokens are HS256 JWTs with an expiry controlled by `JWT_EXPIRE_MINUTES`. `SECRET_KEY` is mandatory in production.

## Rate limiting

[slowapi](https://github.com/laurentS/slowapi) is wired into [backend/app/rate_limit.py](https://github.com/cagatayuresin/py-metrics/blob/main/backend/app/rate_limit.py). The defaults lean on the conservative side for local development — tune per-route decorators for public deployments.

## Errors

FastAPI returns validation and application errors as a JSON detail payload:

```json
{"detail": "<human-readable message>"}
```

- `400` — validation failures (malformed URL, repo too big).
- `404` — analysis / artifact not found.
- `409` — duplicate email during registration.
- `429` — rate limit exceeded.
- `500` — unexpected backend error (check `request_id` in the logs).
