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

## Phase 2: FastAPI Backend, PostgreSQL/pgvector & MCP Server (Completed & Verified)
- **Git Checkpoint**: Initialized Git and committed Phase 0–1 as `f7f775a` (`"Complete environment setup and Docker infrastructure lab"`).
- **Implemented**:
  - `docker-compose.yml`: Dedicated `opspilot_postgres` (`pgvector/pgvector:pg16`) on `127.0.0.1:5432` with persistent volume `opspilot_pgdata`, completely separate from `opspilot-lab`.
  - `backend/`: Modular FastAPI app (`app/main.py`, `app/core/config.py`, `app/core/database.py`, `app/core/logging.py`), SQLAlchemy models (`incidents`, `tool_executions`, `documents`, `document_chunks`), Alembic migration `0001_initial_schema` enabling `vector`, Pydantic v2 schemas, API v1 endpoints (`/api/v1/health`, `/infrastructure/services/*`, `/incidents/*`, `/tools/*`), and `MCPClientAdapter` (`app/mcp/client.py`).
  - `mcp_server/`: Official Python MCP SDK server (`server.py`, `security.py`, `config.py`, `tools/docker_tools.py`) over `stdio` exposing 5 read-only tools (`list_project_services`, `get_container_status`, `get_container_logs`, `get_service_health`, `inspect_service_dependencies`) with strict `opspilot-lab` allow-listing, `shell=False` argument arrays, and bounded log tails.
  - Documentation: Added `docs/api.md` and `docs/mcp-design.md`; updated `README.md` and `docs/dev-log.md`.
- **Tests & Verification**:
  - Alembic migration `0001_initial_schema` applied cleanly; `pgvector 0.8.7` verified via `<=>` cosine distance query.
  - `pytest` (`mcp_server/tests` + `backend/tests`): **30 passed** (security unit tests, mocked API unit tests, real `stdio` MCP discovery & Docker inspection tests, real PostgreSQL/pgvector tests, and real FastAPI -> MCP -> Docker integration tests).
- **Next Step**: Phase 3 — Ollama Local AI Integration (`qwen2.5:3b` + structured outputs + tool calling).

## Phase 3: Ollama Local AI Integration & MCP Tool Calling (Completed & Verified)
- **Ollama Setup**:
  - Installed Ollama v0.40.19 locally via `winget` (`127.0.0.1:11434`, zero external APIs/keys).
  - Pulled `qwen2.5:3b` (`1.9 GB`, CPU inference).
- **Implemented**:
  - `backend/app/services/ollama_client.py`: Async local Ollama REST client (`/api/tags`, `/api/chat`) with `trust_env=False`, configurable `num_ctx=4096` / `num_predict=512`, `OLLAMA_TIMEOUT_SECONDS=240`, and explicit error classes (`OllamaUnavailableError`, `OllamaModelNotFoundError`, `OllamaResponseError`).
  - `backend/app/schemas/assistant.py`: `InvestigateRequest`, `IncidentAssessment`, `InvestigateResponse`, `ToolCallTrace`, `LLMStatusResponse`.
  - `backend/app/services/investigation_service.py`: Bounded read-only MCP tool-calling loop (max 5 calls, deduplication, unknown-tool rejection, `1200`-char output truncation, `<tool_output untrusted_data="true">` prompt-injection wrapping, compact evidence digest for structured JSON generation, and grounded `tools_used`).
  - `backend/app/api/v1/assistant.py` & `llm.py`: `POST /api/v1/assistant/investigate` and `GET /api/v1/llm/status`.
- **Tests & Real-Model Verification**:
  - Mocked deterministic unit tests (`backend/tests/test_ollama_unit.py`): **7 passed**.
  - Real local-model test (`backend/tests/test_ollama_integration.py`): **1 passed** against live `qwen2.5:3b` + MCP + Docker lab.
  - End-to-end live scenarios:
    - **Healthy Lab**: `qwen2.5:3b` invoked `list_project_services` + `get_container_status("django_app")` and reported `django_app` healthy (`confidence_level: high`).
    - **Real 502 Bad Gateway (`django_app` stopped)**: `qwen2.5:3b` invoked `get_service_health("django_app")` (HTTP 502), `get_service_health("nginx")` (HTTP 200), `get_container_logs("django_app")`, and `inspect_service_dependencies("django_app")` (`lab_postgres` healthy), accurately identifying that `django_app` was stopped while `nginx` and `lab_postgres` were healthy.
- **Known Limitations**:
  - CPU-only inference with `qwen2.5:3b` takes ~30–180 seconds per investigation depending on the number of tool calls.
