# Agent Responsibilities

| Agent | File | Tools / Access | Output |
| :--- | :--- | :--- | :--- |
| **Supervisor** | `backend/app/agents/supervisor.py` | Ollama structured JSON (`SupervisorPlan`) | `incident_type`, `investigation_plan`, `selected_agents` |
| **Observability** | `backend/app/agents/observability.py` | 5 read-only MCP tools (`opspilot-lab` only) | `observability_findings`, `services_inspected` |
| **Knowledge** | `backend/app/agents/knowledge.py` | `search_knowledge` (`pgvector` + `nomic-embed-text`) | `knowledge_findings`, `retrieved_document_citations` |
| **Root Cause Analysis** | `backend/app/agents/rca.py` | None (pure evidence correlation) | `confirmed_observations`, `root_cause_hypotheses`, `confidence_level`, `recommended_actions` |
| **Composer** | `backend/app/agents/composer.py` | Deterministic Python | `final_report` |
