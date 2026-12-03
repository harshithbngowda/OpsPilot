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
