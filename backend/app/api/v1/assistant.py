import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import SessionLocal, get_db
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


async def _run_background_investigation(
    *,
    question: str,
    incident_id: uuid.UUID,
    thread_id: str,
    orchestrator: MultiAgentOrchestrator,
) -> None:
    db = SessionLocal()
    try:
        inc = db.get(Incident, incident_id)
        if inc is not None:
            inc.status = "investigating"
            db.commit()
        await orchestrator.investigate(
            question=question,
            db=db,
            incident_id=incident_id,
            thread_id=thread_id,
        )
    except Exception:
        inc = db.get(Incident, incident_id)
        if inc is not None and inc.status in ("queued", "investigating"):
            inc.status = "failed"
            db.commit()
    finally:
        db.close()


@router.post("/investigations/start", status_code=status.HTTP_202_ACCEPTED)
async def start_investigation_async(
    payload: InvestigateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    orchestrator: MultiAgentOrchestrator = Depends(get_orchestrator),
) -> dict[str, Any]:
    """Queue a LangGraph investigation in the background and return its IDs for polling."""
    thread_id = payload.thread_id or f"thread-{uuid.uuid4()}"
    incident = Incident(
        title=payload.question[:200],
        description=payload.question,
        status="queued",
        severity="medium",
        thread_id=thread_id,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)

    background_tasks.add_task(
        _run_background_investigation,
        question=payload.question,
        incident_id=incident.id,
        thread_id=thread_id,
        orchestrator=orchestrator,
    )
    return {
        "incident_id": str(incident.id),
        "thread_id": thread_id,
        "status": "queued",
    }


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
        return {
            "incident_id": str(incident.id),
            "thread_id": incident.thread_id,
            "incident_type": "unknown",
            "investigation_plan": [],
            "selected_agents": [],
            "investigation_status": incident.status,
            "pending_action_id": None,
            "approval_decision": None,
            "verification_outcome": None,
            "services_inspected": [],
            "retrieved_document_citations": [],
            "root_cause_hypotheses": [],
            "confidence_level": None,
            "timeline": [],
            "final_report": None,
        }
    return state
