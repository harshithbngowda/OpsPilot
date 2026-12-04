# OpsPilot — Local-First Multi-Agent AI SRE & DevOps Engineer

OpsPilot is a **100% local, zero-cost Agentic AI Site Reliability Engineering (SRE)** platform. Instead of a static chatbot or hardcoded scripts, OpsPilot uses specialized AI agents orchestrated by **LangGraph**, local LLMs and embeddings via **Ollama** (`qwen2.5:3b` + `nomic-embed-text`), controlled infrastructure tools via the **Model Context Protocol (MCP)**, **PostgreSQL + pgvector** RAG over operational runbooks, and a **Next.js 15** engineering dashboard to investigate real Docker outages, diagnose root causes with evidence, pause for **human approval**, execute allow-listed recovery actions, and independently verify recovery.

---

## What OpsPilot Does

When an application outage occurs (for example, Nginx returns `502 Bad Gateway` because the Django backend container stopped):

1. **Inspects Live Infrastructure**: An Observability agent calls read-only MCP tools to inspect Docker container states, health checks, logs, and service dependencies inside the isolated `opspilot-lab` environment.
2. **Searches Operational Runbooks (RAG)**: A Knowledge agent embeds the incident query with `nomic-embed-text` and retrieves relevant runbook sections from PostgreSQL (`pgvector`) with grounded source citations—or reports no match instead of fabricating guidance.
3. **Separates Evidence from Hypotheses**: A Root Cause Analysis (RCA) agent explicitly distinguishes **Observations**, **Hypotheses**, **Confirmed Diagnosis**, and **Proposed Action**.
4. **Pauses for Human Approval (HITL)**: Before modifying any container, LangGraph pauses at a durable PostgreSQL `interrupt()` checkpoint and surfaces the proposed action in the **Approval Center**.
5. **Executes Allow-Listed Remediation & Verifies Recovery**: After explicit human approval, OpsPilot re-validates the request against server-side allow-lists, restarts only the permitted service (`django_app`), runs an independent post-action health check, and records a complete audit trail.

---

## What You Can Use OpsPilot For

- **Automated Incident Triage (Zero Cloud Cost)**: Investigate container crashes, HTTP 502/500 errors, and database outages locally without sending logs or telemetry to external LLM APIs.
- **Safe AI Infrastructure Automation**: Demonstrate production-grade guardrails for agentic AI—read-only MCP inspection, `shell=False` subprocess execution, strict container scope isolation, and human-in-the-loop approval gates.
- **Runbook-Grounded Troubleshooting**: Index your team's Markdown/TXT runbooks into `pgvector` so investigations cite real internal procedures.
- **Chaos & Fault-Injection Practice**: Use the built-in Docker Compose lab (`Nginx + Django + PostgreSQL`) and `scripts/lab.ps1` fault-injection script to safely break services, test detection, and verify recovery end to end.

---

## Key Capabilities

- **Multi-Agent Orchestration (LangGraph)**: `Supervisor → Observability → Knowledge → Root Cause Analysis → Remediation → Approval Gate → Controlled Executor → Post-Action Verification → Composer`.
- **Controlled Infrastructure Access (MCP)**: 5 read-only MCP tools over `stdio` (`list_project_services`, `get_container_status`, `get_container_logs`, `get_service_health`, `inspect_service_dependencies`) scoped strictly to `opspilot-lab`.
- **Local RAG Knowledge Base**: Markdown/TXT ingestion with SHA-256 deduplication, 768-d `nomic-embed-text` embeddings, and `pgvector` cosine similarity search with grounded citations.
- **Human-in-the-Loop Remediation**: LangGraph `interrupt()` / `Command(resume=...)` backed by PostgreSQL (`PostgresSaver`), 5-minute approval expiry, SHA-256 payload hash integrity, and `SELECT ... FOR UPDATE` single-use locking.
- **Zero Paid APIs**: Runs 100% locally on CPU/RAM with no OpenAI, Anthropic, or cloud keys.

