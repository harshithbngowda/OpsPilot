"""Approval lifecycle management with cryptographic IDs, payload hashing, and row locking."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.remediation import RemediationApproval, RemediationAuditLog

ALLOWED_ACTION = "restart_approved_service"
ALLOWED_PROJECT = "opspilot-lab"
ALLOWED_SERVICE = "django_app"
ALLOWED_CONTAINER = "opspilot-lab-django"
DEFAULT_EXPIRY_MINUTES = 5


class ApprovalError(Exception):
    """Base error for approval validation."""


class ApprovalNotFoundError(ApprovalError):
    """Raised when action_id does not exist."""


class ApprovalConflictError(ApprovalError):
    """Raised when an approval is not in PENDING state (replay/duplicate/already decided)."""


class ApprovalExpiredError(ApprovalError):
    """Raised when an approval proposal has passed its expires_at timestamp."""


class ApprovalIntegrityError(ApprovalError):
    """Raised when payload hash or allow-list validation fails."""


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def compute_payload_hash(
    *,
    action_id: str,
    incident_id: str,
    thread_id: str,
    action_type: str,
    target_project: str,
    target_service: str,
    target_container: str,
) -> str:
    """Compute immutable SHA-256 hash binding an approval to its exact target and thread."""
    canonical = json.dumps(
        {
            "action_id": action_id,
            "incident_id": str(incident_id),
            "thread_id": thread_id,
            "action_type": action_type,
            "target_project": target_project,
            "target_service": target_service,
            "target_container": target_container,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_allow_list(
    *,
    action_type: str,
    target_project: str,
    target_service: str,
    target_container: str,
) -> None:
    """Strictly enforce MVP single-action, single-service allow-list."""
    if action_type != ALLOWED_ACTION:
        raise ApprovalIntegrityError(f"Action '{action_type}' is not allow-listed.")
    if target_project != ALLOWED_PROJECT:
        raise ApprovalIntegrityError(f"Project '{target_project}' is not allow-listed.")
    if target_service != ALLOWED_SERVICE:
        raise ApprovalIntegrityError(
            f"Service '{target_service}' is not permitted for automated remediation (only '{ALLOWED_SERVICE}' is allowed)."
        )
    if target_container != ALLOWED_CONTAINER:
        raise ApprovalIntegrityError(f"Container '{target_container}' is not allow-listed.")


def verify_record_integrity(record: RemediationApproval) -> None:
    """Recompute payload hash and re-verify allow-list against persisted approval record."""
    verify_allow_list(
        action_type=record.action_type,
        target_project=record.target_project,
        target_service=record.target_service,
        target_container=record.target_container,
    )
    expected = compute_payload_hash(
        action_id=record.action_id,
        incident_id=str(record.incident_id),
        thread_id=record.thread_id,
        action_type=record.action_type,
        target_project=record.target_project,
        target_service=record.target_service,
        target_container=record.target_container,
    )
    if not hmac.compare_digest(expected, record.approval_payload_hash):
        raise ApprovalIntegrityError("Approval payload hash mismatch; modified proposal rejected.")


def append_audit(
    db: Session,
    *,
    action_id: str,
    incident_id: uuid.UUID,
    thread_id: str,
    event_type: str,
    actor: str,
    details: dict,
) -> None:
    """Append an immutable audit log entry."""
    db.add(
        RemediationAuditLog(
            action_id=action_id,
            incident_id=incident_id,
            thread_id=thread_id,
            event_type=event_type,
            actor=actor,
            details=details,
        )
    )


def create_approval_proposal(
    db: Session,
    *,
    incident_id: uuid.UUID,
    thread_id: str,
    action_type: str,
    target_project: str,
    target_service: str,
    target_container: str,
    action_description: str,
    justification: str,
    supporting_evidence: list[str],
    risk_level: str,
    expected_result: str,
    expiry_minutes: int = DEFAULT_EXPIRY_MINUTES,
) -> RemediationApproval:
    """Validate allow-list, hash payload, and persist a PENDING approval request."""
    verify_allow_list(
        action_type=action_type,
        target_project=target_project,
        target_service=target_service,
        target_container=target_container,
    )

    action_id = f"act_{secrets.token_urlsafe(24)}"
    now = utcnow()
    expires_at = now + timedelta(minutes=expiry_minutes)
    payload_hash = compute_payload_hash(
        action_id=action_id,
        incident_id=str(incident_id),
        thread_id=thread_id,
        action_type=action_type,
        target_project=target_project,
        target_service=target_service,
        target_container=target_container,
    )

    record = RemediationApproval(
        action_id=action_id,
        incident_id=incident_id,
        thread_id=thread_id,
        action_type=action_type,
        target_project=target_project,
        target_service=target_service,
        target_container=target_container,
        action_description=action_description,
        justification=justification,
        supporting_evidence=supporting_evidence,
        risk_level=risk_level,
        expected_result=expected_result,
        approval_payload_hash=payload_hash,
        approval_status="PENDING",
        expires_at=expires_at,
        created_at=now,
    )
    db.add(record)
    append_audit(
        db,
        action_id=action_id,
        incident_id=incident_id,
        thread_id=thread_id,
        event_type="PROPOSAL_CREATED",
        actor="remediation_agent",
        details={"target_service": target_service, "expires_at": expires_at.isoformat()},
    )
    db.commit()
    db.refresh(record)
    return record


def claim_approval_decision(
    db: Session,
    *,
    action_id: str,
    approved: bool,
    actor: str = "local-operator",
    note: str | None = None,
) -> RemediationApproval:
    """Atomically validate and record human approval or rejection using a row lock."""
    stmt = (
        select(RemediationApproval)
        .where(RemediationApproval.action_id == action_id)
        .with_for_update()
    )
    record = db.scalar(stmt)
    if record is None:
        raise ApprovalNotFoundError(f"Approval '{action_id}' not found.")

    if record.approval_status != "PENDING":
        raise ApprovalConflictError(
            f"Approval '{action_id}' cannot be decided (current status: {record.approval_status})."
        )

    now = utcnow()
    expires = record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if now >= expires:
        record.approval_status = "EXPIRED"
        append_audit(
            db,
            action_id=record.action_id,
            incident_id=record.incident_id,
            thread_id=record.thread_id,
            event_type="PROPOSAL_EXPIRED",
            actor=actor,
            details={"expired_at": expires.isoformat()},
        )
        db.commit()
        raise ApprovalExpiredError(f"Approval '{action_id}' expired at {expires.isoformat()}.")

    try:
        verify_record_integrity(record)
    except ApprovalIntegrityError as exc:
        append_audit(
            db,
            action_id=record.action_id,
            incident_id=record.incident_id,
            thread_id=record.thread_id,
            event_type="INTEGRITY_REJECTED",
            actor=actor,
            details={"reason": str(exc)},
        )
        db.commit()
        raise

    record.approval_status = "APPROVED" if approved else "REJECTED"
    record.decision_by = actor
    record.decision_note = note
    record.decided_at = now
    append_audit(
        db,
        action_id=record.action_id,
        incident_id=record.incident_id,
        thread_id=record.thread_id,
        event_type="HUMAN_APPROVED" if approved else "HUMAN_REJECTED",
        actor=actor,
        details={"note": note},
    )
    db.commit()
    db.refresh(record)
    return record
