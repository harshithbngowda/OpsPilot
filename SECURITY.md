# OpsPilot Security Policy & Threat Model

OpsPilot is designed with **security-first infrastructure access** for AI-assisted Site Reliability Engineering.

## Core Security Boundaries

1. **No Unrestricted Shell Access**: AI agents have zero access to `bash`, `sh`, `powershell`, or arbitrary CLI commands.
2. **Controlled MCP Tool Server**: All infrastructure inspection and remediation goes through a dedicated Model Context Protocol (MCP) server that:
   - Defaults to **read-only** tools (`get_container_status`, `get_container_logs`, `get_service_health`, etc.).
   - Enforces a strict **server-side allow-list** of target services (`opspilot-lab` project only) and actions (`restart_approved_service` only in MVP).
   - Executes Docker CLI commands using **argument arrays** (`shell=False`) with strict timeouts — never shell-interpolated LLM output.
3. **Human-in-the-Loop Write Gate**:
   - State-modifying actions pause at a LangGraph human approval checkpoint.
   - The MCP server independently validates an approval record issued by the backend before executing any write operation; it never trusts an LLM claim of approval.
4. **Data & Network Isolation**:
   - All local services bind to `127.0.0.1` (localhost) during development.
   - Destructive operations (volume deletion, database drops, container creation, privileged execution) are structurally absent from the toolset.
   - Secrets are managed via `.env` (gitignored) and never logged.

## Reporting Issues

For local development, review [docs/security.md](docs/security.md) for the full threat model and mitigation checklist.
