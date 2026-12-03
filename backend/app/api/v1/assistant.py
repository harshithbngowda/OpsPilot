from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.mcp.client import MCPClientAdapter, get_mcp_client
from app.schemas.assistant import InvestigateRequest, InvestigateResponse
from app.services.investigation_service import InvestigationService
from app.services.ollama_client import OllamaClient, get_ollama_client

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/investigate", response_model=InvestigateResponse)
async def investigate_incident(
    payload: InvestigateRequest,
    db: Session = Depends(get_db),
    ollama_client: OllamaClient = Depends(get_ollama_client),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
) -> InvestigateResponse:
    """Run a read-only local AI investigation using Ollama and MCP tools."""
    service = InvestigationService(ollama_client=ollama_client, mcp_client=mcp_client)
    result = await service.investigate(
        question=payload.question,
        db=db,
        incident_id=payload.incident_id,
    )
    if result.status == "unavailable":
        raise HTTPException(status_code=503, detail=result.error or "Local AI or MCP unavailable")
    return result
