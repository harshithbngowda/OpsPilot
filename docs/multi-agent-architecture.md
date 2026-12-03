# Multi-Agent Architecture

OpsPilot uses **LangGraph** (`StateGraph`) to coordinate four specialized AI agents and a deterministic report composer over a shared, PostgreSQL-checkpointed `InvestigationState`.

```mermaid
flowchart TD
    START([START]) --> SUP[Supervisor Agent]
    SUP -->|infrastructure_incident / health_check| OBS[Observability Agent<br/>5 Read-Only MCP Tools]
    SUP -->|documentation_query| KNOW[Knowledge Agent<br/>pgvector + nomic-embed-text]
    SUP -->|error| COMP[Final Response Composer]
    OBS -->|knowledge selected| KNOW
    OBS -->|knowledge skipped| RCA[Root Cause Analysis Agent]
    KNOW --> RCA
    RCA --> COMP
    COMP --> END([END])
```

## Why Multi-Agent?
- **Separation of concerns**: Observability only touches live Docker/HTTP tools; Knowledge only searches `pgvector`; RCA only correlates evidence.
- **CPU-safe sequential execution**: Specialists run sequentially with bounded tool calls (`max=3`) and bounded context so `qwen2.5:3b` remains reliable on CPU.
