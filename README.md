# OpsPilot — Local-First Multi-Agent AI SRE & DevOps Engineer

OpsPilot is a **100% local, zero-cost Agentic AI Site Reliability Engineering (SRE)** platform. Instead of a static chatbot or hardcoded scripts, OpsPilot uses specialized AI agents orchestrated by **LangGraph**, local LLMs and embeddings via **Ollama** (`qwen2.5:3b` + `nomic-embed-text`), controlled infrastructure tools via the **Model Context Protocol (MCP)**, **PostgreSQL + pgvector** RAG over operational runbooks, and a **Next.js 15** engineering dashboard to investigate real Docker outages, diagnose root causes with evidence, pause for **human approval**, execute allow-listed recovery actions, and independently verify recovery.

## Key Capabilities

- **Multi-Agent Orchestration (LangGraph)**: `Supervisor → Observability → Knowledge → Root Cause Analysis → Remediation → Approval Gate → Controlled Executor → Post-Action Verification → Composer`.
- **Controlled Infrastructure Access (MCP)**: 5 read-only MCP tools over `stdio` (`list_project_services`, `get_container_status`, `get_container_logs`, `get_service_health`, `inspect_service_dependencies`) scoped strictly to `opspilot-lab`.
- **Local RAG Knowledge Base**: Markdown/TXT ingestion with SHA-256 deduplication, 768-d `nomic-embed-text` embeddings, and `pgvector` cosine similarity search with grounded citations.
- **Human-in-the-Loop Remediation**: LangGraph `interrupt()` / `Command(resume=...)` backed by PostgreSQL (`PostgresSaver`), 5-minute approval expiry, SHA-256 payload hash integrity, and `SELECT ... FOR UPDATE` single-use locking.
- **Zero Paid APIs**: Runs 100% locally on CPU/RAM with no OpenAI, Anthropic, or cloud keys.

## System Architecture

```mermaid
flowchart LR
    U[SRE / Operator] --> FE[Next.js 15 Dashboard<br/>127.0.0.1:3000]
    FE <-->|REST + Polling| API[FastAPI Backend<br/>127.0.0.1:8000]
    API <--> LG[LangGraph Multi-Agent Orchestrator]
    LG <--> OL[Ollama Local AI<br/>qwen2.5:3b + nomic-embed-text]
    LG <--> PG[(PostgreSQL + pgvector<br/>Incidents, Approvals, Checkpoints, RAG)]
    LG <-->|stdio| MCP[Python MCP Server]
    MCP -->|Read-Only Inspection| LAB[OpsPilot Docker Lab<br/>Nginx :8080 + Django :8001 + Postgres]
    API -->|Approved Restart Only| LAB
```

## Technology Stack

- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL 16 + `pgvector`
- **Agentic AI**: LangGraph (`0.6.11`), `langgraph-checkpoint-postgres`, Ollama (`qwen2.5:3b`, `nomic-embed-text`), Official Python MCP SDK (`mcp==1.12.4`)
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Lucide Icons, Vitest
- **Lab & Testing**: Docker Compose, Django 5.1, Nginx 1.27, Pytest, Playwright

## Screenshots

| Overview | AI Investigation (Awaiting Approval) |
| :---: | :---: |
| ![Overview](docs/screenshots/01-overview.png) | ![Investigation](docs/screenshots/06-investigation-awaiting-approval.png) |

| Approval Center (Pending) | Approval Center (Recovered) |
| :---: | :---: |
| ![Approval Pending](docs/screenshots/07-approval-center-pending.png) | ![Recovered](docs/screenshots/08-approval-recovered.png) |

## Quick Start

1. **Configure Environment**:
   ```powershell
   Copy-Item .env.example .env
   Copy-Item frontend\.env.example frontend\.env.local
   ```
2. **Install Ollama & Pull Local Models** (`~2.2 GB` total, zero paid APIs):
   ```powershell
   winget install Ollama.Ollama
   ollama pull qwen2.5:3b
   ollama pull nomic-embed-text
   ```
3. **Start Control-Plane PostgreSQL + pgvector & Run Migrations**:
   ```powershell
   docker compose -p opspilot-control -f docker-compose.yml up -d
   cd backend
   ..\.venv\Scripts\alembic.exe upgrade head
   cd ..
   ```
4. **Start the Docker Infrastructure Lab**:
   ```powershell
   docker compose -p opspilot-lab -f lab/docker-compose.yml up -d --build
   ```
5. **Start FastAPI Backend (`127.0.0.1:8000`) & Next.js Dashboard (`127.0.0.1:3000`)**:
   ```powershell
   $env:PYTHONPATH="d:\OpsPilot;d:\OpsPilot\backend"
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

See [docs/demo-guide.md](docs/demo-guide.md) for the complete 3–5 minute incident recovery walkthrough.

## Running the Complete Test Suite

- **Backend Deterministic & PostgreSQL Suite (57 tests)**:
  ```powershell
  $env:PYTHONPATH="d:\OpsPilot;d:\OpsPilot\backend"
  .\.venv\Scripts\pytest.exe -v -c backend\pytest.ini -m "not ollama_live" mcp_server\tests backend\tests
  ```
- **Live Local-Model Integration Tests** (requires running Ollama + `qwen2.5:3b` + `nomic-embed-text` + Docker lab):
  ```powershell
  .\.venv\Scripts\pytest.exe -v -c backend\pytest.ini -m "ollama_live" backend\tests
  ```
- **Frontend Typecheck, Unit Tests & Production Build**:
  ```powershell
  cd frontend
  npm run typecheck
  npm run test
  npm run build
  ```
- **Browser End-to-End Test (Playwright)**:
  ```powershell
  .\.venv\Scripts\python.exe tests\e2e\test_browser_e2e.py
  ```

## Documentation

- [Architecture Overview](docs/architecture.md) | [Multi-Agent Architecture](docs/multi-agent-architecture.md) | [LangGraph Workflow](docs/langgraph-workflow.md)
- [API Documentation](docs/api.md) | [MCP Design](docs/mcp-design.md) | [RAG Design](docs/rag-design.md)
- [Human Approval](docs/human-approval.md) | [Action Execution Security](docs/action-execution-security.md) | [Post-Action Verification](docs/post-action-verification.md)
- [Frontend Architecture](docs/frontend-architecture.md) | [Frontend Setup](docs/frontend-setup.md) | [UI Components](docs/ui-components.md)
- [Security & Threat Model](docs/security.md) | [Performance Review](docs/performance-review.md) | [Demo Guide](docs/demo-guide.md) | [Development Log](docs/dev-log.md)

## Known Limitations & Security Boundaries

- **Single-User Local Prototype**: Services bind to `127.0.0.1` without OAuth/OIDC or multi-user RBAC. Do not expose publicly without adding authentication, RBAC, and TLS.
- **CPU Inference Latency**: On CPU-only hardware, multi-agent `qwen2.5:3b` investigations take ~53–206 seconds; `nomic-embed-text` embeddings take <1.5 seconds.
- **MVP Remediation Scope**: Only `restart_approved_service` on `django_app` (`opspilot-lab-django`) is permitted.
- **Supported Document Formats**: `.md` and `.txt` (PDF ingestion is not yet enabled).
