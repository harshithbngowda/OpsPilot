# LangGraph Workflow & Routing

- **State Schema**: `backend/app/graph/state.py` (`InvestigationState` `TypedDict` with `operator.add` reducers for `timeline`, `observability_findings`, `knowledge_findings`, `retrieved_document_citations`, `tools_used`, `execution_errors`).
- **Conditional Edges**:
  - `route_after_supervisor`: Routes to `"observability"` for live infrastructure/health requests, `"knowledge"` for documentation-only requests, or `"error"` (`composer`) if the local LLM is unreachable.
  - `route_after_observability`: Routes to `"knowledge"` when `"knowledge"` is in `selected_agents`, otherwise directly to `"rca"`.
- **Recursion Cap**: `LANGGRAPH_MAX_STEPS=12` prevents infinite loops.
