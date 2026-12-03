from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.mcp.client import MCPClientAdapter, get_mcp_client

router = APIRouter(prefix="/infrastructure", tags=["infrastructure"])


def _handle_mcp_result(result: dict[str, Any]) -> dict[str, Any]:
    if result.get("rejected"):
        raise HTTPException(status_code=400, detail=result.get("error", "Invalid tool argument"))
    if result.get("ok") is False:
        raise HTTPException(status_code=503, detail=result.get("error", "Infrastructure inspection failed"))
    return result


@router.get("/services")
async def list_services(
    db: Session = Depends(get_db),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> dict[str, Any]:
    """List all Docker services in the opspilot-lab project via MCP."""
    result = await mcp_client.call_tool("list_project_services", {}, db=db)
    return _handle_mcp_result(result)


@router.get("/services/{service}/status")
async def get_service_status(
    service: str,
    db: Session = Depends(get_db),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> dict[str, Any]:
    """Get detailed Docker container status for an allow-listed service via MCP."""
    result = await mcp_client.call_tool("get_container_status", {"service": service}, db=db)
    return _handle_mcp_result(result)


@router.get("/services/{service}/logs")
async def get_service_logs(
    service: str,
    tail: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> dict[str, Any]:
    """Retrieve bounded recent container logs for an allow-listed service via MCP."""
    result = await mcp_client.call_tool(
        "get_container_logs",
        {"service": service, "tail": tail},
        db=db,
    )
    return _handle_mcp_result(result)


@router.get("/services/{service}/health")
async def get_service_health(
    service: str,
    db: Session = Depends(get_db),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> dict[str, Any]:
    """Check container and HTTP health status for an allow-listed service via MCP."""
    result = await mcp_client.call_tool("get_service_health", {"service": service}, db=db)
    return _handle_mcp_result(result)


@router.get("/services/{service}/dependencies")
async def get_service_dependencies(
    service: str,
    db: Session = Depends(get_db),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> dict[str, Any]:
    """Inspect upstream service dependencies and their live status via MCP."""
    result = await mcp_client.call_tool("inspect_service_dependencies", {"service": service}, db=db)
    return _handle_mcp_result(result)
