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

## Quick Start (Current Progress: Phase 0 & Phase 1)

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Start the Phase 1 Infrastructure Lab (Nginx + Django + PostgreSQL):
   ```powershell
   docker compose -p opspilot-lab -f lab/docker-compose.yml up -d --build
   ```
3. Verify the lab is healthy:
   ```powershell
   curl.exe -i http://127.0.0.1:8080/health/
   ```

See [docs/setup.md](docs/setup.md) for full environment setup, Ollama model installation, and troubleshooting.

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Setup & Environment Guide](docs/setup.md)
- [Security & Threat Model](docs/security.md)
- [Development Log](docs/dev-log.md)

## Known Limitations (Current Milestone)

- Phase 0 (environment & architecture) and Phase 1 (Docker infrastructure lab) are being built first. Backend, MCP server, Ollama integration, RAG, LangGraph agents, and Frontend will follow in subsequent tested phases.
