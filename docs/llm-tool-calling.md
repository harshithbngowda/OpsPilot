# LLM Tool Calling & Structured Outputs

## Request Flow

```
User Question
  → FastAPI (POST /api/v1/assistant/investigate)
    → Discover approved read-only tools from MCP Server (stdio)
    → Ollama /api/chat (qwen2.5:3b + tool schemas)
      → Model selects tool(s), e.g., get_container_status("django_app")
      → InvestigationService validates tool name & deduplicates calls
      → MCPClientAdapter invokes MCP Server → Docker / Lab Health Check
      → Result logged to PostgreSQL (tool_executions)
      → Bounded output wrapped in <tool_output untrusted_data="true">
    → Ollama /api/chat (format=IncidentAssessment JSON Schema)
  → Pydantic validates IncidentAssessment → Returned to User
```

## Safety Guardrails

1. **Read-Only Tools Only**: Only the 5 read-only MCP tools are exposed; no write/restart or shell tools exist.
2. **Tool-Call Cap**: Maximum `LLM_MAX_TOOL_CALLS=5` calls per request.
3. **Cycle Prevention**: Identical `(tool_name, arguments)` calls are deduplicated.
4. **Prompt Injection Defense**: Container logs and tool outputs are truncated (`4000` chars) and wrapped in `<tool_output untrusted_data="true">` tags.
5. **Grounded `tools_used`**: `IncidentAssessment.tools_used` is populated from actual executed MCP tool traces, not model claims.
