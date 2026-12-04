# OpsPilot Security & Threat Model

## Threat Model Summary

| Threat | Mitigation |
| :--- | :--- |
| **Prompt injection causing arbitrary shell execution** | No shell tool exists. All MCP tools use `subprocess.run(args_list, shell=False, timeout=15)` with strict server-side argument validation. |
| **LLM fabricating human approval** | Write tools require a backend-signed/validated `approval_id` checked against the database state; the MCP server rejects unvalidated write calls. |
| **Agent modifying host or unrelated containers** | All Docker commands filter strictly to `LAB_COMPOSE_PROJECT=opspilot-lab` and an explicit `ALLOWED_REMEDIATION_SERVICES` allow-list (`django_app`). |
| **Destructive DB or volume operations** | `docker volume rm`, `down -v`, `DROP TABLE`, and container creation/deletion are not implemented in any MCP tool. |
| **Credential leakage** | Secrets live in `.env` (gitignored) and are redacted from logs and API responses. |
| **Network exposure** | All services bind to `127.0.0.1` during local development. |
| **Windows Event Loop / Concurrency** | `AsyncThreadSafePostgresSaver` uses `threading.Lock` + `asyncio.to_thread` over `PostgresSaver`; approval claiming uses PostgreSQL `SELECT ... FOR UPDATE`. |

## Phase 8 Security Audit Summary

- **Infrastructure Access**: Verified `opspilot-lab` isolation, `shell=False` subprocess arrays, `15s`/`30s` timeouts, `1–200` log tail bounds, and zero write tools in `mcp_server/server.py`.
- **Human Approval**: Verified 5-minute expiry, SHA-256 `approval_payload_hash` integrity check, `FOR UPDATE` row locking, `409 Conflict` replay rejection, and `docker inspect` label verification before `restart_approved_service`.
- **AI & RAG**: Verified `<tool_output untrusted_data="true">` wrapping on logs & RAG passages, deterministic `tools_used` and `citations` grounding, and `5 MB` / `.md`+`.txt` upload validation with path-traversal sanitization.
- **Single-User Prototype Boundary**: Local APIs bind to `127.0.0.1` without OAuth/OIDC or RBAC. OpsPilot is **not** intended for public/multi-tenant production exposure without adding authentication, RBAC, TLS, and network segmentation.
