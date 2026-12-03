import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.incident import Incident
from app.schemas.incident import IncidentCreate, IncidentDetailResponse, IncidentResponse

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post("", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)) -> Incident:
    """Create and persist a new incident record."""
    incident = Incident(
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
        target_service=payload.target_service,
        status="open",
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.get("", response_model=list[IncidentResponse])
def list_incidents(limit: int = 50, db: Session = Depends(get_db)) -> list[Incident]:
    """List persisted incidents ordered by most recent first."""
    stmt = select(Incident).order_by(Incident.created_at.desc()).limit(min(max(limit, 1), 200))
    return list(db.scalars(stmt).all())


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def get_incident(incident_id: uuid.UUID, db: Session = Depends(get_db)) -> Incident:
    """Retrieve a single incident with its tool execution history."""
    stmt = (
        select(Incident)
        .options(selectinload(Incident.tool_executions))
        .where(Incident.id == incident_id)
    )
    incident = db.scalar(stmt)
    if incident is None:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
    return incident
