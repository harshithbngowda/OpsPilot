from pydantic import BaseModel


class BackendHealthResponse(BaseModel):
    status: str
    environment: str
    database_connected: bool
    pgvector_enabled: bool
    database_detail: str
    mcp_server_reachable: bool
    mcp_tool_count: int
