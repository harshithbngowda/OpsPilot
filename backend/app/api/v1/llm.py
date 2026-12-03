from fastapi import APIRouter, Depends

from app.mcp.client import MCPClientAdapter, get_mcp_client
from app.schemas.assistant import LLMStatusResponse
from app.services.ollama_client import OllamaClient, get_ollama_client

router = APIRouter(prefix="/llm", tags=["llm"])


@router.get("/status", response_model=LLMStatusResponse)
async def get_llm_status(
    ollama_client: OllamaClient = Depends(get_ollama_client),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> LLMStatusResponse:
    """Return local Ollama reachability, configured model availability, and MCP tool count."""
    reachable, model_available, available_models, detail = await ollama_client.check_status()
    mcp_count = 0
    try:
        mcp_count = len(await mcp_client.list_tools())
    except Exception:
        mcp_count = 0

    return LLMStatusResponse(
        ollama_reachable=reachable,
        base_url=ollama_client.base_url,
        configured_model=ollama_client.model,
        model_available=model_available,
        available_models=available_models,
        mcp_tools_count=mcp_count,
        detail=detail,
    )