- **Next Step**: Phase 4 — RAG Knowledge System (document upload, chunking, local `nomic-embed-text` embeddings, pgvector retrieval, Knowledge Agent).

## Phase 4: RAG Knowledge System & Local Embeddings (Completed & Verified)
- **Embedding Model**: Pulled `nomic-embed-text` (`274 MB`) in local Ollama; verified exact `768`-dimensional output matching `document_chunks.embedding` (`Vector(768)`).
- **Database Migration**: Applied additive Alembic `0002_document_rag_columns` (`content_hash`, `source_reference` on `documents`).
- **Implemented**:
  - `backend/app/rag/`: `embeddings.py` (768-d validation), `chunking.py` (heading-aware overlapping chunks), `ingestion.py` (idempotent SHA-256 deduplication, atomic re-index, path-traversal/size/extension validation), `retrieval.py` (pgvector cosine similarity search).
  - `backend/app/api/v1/documents.py` & `knowledge.py`: Upload, paginated list, detail, re-index, delete, and semantic search endpoints.
  - `backend/app/services/investigation_service.py`: Added read-only `search_runbooks` tool, audit logging to `tool_executions`, `<tool_output untrusted_data="true">` wrapping, and deterministic `citations` grounding.
  - `documents/runbooks/`: Added `django-startup-failures.md` and `docker-container-healthchecks.md` (4 runbooks total, 15 chunks indexed).
- **Tests & Live Verification**:
  - Mocked RAG unit tests (`backend/tests/test_rag_unit.py`): **6 passed**.
  - Live RAG + `nomic-embed-text` + `qwen2.5:3b` integration (`backend/tests/test_rag_integration.py`): **2 passed** (768-d embedding check, 4-runbook ingestion, semantic search evaluation, no-match Istio query returning `0` hits, and end-to-end `qwen2.5:3b` + MCP + `search_runbooks` investigation with citations).
- **Next Step**: Phase 5 — LangGraph Multi-Agent Orchestrator (Supervisor, Observability, Knowledge, Root Cause Analysis, Remediation, persistent checkpointing).

## Phase 5: LangGraph Multi-Agent Orchestration (Completed & Verified)
- **Implemented**:
  - `backend/app/graph/state.py`, `checkpointer.py`, `workflow.py`, `orchestrator.py`: Typed `InvestigationState` with reducers, conditional routing (`route_after_supervisor`, `route_after_observability`), and `AsyncPostgresSaver` persistence with strict `JsonPlusSerializer(pickle_fallback=False)`.
  - `backend/app/agents/`: `supervisor.py` (classification & routing), `observability.py` (5 read-only MCP tools), `knowledge.py` (`pgvector` + `nomic-embed-text`, similarity threshold `0.65`), `rca.py` (structured evidence correlation), `composer.py` (deterministic final report).
  - `backend/alembic/versions/0003_incident_thread_id.py`: Added `thread_id` column to `incidents`.
  - `backend/app/api/v1/assistant.py`: Integrated `MultiAgentOrchestrator` into `POST /api/v1/assistant/investigate` and added `GET /api/v1/assistant/investigations/{incident_id}` and `/state`.
- **Tests & Live Scenarios**:
  - Deterministic & PostgreSQL checkpointer suite (`pytest -m "not ollama_live"`): **49 passed** (including `test_langgraph_unit.py` and `test_langgraph_postgres_checkpoint.py`).
  - Live 5-scenario evaluation (`qwen2.5:3b` + `nomic-embed-text` + MCP + Docker lab):
    - Scenario A (Healthy): `123.78s` (`supervisor -> observability -> rca -> composer`)
    - Scenario B (Nginx 502): `206.47s` (`supervisor -> observability -> knowledge -> rca -> composer`, cited `nginx-502-bad-gateway.md`)
    - Scenario C (DB Stop): `173.94s` (detected `HTTP 503`, cited `django-db-connection-failure.md`)
    - Scenario D (Doc Only): `55.82s` (`supervisor -> knowledge -> rca -> composer`, skipped Observability)
    - Scenario E (No Match): `53.36s` (`citations: []`, zero fabricated sources)
- **Next Step**: Phase 6 — Human-Approved Remediation (approval checkpoint, allow-listed `restart_approved_service`, audit log, post-action verification).

