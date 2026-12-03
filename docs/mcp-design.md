# OpsPilot MCP Server Design

## Overview

`mcp_server/server.py` implements an isolated **Model Context Protocol (MCP)** server using the official Python MCP SDK (`mcp.server.fastmcp.FastMCP`).

## Transport Choice: `stdio`

OpsPilot uses **`stdio`** transport (`mcp.client.stdio.stdio_client` + `ClientSession`) between the FastAPI backend and the MCP server:
- **Zero network exposure**: No additional TCP port is opened, eliminating network-level probing of infrastructure tools.
- **Process isolation**: The MCP server runs as a dedicated child process with explicit environment inheritance.
- **LangGraph compatibility**: The `MCPClientAdapter` exposes async `list_tools()` and `call_tool()` methods ready for LangGraph tool wrappers in Phase 5.

## Exposed Read-Only Tools (Phase 2)

| Tool | Arguments | Description | Security Constraints |
| :--- | :--- | :--- | :--- |
| `list_project_services` | None | Runs `docker compose -p opspilot-lab ps --all --format json` | Hardcoded project `opspilot-lab`, `shell=False`, 15s timeout |
| `get_container_status` | `service: str` | Runs `docker inspect <container>` | Service must be in `{django_app, lab_postgres, nginx}` |
| `get_container_logs` | `service: str, tail: int = 50` | Runs `docker logs --tail <n> --timestamps <container>` | Allow-listed service; `1 <= tail <= 200` |
| `get_service_health` | `service: str` | Inspects container health + local HTTP `/health/` or `/nginx-health` | Allow-listed service; `httpx.Client(trust_env=False, timeout=5.0)` |
| `inspect_service_dependencies` | `service: str` | Returns configured dependencies and their live container status | Allow-listed service only |

No write tools or shell tools are exposed in Phase 2.
