# OpsPilot Architecture

## High-Level Component Architecture

```mermaid
flowchart TB
    subgraph Client
        UI[Next.js Web UI<br/>localhost:3000]
    end

    subgraph ControlPlane[OpsPilot Control Plane - localhost:8000]
        API[FastAPI REST & Streaming API]
        LG[LangGraph Stateful Orchestrator]
        DB[(PostgreSQL + pgvector<br/>Incidents, Approvals, Audit, Embeddings)]
    end

    subgraph LocalAI[Local AI Runtime - localhost:11434]
        OLLAMA[Ollama<br/>qwen2.5:3b + nomic-embed-text]
    end

    subgraph ToolPlane[Controlled Tool Plane]
        MCP[Official Python MCP Server<br/>Allow-Listed Docker & Health Tools]
    end

    subgraph Lab[Isolated Docker Lab - opspilot-lab]
        NGINX[Nginx Reverse Proxy :8080]
        DJANGO[Sample Django App :8001]
        LABDB[(Sample PostgreSQL)]
        PROM[Prometheus :9090]
    end

    UI <-->|HTTP/JSON| API
    API <--> LG
    LG <--> DB
    LG <--> OLLAMA
    LG <-->|MCP Protocol| MCP
    MCP -->|Inspect & Allow-Listed Restart| NGINX
    MCP -->|Inspect & Allow-Listed Restart| DJANGO
    MCP -->|Inspect Read-Only| LABDB
    MCP -->|PromQL Read-Only| PROM
    NGINX --> DJANGO
    DJANGO --> LABDB
```

## Multi-Agent Workflow (LangGraph)

```mermaid
flowchart TD
    START([User Incident Request]) --> SUP[Supervisor Agent]
    SUP -->|Plan & Classify| OBS[Observability Agent]
    OBS -->|Logs, Status, Health, Metrics| KNOW[Knowledge Agent]
    KNOW -->|Runbooks & Past Incidents via RAG| RCA[Root Cause Analysis Agent]
    RCA -->|Insufficient Evidence| SUP
    RCA -->|Evidence-Backed Diagnosis| REM[Remediation Agent]
    REM -->|Propose Allow-Listed Action| GATE{Human Approval Checkpoint}
    GATE -->|Rejected| REPORT[Persist Findings & Report]
    GATE -->|Approved| EXEC[Validated MCP Execution]
    EXEC --> VERIFY{Post-Action Health Check}
    VERIFY -->|Failed| SUP
    VERIFY -->|Passed| REPORT
    REPORT --> END([Incident Resolved / Closed])
```

## Design Decisions

1. **LangGraph as Sole Orchestrator**: Provides typed shared state, conditional routing, and built-in checkpointing for human-in-the-loop `interrupt()`/`resume` without redundant multi-agent frameworks.
2. **Separate Lab Compose Project (`opspilot-lab`)**: Isolates the target infrastructure from OpsPilot's own control-plane database so fault injection (stopping Django, breaking DB connectivity, etc.) never corrupts OpsPilot's incident state or RAG store.
3. **Separate MCP Server**: Decouples infrastructure tool validation from the LLM and backend, ensuring write operations are independently verified against an allow-list and backend-issued approval records.
