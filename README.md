# OpsPilot — Local-First Multi-Agent AI SRE & DevOps Engineer

OpsPilot is a local-first, zero-cost **Agentic AI Site Reliability Engineering (SRE)** platform. Instead of a static chatbot or hardcoded scripts, OpsPilot uses specialized AI agents orchestrated by **LangGraph**, local LLMs via **Ollama**, controlled infrastructure tools via the **Model Context Protocol (MCP)**, and **PostgreSQL + pgvector** RAG over operational runbooks to investigate real Docker-based incidents, diagnose root causes with evidence, propose allow-listed remediations, pause for **human approval**, execute approved actions, and verify recovery.

## Why OpsPilot is Agentic AI

- **Evidence-driven investigation**: The Supervisor Agent plans an investigation and dynamically routes between Observability, Knowledge, and Root Cause Analysis agents based on collected evidence.
- **Controlled tool use via MCP**: Agents inspect real Docker containers, logs, health endpoints, and Prometheus metrics through a separate MCP server — never via unrestricted shell access.
- **Human-in-the-loop safety**: Remediation proposals pause at a persistent LangGraph checkpoint until a human approves or rejects them.
- **Closed-loop verification**: OpsPilot never marks an incident resolved without running and passing a post-action health check.

## System Architecture

```mermaid
flowchart LR
    U[SRE / User] --> FE[Next.js Dashboard]
    FE --> API[FastAPI Backend]
    API --> LG[LangGraph Multi-Agent Orchestrator]
    LG <--> OL[Ollama Local LLM & Embeddings]
    LG <--> RAG[(PostgreSQL + pgvector)]
    LG <--> MCP[Python MCP Server]
    MCP -->|Read-Only & Allow-Listed Writes| LAB[OpsPilot Docker Lab: Nginx + Django + Postgres]
    MCP -->|Metrics| PROM[Prometheus]
```

## Technology Stack

- **Backend**: Python 3.11, FastAPI, Pydantic, SQLAlchemy, PostgreSQL + pgvector
- **Agentic AI**: LangGraph, Ollama (`qwen2.5:3b` / `qwen2.5:7b`), Official Python MCP SDK
- **RAG**: PostgreSQL + pgvector, local embeddings (`nomic-embed-text`)
- **Infrastructure Lab**: Docker Compose, Nginx, Django sample app, PostgreSQL, Prometheus, Grafana OSS, Loki
- **Frontend**: Next.js, React, TypeScript, Tailwind CSS
- **Testing**: Pytest, API integration tests, MCP tests, frontend tests

## Prerequisites

- **OS**: Windows 10/11 (Docker Desktop / WSL2) or Ubuntu/Linux
- **Docker** & **Docker Compose**
- **Python 3.11+**
- **Node.js 20+**
- **Ollama** (for local LLM & embedding inference, zero paid APIs)

## Quick Start (Current Progress: Phases 0–4)

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Install Ollama and pull the local models (`~2.2 GB` total, zero paid APIs):
   ```powershell
   winget install Ollama.Ollama
   ollama pull qwen2.5:3b
   ollama pull nomic-embed-text
   ```
3. Start the OpsPilot Control-Plane Database (`PostgreSQL + pgvector`):
   ```powershell
   docker compose -p opspilot-control -f docker-compose.yml up -d
   ```
4. Run Alembic migrations:
   ```powershell
   cd backend
   ..\.venv\Scripts\alembic.exe upgrade head
   cd ..
   ```
5. Start the Phase 1 Infrastructure Lab (Nginx + Django + PostgreSQL):
   ```powershell
   docker compose -p opspilot-lab -f lab/docker-compose.yml up -d --build
   ```
6. Start the FastAPI Backend (`127.0.0.1:8000`):
   ```powershell
   $env:PYTHONPATH="d:\OpsPilot;d:\OpsPilot\backend"
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
7. Start the Next.js Engineering Dashboard (`127.0.0.1:3000`):
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
8. Open `http://127.0.0.1:3000` in your browser, or verify backend health via CLI:
   ```powershell
   curl.exe --noproxy "*" http://127.0.0.1:8000/api/v1/health
   curl.exe --noproxy "*" http://127.0.0.1:8000/api/v1/llm/status
   curl.exe --noproxy "*" -X POST http://127.0.0.1:8000/api/v1/assistant/investigate -H "Content-Type: application/json" -d "{\"question\": \"Why is my Django application returning 502?\"}"
   ```

See [docs/setup.md](docs/setup.md) for full environment setup and troubleshooting.

## Documentation

- [Architecture Overview](docs/architecture.md)
- [API Documentation](docs/api.md)
- [MCP Server Design](docs/mcp-design.md)
- [Ollama Integration](docs/ollama-integration.md)
- [LLM Tool Calling](docs/llm-tool-calling.md)
- [RAG Design](docs/rag-design.md)
- [Document Ingestion](docs/document-ingestion.md)
- [Retrieval Evaluation](docs/retrieval-evaluation.md)
- [Multi-Agent Architecture](docs/multi-agent-architecture.md)
- [LangGraph Workflow](docs/langgraph-workflow.md)
- [Agent Responsibilities](docs/agent-responsibilities.md)
- [Graph Persistence](docs/graph-persistence.md)
- [Agent Evaluation](docs/agent-evaluation.md)
- [Remediation Architecture](docs/remediation-architecture.md)
- [Human Approval Lifecycle](docs/human-approval.md)
- [Action Execution Security](docs/action-execution-security.md)
- [Post-Action Verification](docs/post-action-verification.md)
- [Remediation Testing Matrix](docs/remediation-testing.md)
- [Frontend Architecture](docs/frontend-architecture.md)
- [Frontend Setup](docs/frontend-setup.md)
- [UI Components](docs/ui-components.md)
- [Setup & Environment Guide](docs/setup.md)
- [Security & Threat Model](docs/security.md)
- [Development Log](docs/dev-log.md)

## Known Limitations (Current Milestone)

- Phases 0–7 are complete (Docker lab, PostgreSQL/pgvector, FastAPI backend, read-only MCP server, Ollama `qwen2.5:3b` + `nomic-embed-text` RAG, LangGraph multi-agent orchestration, human-approved remediation, and Next.js dashboard). Phase 8 (final end-to-end integration, security audit, and repository polish) is next.
- Local APIs bind to `127.0.0.1` as a single-user prototype without OAuth/RBAC; production deployment requires authentication and authorization before exposing approval endpoints.
