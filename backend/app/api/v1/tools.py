from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.mcp.client import MCPClientAdapter, get_mcp_client
from app.models.tool_execution import ToolExecution
from app.schemas.incident import ToolExecutionSummary
from app.schemas.infrastructure import MCPToolInfo

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("/available", response_model=list[MCPToolInfo])
async def list_available_tools(
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> list[MCPToolInfo]:
    """Discover available tools exposed by the OpsPilot MCP server."""
    tools = await mcp_client.list_tools()
    return [MCPToolInfo(**t) for t in tools]


@router.get("/executions", response_model=list[ToolExecutionSummary])
def list_tool_executions(limit: int = 50, db: Session = Depends(get_db)) -> list[ToolExecution]:
    """Return persisted audit history of MCP tool invocations."""
    stmt = (
        select(ToolExecution)
        .order_by(ToolExecution.created_at.desc())
        .limit(min(max(limit, 1), 200))
    )
    return list(db.scalars(stmt).all())
