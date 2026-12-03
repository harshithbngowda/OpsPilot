from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_connection, get_db
from app.mcp.client import MCPClientAdapter, get_mcp_client
from app.schemas.health import BackendHealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=BackendHealthResponse)
async def get_health(
    db: Session = Depends(get_db),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> BackendHealthResponse:
    """Return live health status of the FastAPI backend, PostgreSQL/pgvector, and MCP server."""
    settings = get_settings()
    db_ok, pgvector_ok, db_detail = check_database_connection(db)

    mcp_reachable = False
    mcp_tool_count = 0
    try:
        tools = await mcp_client.list_tools()
        mcp_reachable = True
        mcp_tool_count = len(tools)
    except Exception:
        mcp_reachable = False

    overall = "healthy" if (db_ok and pgvector_ok and mcp_reachable) else "degraded"
    return BackendHealthResponse(
        status=overall,
        environment=settings.opspilot_env,
        database_connected=db_ok,
        pgvector_enabled=pgvector_ok,
        database_detail=db_detail,
        mcp_server_reachable=mcp_reachable,
        mcp_tool_count=mcp_tool_count,
    )