## Phase 6: Human-Approved Remediation & Post-Action Verification (Completed & Verified)
- **Database Migration**: Applied Alembic `0004_remediation_approvals` creating `remediation_approvals` and append-only `remediation_audit_logs`.
- **Implemented**:
  - `backend/app/services/approval_service.py`: Cryptographic `action_id`, SHA-256 `approval_payload_hash`, 5-minute expiry, strict `django_app`/`opspilot-lab` allow-list, PostgreSQL `FOR UPDATE` row-locked atomic decision claiming.
  - `backend/app/services/remediation_executor.py`: Controlled `restart_approved_service` executor using `subprocess.run(..., shell=False)` with Docker label verification (`com.docker.compose.project=opspilot-lab`, `com.docker.compose.service=django_app`).
  - `backend/app/services/verification_service.py`: Independent post-action MCP health verification (`django_app`, `lab_postgres`, `nginx`) classifying outcomes into `RECOVERED`, `PARTIALLY_RECOVERED`, `NOT_RECOVERED`, `VERIFICATION_FAILED`.
  - `backend/app/agents/remediation.py`, `workflow.py`, `orchestrator.py`: LangGraph `interrupt()` / `Command(resume=...)` human-in-the-loop workflow persisted in `AsyncPostgresSaver`.
  - `backend/app/api/v1/approvals.py`: `/api/v1/assistant/approvals/{pending,{id},{id}/approve,{id}/reject}`.
- **Tests & Live Verification**:
  - Deterministic & DB suite (`pytest -m "not ollama_live"`): **57 passed** (including all Phase 6 Scenarios B–I: reject, expire, replay, tamper, unauthorized service, verification failure, backend restart, concurrent approval).
  - Live Scenario A (`test_remediation_live.py`): **1 passed** (`258.06s`) — injected real 502, paused at `interrupt()`, confirmed no premature restart, approved via API, restarted `django_app`, verified `RECOVERED` (`HTTP 200`).
- **Next Step**: Phase 7 — Next.js Engineering Dashboard.

## Phase 7: Next.js Engineering Dashboard (Completed & Verified)
- **Backend Enhancements**:
  - Added `POST /api/v1/assistant/investigations/start` (`202 Accepted` background execution persisted to PostgreSQL for long-running CPU investigations) and `GET /api/v1/assistant/approvals` (all statuses).
- **Frontend (`frontend/`)**:
  - Built Next.js 15 (App Router) + React 19 + TypeScript + Tailwind CSS dark SRE dashboard (`AppShell`, `StatusBadge`, centralized `src/lib/api.ts` & `src/lib/types.ts`).
  - Implemented all 7 pages: Overview (`/`), AI Investigation (`/investigations`), Approval Center (`/approvals` with confirmation modal), Infrastructure (`/infrastructure` read-only), Knowledge Base (`/knowledge`), Incident History (`/history`), Settings (`/settings`).
- **Tests & Build**:
  - `npm run typecheck`: 0 errors.
  - `npm run test` (Vitest + React Testing Library): **4 passed** across 3 test files.
  - `npm run build`: Next.js production build & ESLint passed for all 7 routes.
  - Live probe: Next.js (`127.0.0.1:3000`) served all 7 routes with `HTTP 200` alongside live FastAPI (`127.0.0.1:8000`).
- **Next Step**: Phase 8 — Final Integration, Security Audit & Polish.

## Phase 8: Final Integration, Security Audit & Release Preparation (Completed & Verified)
- **Bug Fix Discovered in Live Browser E2E**:
  - Replaced `AsyncPostgresSaver` with `AsyncThreadSafePostgresSaver` (`backend/app/graph/checkpointer.py`) wrapping `PostgresSaver` via `asyncio.to_thread` + `threading.Lock`, resolving a Windows `uvicorn` `ProactorEventLoop` vs `psycopg` async conflict.
- **Performance Optimization**:
  - Trimmed RCA context (`1400` chars observability, `1000` chars knowledge) and preserved structured observability fields while bounding logs to 15 lines.
- **Real Browser Playwright E2E (`tests/e2e/test_browser_e2e.py`)**:
  - Verified all 7 frontend routes at desktop (`1440x900`) and tablet (`768x900`) viewports, capturing 11 screenshots in `docs/screenshots/`.
  - Executed live Scenario A in Edge: `fault-502` → `/investigations` → polling → browser refresh → `/approvals` → `Approve & Execute` → `EXECUTED` + `RECOVERED` → `/history` (`resolved`) → Scenario F (`backend offline` error banner).
- **Automated Test Suite**:
  - Backend deterministic & PostgreSQL suite (`pytest -m "not ollama_live"`): **57 passed**.
  - Frontend `tsc --noEmit` + `vitest run` (**4 passed**) + `next build` (ESLint + production build passed).
- **Documentation**: Added `docs/performance-review.md`, `docs/demo-guide.md`, and polished `README.md` + `docs/security.md`.
