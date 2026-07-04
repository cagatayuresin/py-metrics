# Security Policy

We take the security of **PyMetrics** seriously. This document explains how to
report vulnerabilities and what to expect from us.

## Supported versions

Only the latest minor release on the `main` branch receives security updates.

| Version | Supported |
|---------|-----------|
| `0.1.x` | ✅ |
| `< 0.1` | ❌ |

## Reporting a vulnerability

**Please do not open a public GitHub issue for security reports.**

Report privately using one of:

1. **GitHub Security Advisories** — preferred.
   Open a private advisory at
   [github.com/cagatayuresin/py-metrics/security/advisories/new](https://github.com/cagatayuresin/py-metrics/security/advisories/new).
2. **Email** — `cagatayuresin@gmail.com` with subject prefix `[py-metrics security]`.

Include:

- A clear description of the issue and affected component (backend / frontend / infra).
- Steps to reproduce, proof-of-concept code, or a minimal repro repository.
- Impact assessment (data exposure, RCE, DoS, auth bypass, SSRF, etc.).
- Any mitigations already in place.

## What to expect

| Step | Target SLA |
|------|------------|
| Acknowledgement of your report | within **72 hours** |
| Initial triage and severity rating | within **7 days** |
| Fix, disclosure, and release | within **90 days** for high/critical |

We follow coordinated disclosure: once a fix is available we will credit you (opt-in)
in the release notes and advisory.

## Scope

In scope:

- Code in this repository (backend, frontend, infra, CI).
- Published Docker images under `ghcr.io/cagatayuresin/py-metrics-*`.
- The Kaggle dataset (data leakage, PII in collected metrics).

Out of scope:

- Vulnerabilities in third-party dependencies with an already-public CVE — please
  open a normal issue and link the CVE.
- DoS against a self-hosted deployment without authentication.
- Social engineering, physical attacks, SPF/DKIM of non-project domains.

## Secure deployment recommendations

- Set `AUTH_ENABLED=true` and provide a strong `SECRET_KEY` in production.
- Run behind a reverse proxy with HTTPS and strict CORS (`CORS_ORIGINS=https://your.domain`).
- Use a dedicated Redis instance with `requirepass` and TLS.
- Mount `data/` on encrypted storage; outputs may contain source code excerpts.
- Keep the container image up to date (`ghcr.io/cagatayuresin/py-metrics-backend:latest`).