---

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

---

## Technology Stack

- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL 16 + `pgvector`
- **Agentic AI**: LangGraph (`0.6.11`), `langgraph-checkpoint-postgres`, Ollama (`qwen2.5:3b`, `nomic-embed-text`), Official Python MCP SDK (`mcp==1.12.4`)
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Lucide Icons, Vitest
- **Lab & Testing**: Docker Compose, Django 5.1, Nginx 1.27, Pytest, Playwright

---

## Screenshots

| Overview | AI Investigation (Awaiting Approval) |
| :---: | :---: |
| ![Overview](docs/screenshots/01-overview.png) | ![Investigation](docs/screenshots/06-investigation-awaiting-approval.png) |

| Approval Center (Pending) | Approval Center (Recovered) |
| :---: | :---: |
| ![Approval Pending](docs/screenshots/07-approval-center-pending.png) | ![Recovered](docs/screenshots/08-approval-recovered.png) |

---

## Prerequisites

- **Python**: 3.11+
- **Node.js**: 20+ / 22+ and `npm`
- **Docker**: Docker Desktop with Docker Compose v2+
- **Ollama**: Local runtime (~2.2 GB disk space for `qwen2.5:3b` and `nomic-embed-text`)

---

## Setup & Installation

### 1. Clone the Repository & Configure Environment

```powershell
git clone https://github.com/harshithbngowda/OpsPilot.git
cd OpsPilot
Copy-Item .env.example .env
Copy-Item frontend\.env.example frontend\.env.local
```

> **Note**: `.env` and `frontend/.env.local` are gitignored and contain local-only development defaults (`127.0.0.1`). Never commit secrets or production credentials.

### 2. Create Python Virtual Environment & Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
pip install -r mcp_server\requirements.txt
```

### 3. Install Ollama & Pull Local Models (~2.2 GB total, zero paid APIs)

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

### 4. Start Control-Plane PostgreSQL + pgvector & Run Migrations

```powershell
docker compose -p opspilot-control -f docker-compose.yml up -d
cd backend
..\.venv\Scripts\alembic.exe upgrade head
cd ..
```

### 5. Start the Docker Infrastructure Lab

```powershell
docker compose -p opspilot-lab -f lab/docker-compose.yml up -d --build
```

Verify the sample app is healthy at `http://127.0.0.1:8080/health/`.

### 6. Install Frontend Dependencies

```powershell
cd frontend
npm install
cd ..
```

---

## Running OpsPilot

Open two terminals in the repository root (`OpsPilot`):

**Terminal 1 — FastAPI Backend (`http://127.0.0.1:8000`)**
```powershell
$env:PYTHONPATH="$PWD;$PWD\backend"
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Next.js Dashboard (`http://127.0.0.1:3000`)**
```powershell
cd frontend
npm run dev
```

Make sure Ollama is running (`ollama serve` if not already running in the background), then open **`http://127.0.0.1:3000`** in your browser.

---

## How to Use OpsPilot

### Dashboard Pages

| Page | Route | Purpose |
| :--- | :--- | :--- |
| **Overview** | `/` | Live status across Docker lab containers, control-plane PostgreSQL, Ollama, and recent incidents. |
| **Infrastructure** | `/infrastructure` | Inspect live `opspilot-lab` containers, health states, and container logs. |
| **Knowledge Base** | `/knowledge` | Ingest and semantically search operational runbooks using `nomic-embed-text` + `pgvector`. |
| **AI Investigation** | `/investigations` | Submit an incident prompt and watch the LangGraph agents inspect Docker, cite runbooks, and diagnose root cause. |
| **Approval Center** | `/approvals` | Review paused remediation requests and **Approve** or **Reject** proposed actions. |
| **Incident History** | `/history` | Review past investigations, MCP tool audit logs, approval decisions, and verified outcomes. |
| **Settings** | `/settings` | View active local Ollama models, timeouts, and security/allow-list configuration. |

