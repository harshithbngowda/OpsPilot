# OpsPilot Development Log

## Phase 0: Environment Assessment & Architecture
- **Date**: 2026-12-03
- **Environment Observed**:
  - OS: Windows 10.0.26200 (64-bit), 8 CPU cores
  - RAM: ~42.73 GB total, ~22.94 GB available
  - GPU: None detected (CPU inference)
  - Disk: `D:\` 120.42 GB free, `C:\` 51.06 GB free
  - Tools: Python 3.11.9, Node.js v22.22.3, npm 10.9.8, Docker 29.6.1, Docker Compose v5.2.0, Git 2.54.0
  - Ollama: Not yet installed (port 11434 free); target models `qwen2.5:3b` (~1.9 GB) + `nomic-embed-text` (~274 MB)
  - Ports checked: 3000, 3100, 5432, 8000, 8080, 8081, 9090, 11434 are all free.
- **Created**: `AGENTS.md`, `.agents/rules/security.md`, `.agents/rules/engineering.md`, `.gitignore`, `.env.example`, `SECURITY.md`, `README.md`, `docs/architecture.md`, `docs/setup.md`, `docs/security.md`.
- **Next Step**: Phase 1 — Build and verify the isolated Docker Infrastructure Lab (Django + PostgreSQL + Nginx + health checks + fault injection scripts).

## Phase 1: Infrastructure Lab (Completed & Verified)
- **Implemented**:
  - `lab/docker-compose.yml`: Isolated `opspilot-lab` project with `lab_postgres` (`postgres:16-alpine`), `django_app` (Python 3.11 + Django 5.1.4 + Gunicorn + `psycopg2-binary` + `prometheus-client`), and `nginx` (`nginx:1.27-alpine` on `127.0.0.1:8080`).
  - `lab/sample_django_app/`: `/`, `/health/`, `/api/status/`, `/metrics/` endpoints with real PostgreSQL `SELECT 1` verification and safe `/tmp/opspilot_fault_mode` fault-injection support.
  - `lab/nginx/nginx.conf`: Reverse proxy using Docker DNS (`127.0.0.11`) so upstream restarts resolve cleanly and stopped upstream produces `502 Bad Gateway`.
  - `scripts/lab.ps1` & `scripts/lab.sh`: Safe start, stop, status, fault simulation (`fault-django-stop`, `fault-500`, `fault-502`, `fault-db-stop`, `fault-high-cpu`, `fault-health`), and `restore` commands.
  - `documents/runbooks/`: Initial operational runbooks (`nginx-502-bad-gateway.md`, `django-db-connection-failure.md`) for Phase 4 RAG.
- **Verified**:
  - Lab containers built and passed Docker healthchecks.
  - `http://127.0.0.1:8080/health/` returned `HTTP 200 {"status": "healthy", "database": "connected"}`.
  - Stopping `django_app` produced `HTTP 502` / upstream error logs in Nginx; restoring returned `HTTP 200`.
- **Known Issues / Notes**:
  - On this Windows host, `curl.exe --noproxy "*"` (and `httpx` with `trust_env=False`) is required for `127.0.0.1` so any system proxy does not intercept local traffic.
  - `DOCKER_BUILDKIT=0` was used for `django_app` build due to BuildKit TLS certificate chain issue against `auth.docker.io`.
- **Next Step**: Phase 2 — FastAPI Backend, PostgreSQL/pgvector control-plane DB, and Official Python MCP Server with read-only & allow-listed tools.
