from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.assistant import get_orchestrator
from app.core.database import get_db
from app.graph.orchestrator import MultiAgentOrchestrator
from app.models.remediation import RemediationApproval
from app.schemas.remediation import (
    ApprovalActionResultResponse,
    ApprovalDecisionRequest,
    RemediationProposalResponse,
)
from app.services.approval_service import (
    ApprovalConflictError,
    ApprovalExpiredError,
    ApprovalIntegrityError,
    ApprovalNotFoundError,
)

router = APIRouter(prefix="/assistant/approvals", tags=["approvals"])


def _map_approval_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ApprovalNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, ApprovalConflictError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, ApprovalExpiredError):
        return HTTPException(status_code=410, detail=str(exc))
    if isinstance(exc, ApprovalIntegrityError):
        return HTTPException(status_code=400, detail=str(exc))
    return HTTPException(status_code=500, detail=str(exc))


@router.get("", response_model=list[RemediationProposalResponse])
def list_all_approvals(limit: int = 50, db: Session = Depends(get_db)) -> list[RemediationApproval]:
    """List recent remediation approval proposals across all statuses."""
    stmt = (
        select(RemediationApproval)
        .order_by(RemediationApproval.created_at.desc())
        .limit(min(max(limit, 1), 200))
    )
    return list(db.scalars(stmt).all())


@router.get("/pending", response_model=list[RemediationProposalResponse])
def list_pending_approvals(db: Session = Depends(get_db)) -> list[RemediationApproval]:
    """List all PENDING remediation approval proposals."""
    stmt = (
        select(RemediationApproval)
        .where(RemediationApproval.approval_status == "PENDING")
        .order_by(RemediationApproval.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/{action_id}", response_model=RemediationProposalResponse)
def get_approval_detail(
    action_id: str,
    db: Session = Depends(get_db),
) -> RemediationApproval:
    """Retrieve a single remediation approval proposal by action_id."""
    record = db.scalar(
        select(RemediationApproval).where(RemediationApproval.action_id == action_id)
    )
    if record is None:
        raise HTTPException(status_code=404, detail=f"Approval '{action_id}' not found.")
    return record


@router.post("/{action_id}/approve", response_model=ApprovalActionResultResponse)
async def approve_action(
    action_id: str,
    payload: ApprovalDecisionRequest | None = None,
    db: Session = Depends(get_db),
    orchestrator: MultiAgentOrchestrator = Depends(get_orchestrator),
) -> ApprovalActionResultResponse:
    """Approve a pending remediation proposal and resume the paused LangGraph thread."""
    try:
        return await orchestrator.resume_after_decision(
            action_id=action_id,
            approved=True,
            db=db,
            note=payload.note if payload else None,
        )
    except (
        ApprovalNotFoundError,
        ApprovalConflictError,
        ApprovalExpiredError,
        ApprovalIntegrityError,
    ) as exc:
        raise _map_approval_error(exc) from exc


@router.post("/{action_id}/reject", response_model=ApprovalActionResultResponse)
async def reject_action(
    action_id: str,
    payload: ApprovalDecisionRequest | None = None,
    db: Session = Depends(get_db),
    orchestrator: MultiAgentOrchestrator = Depends(get_orchestrator),
) -> ApprovalActionResultResponse:
    """Reject a pending remediation proposal and terminate the paused LangGraph thread."""
    try:
        return await orchestrator.resume_after_decision(
            action_id=action_id,
            approved=False,
            db=db,
            note=payload.note if payload else None,
        )
    except (
        ApprovalNotFoundError,
        ApprovalConflictError,
        ApprovalExpiredError,
        ApprovalIntegrityError,
    ) as exc:
        raise _map_approval_error(exc) from exc
