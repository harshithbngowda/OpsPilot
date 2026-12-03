# OpsPilot API Documentation (v1)

Base URL (local development): `http://127.0.0.1:8000/api/v1`

## Health

### `GET /api/v1/health`
Checks live PostgreSQL connectivity, `pgvector` extension availability, and MCP server tool discovery.

Response (`200 OK`):
```json
{
  "status": "healthy",
  "environment": "development",
  "database_connected": true,
  "pgvector_enabled": true,
  "database_detail": "connected",
  "mcp_server_reachable": true,
  "mcp_tool_count": 5
}
```

## Infrastructure Inspection (via MCP)

All infrastructure endpoints invoke the OpsPilot MCP Server over `stdio`, validate arguments server-side, and persist an audit record in `tool_executions`.

- `GET /api/v1/infrastructure/services` — Lists all services in `opspilot-lab`.
- `GET /api/v1/infrastructure/services/{service}/status` — Detailed `docker inspect` state for `django_app`, `lab_postgres`, or `nginx`.
- `GET /api/v1/infrastructure/services/{service}/logs?tail=50` — Bounded container logs (`1 <= tail <= 200`).
- `GET /api/v1/infrastructure/services/{service}/health` — Combined container + HTTP health endpoint check.
- `GET /api/v1/infrastructure/services/{service}/dependencies` — Upstream dependency status.

Error responses:
- `400 Bad Request`: Disallowed service name or out-of-range parameter (rejected by MCP validation).
- `503 Service Unavailable`: Docker daemon or target service unreachable.

## Incidents

- `POST /api/v1/incidents` — Create and persist a new incident (`title`, `description`, `severity`, `target_service`).
- `GET /api/v1/incidents` — List persisted incidents (most recent first).
- `GET /api/v1/incidents/{incident_id}` — Get incident details including linked `tool_executions`.

## Tools & Audit History

- `GET /api/v1/tools/available` — Discover MCP tools dynamically.
- `GET /api/v1/tools/executions` — List persisted MCP tool audit logs (`tool_name`, `arguments`, `status`, `duration_ms`, `result`, `error_message`).

## Local AI Assistant & Multi-Agent Investigations (Phases 3–5)

- `GET /api/v1/llm/status` — Check Ollama reachability, configured model (`qwen2.5:3b`) availability, and discovered MCP tool count.
- `POST /api/v1/assistant/investigate` — Run a LangGraph multi-agent investigation (`Supervisor -> Observability -> Knowledge -> RCA -> Composer`) persisted in PostgreSQL (`incident_id`, `thread_id`, `agents_involved`, `timeline`, `final_report`, `assessment`, `tool_calls`). Returns `503` if Ollama or MCP is unavailable.
- `POST /api/v1/assistant/investigations/start` — Queue a LangGraph investigation in the background (`202 Accepted` `{incident_id, thread_id, status: "queued"}`) for frontend polling via `/investigations/{id}/state`.
- `GET /api/v1/assistant/investigations/{incident_id}` — Retrieve persisted incident record and linked `tool_executions`.
- `GET /api/v1/assistant/investigations/{incident_id}/state` — Retrieve sanitized LangGraph checkpoint state from PostgreSQL (`AsyncPostgresSaver`).

## Remediation Approvals (Phase 6)

- `GET /api/v1/assistant/approvals` — List recent remediation approval proposals across all statuses.
- `GET /api/v1/assistant/approvals/pending` — List all `PENDING` remediation proposals awaiting human decision.
- `GET /api/v1/assistant/approvals/{action_id}` — Inspect a single remediation proposal, status, expiry, execution result, and verification outcome.
- `POST /api/v1/assistant/approvals/{action_id}/approve` — Atomically approve a pending proposal, resume the paused LangGraph thread, execute `restart_approved_service` on `django_app`, and run post-action health verification.
- `POST /api/v1/assistant/approvals/{action_id}/reject` — Atomically reject a pending proposal and terminate the paused LangGraph thread without executing any write action.

## Documents & Knowledge Base (Phase 4)

- `POST /api/v1/documents/upload` — Multipart upload of `.md` / `.txt` runbooks (idempotent via `content_hash`).
- `GET /api/v1/documents?limit=20&offset=0` — Paginated list of indexed documents.
- `GET /api/v1/documents/{document_id}` — Document metadata and indexed chunks.
- `POST /api/v1/documents/{document_id}/reindex` — Atomically re-chunk and re-embed an existing document.
- `DELETE /api/v1/documents/{document_id}` — Delete document and cascade-delete chunks.
- `POST /api/v1/knowledge/search` — Semantic `pgvector` search (`query`, `top_k`, `similarity_threshold`, optional `document_id`).
