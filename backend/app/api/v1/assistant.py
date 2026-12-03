import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.graph.orchestrator import MultiAgentOrchestrator
from app.mcp.client import MCPClientAdapter, get_mcp_client
from app.models.incident import Incident
from app.rag.embeddings import EmbeddingClient, get_embedding_client
from app.schemas.assistant import InvestigateRequest, InvestigateResponse
from app.schemas.incident import IncidentDetailResponse
from app.services.ollama_client import OllamaClient, get_ollama_client

router = APIRouter(prefix="/assistant", tags=["assistant"])


def get_orchestrator(
    ollama_client: OllamaClient = Depends(get_ollama_client),
    mcp_client: MCPClientAdapter = Depends(get_mcp_client),
    embedding_client: EmbeddingClient = Depends(get_embedding_client),
) -> MultiAgentOrchestrator:
    return MultiAgentOrchestrator(
        ollama_client=ollama_client,
        mcp_client=mcp_client,
        embedding_client=embedding_client,
    )


@router.post("/investigate", response_model=InvestigateResponse)
async def investigate_incident(
    payload: InvestigateRequest,
    db: Session = Depends(get_db),
    orchestrator: MultiAgentOrchestrator = Depends(get_orchestrator),
) -> InvestigateResponse:
    """Run a LangGraph multi-agent investigation persisted in PostgreSQL."""
    result = await orchestrator.investigate(
        question=payload.question,
        db=db,
        incident_id=payload.incident_id,
        thread_id=payload.thread_id,
    )
    if result.status == "unavailable":
        raise HTTPException(status_code=503, detail=result.error or "Local AI or MCP unavailable")
    return result


@router.get("/investigations/{incident_id}", response_model=IncidentDetailResponse)
def get_investigation_record(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Incident:
    """Retrieve a persisted investigation incident record and its tool execution history."""
    stmt = (
        select(Incident)
        .options(selectinload(Incident.tool_executions))
        .where(Incident.id == incident_id)
    )
    incident = db.scalar(stmt)
    if incident is None:
        raise HTTPException(status_code=404, detail=f"Investigation '{incident_id}' not found.")
    return incident


@router.get("/investigations/{incident_id}/state")
async def get_investigation_state(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
    orchestrator: MultiAgentOrchestrator = Depends(get_orchestrator),
) -> dict[str, Any]:
    """Retrieve the sanitized LangGraph checkpoint state for an investigation."""
    incident = db.get(Incident, incident_id)
    if incident is None or not incident.thread_id:
        raise HTTPException(status_code=404, detail=f"Investigation '{incident_id}' not found.")

    state = await orchestrator.get_checkpoint_state(thread_id=incident.thread_id)
    if state is None:
        raise HTTPException(
            status_code=404,
            detail=f"No checkpoint state found for thread '{incident.thread_id}'.",
        )
    return state
