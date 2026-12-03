# OpsPilot — Persistent Project Rules (`AGENTS.md`)

OpsPilot is a local-first, zero-cost Multi-Agent AI SRE & DevOps Engineer built with FastAPI, LangGraph, Ollama, Official Python MCP SDK, PostgreSQL/pgvector, Docker Compose, and Next.js.

## 1. Core Principles (Non-Negotiable)

- **Zero-Cost & Local-First Only**: Use only free, open-source software and local AI inference via Ollama. Never introduce paid OpenAI, Anthropic, cloud AI, or paid monitoring/database dependencies. No external LLM API key may be required at runtime.
- **No Fake Functionality**: Never create fake AI agents, hardcoded root-cause responses, fake Docker container info, fake monitoring metrics, fake tool outputs, or dummy benchmarks. Explicitly distinguish:
  - Actual observations
  - Agent-generated hypotheses
  - Confirmed diagnoses
  - Proposed actions
  - Executed actions
  - Verified outcomes
  - Never report an incident as resolved without a successful post-action health check.
- **Security-First Infrastructure Access**:
  - Read-only inspection is the default.
  - Every infrastructure write operation requires explicit human approval.
  - No unrestricted shell access; never expose the Docker socket directly to the LLM.
  - Use an explicit server-side allow-list of permitted services and actions (`restart_approved_service` only in MVP).
  - Validate every tool argument server-side; use subprocess argument arrays (`shell=False`), never shell-interpolated model-generated commands.
  - Restrict all operations to the dedicated OpsPilot lab (`opspilot-lab` project/network).
  - Set command timeouts and record every tool call and execution result in an audit log.
  - Prevent arbitrary SQL execution, volume deletion, container creation, privileged execution, or destructive DB operations.
  - Bind services to `localhost` during local development; never expose MCP servers publicly; never commit or log secrets.

## 2. Environment & Hardware Profile

Assessed on 2026-12-03:
- **OS**: Windows (10.0.26200), 8 CPU cores
- **RAM**: ~42.7 GB total, ~22.9 GB available
- **GPU**: None detected (CPU inference)
- **Disk**: `D:\` 120.4 GB free
- **Runtimes**: Python 3.11.9, Node.js v22.22.3, Docker 29.6.1, Docker Compose v5.2.0
- **Local LLM**: Ollama (target model: `qwen2.5:3b` ~1.9 GB for fast CPU tool-calling, optional `qwen2.5:7b` ~4.7 GB; embeddings: `nomic-embed-text` ~274 MB). Never download models > 5 GB without explicit user approval.

## 3. Architecture & Technology Stack

- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy, PostgreSQL + pgvector
- **Agentic AI**: LangGraph (primary orchestrator; do not add CrewAI/AutoGen), Ollama, Official Python MCP SDK (`mcp`)
- **RAG**: PostgreSQL + pgvector, local Ollama embeddings (`nomic-embed-text`)
- **Lab & Monitoring**: Docker Compose, Django sample app, PostgreSQL, Nginx, Prometheus, Grafana OSS, Loki
- **Frontend**: Next.js (App Router), React, TypeScript, Tailwind CSS

## 4. Engineering & Workflow Standards

- **Phased Development**: Build one functional phase at a time, test it, fix real errors, and keep documentation synchronized.
- **Code Quality**: Follow PEP 8, strict Python typing, Pydantic schemas, modular single-responsibility functions, explicit error handling, structured logging, and pinned compatible dependency versions.
- **File Safety**: Inspect existing files before overwriting. Never commit `.env` or secrets.
- **Testing**: Separate mocked deterministic CI tests from real local-model evaluations. Do not declare a phase complete until its tests pass.
- **Documentation**: Document all architectural decisions, APIs, MCP tools, security boundaries, and setup steps in `README.md` and `docs/`.
