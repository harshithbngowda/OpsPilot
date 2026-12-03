"""OpsPilot MCP Server (Read-Only Phase 2 MVP) using the official Python MCP SDK."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from mcp_server.security import ToolValidationError
from mcp_server.tools import docker_tools

mcp = FastMCP("opspilot-mcp-server")


@mcp.tool()
def list_project_services() -> dict[str, Any]:
    """List all Docker services and their current status in the opspilot-lab project."""
    return docker_tools.list_project_services()


@mcp.tool()
def get_container_status(service: str) -> dict[str, Any]:
    """Get detailed container status for an allow-listed opspilot-lab service."""
    try:
        return docker_tools.get_container_status(service)
    except ToolValidationError as exc:
        return {"ok": False, "error": str(exc), "rejected": True}


@mcp.tool()
def get_container_logs(service: str, tail: int = 50) -> dict[str, Any]:
    """Get bounded recent logs (1-200 lines) for an allow-listed opspilot-lab service."""
    try:
        return docker_tools.get_container_logs(service, tail=tail)
    except ToolValidationError as exc:
        return {"ok": False, "error": str(exc), "rejected": True}


@mcp.tool()
def get_service_health(service: str) -> dict[str, Any]:
    """Check container and HTTP health status for an allow-listed opspilot-lab service."""
    try:
        return docker_tools.get_service_health(service)
    except ToolValidationError as exc:
        return {"ok": False, "error": str(exc), "rejected": True}


@mcp.tool()
def inspect_service_dependencies(service: str) -> dict[str, Any]:
    """Inspect upstream dependencies and their live status for an opspilot-lab service."""
    try:
        return docker_tools.inspect_service_dependencies(service)
    except ToolValidationError as exc:
        return {"ok": False, "error": str(exc), "rejected": True}


if __name__ == "__main__":
    mcp.run(transport="stdio")