### End-to-End Outage & Recovery Walkthrough

1. **Simulate a real 502 outage** (stops `django_app` while Nginx remains up):
   ```powershell
   .\scripts\lab.ps1 -Action fault-502
   ```
   Confirm `http://127.0.0.1:8080/health/` returns `502 Bad Gateway`.
2. **Investigate**: Open `http://127.0.0.1:3000/investigations` and submit:
   `"My Django application is returning 502. Investigate and propose a fix."`
3. **Approve Remediation**: Open `/approvals`, review the evidence and proposed `restart_approved_service` action on `django_app`, and click **Approve**.
4. **Verify Recovery**: OpsPilot restarts `django_app`, runs an independent health check, and marks the incident `resolved` (`http://127.0.0.1:8080/health/` returns HTTP `200`).
5. **Other Fault Scenarios** (see `scripts/lab.ps1`):
   - `.\scripts\lab.ps1 -Action fault-db-stop` — stops lab PostgreSQL
   - `.\scripts\lab.ps1 -Action fault-500` — injects application 500 errors
   - `.\scripts\lab.ps1 -Action fault-health` — triggers failing health check
   - `.\scripts\lab.ps1 -Action restore` — restores all lab services to healthy

See [docs/demo-guide.md](docs/demo-guide.md) for the complete 3–5 minute walkthrough.

---

## Security & Safety Design

- **No Unrestricted Shell**: Agents and MCP tools never expose `bash`, `sh`, `powershell`, or arbitrary command execution. All subprocess calls use `shell=False` with validated argument arrays and timeouts.
- **Strict Scope Isolation**: Inspection and remediation are locked to the `opspilot-lab` Docker Compose project.
- **Server-Side Allow-List & Approval Integrity**: Only `restart_approved_service` on `django_app` is permitted in MVP. Approvals require valid, unexpired single-use database tokens with SHA-256 payload verification.
- **Localhost Binding**: All services bind to `127.0.0.1` by default. See [SECURITY.md](SECURITY.md) and [docs/security.md](docs/security.md) for the full threat model.

---

## Running the Complete Test Suite

- **Backend Deterministic & PostgreSQL Suite (57 tests)**:
  ```powershell
  $env:PYTHONPATH="$PWD;$PWD\backend"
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

---

## Documentation

- [Architecture Overview](docs/architecture.md) | [Multi-Agent Architecture](docs/multi-agent-architecture.md) | [LangGraph Workflow](docs/langgraph-workflow.md)
- [API Documentation](docs/api.md) | [MCP Design](docs/mcp-design.md) | [RAG Design](docs/rag-design.md)
- [Human Approval](docs/human-approval.md) | [Action Execution Security](docs/action-execution-security.md) | [Post-Action Verification](docs/post-action-verification.md)
- [Frontend Architecture](docs/frontend-architecture.md) | [Frontend Setup](docs/frontend-setup.md) | [UI Components](docs/ui-components.md)
- [Security & Threat Model](docs/security.md) | [Performance Review](docs/performance-review.md) | [Demo Guide](docs/demo-guide.md) | [Development Log](docs/dev-log.md)

---

## Known Limitations

- **Single-User Local Prototype**: Services bind to `127.0.0.1` without OAuth/OIDC or multi-user RBAC. Do not expose publicly without adding authentication, RBAC, and TLS.
- **CPU Inference Latency**: On CPU-only hardware, multi-agent `qwen2.5:3b` investigations take ~53–206 seconds; `nomic-embed-text` embeddings take <1.5 seconds.
- **MVP Remediation Scope**: Only `restart_approved_service` on `django_app` (`opspilot-lab-django`) is permitted.
- **Supported Document Formats**: `.md` and `.txt` (PDF ingestion is not yet enabled).
