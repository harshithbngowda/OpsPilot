import uuid
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


ApprovalStatus = Literal[
    "PENDING",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
    "EXECUTING",
    "EXECUTED",
    "EXECUTION_FAILED",
    "VERIFICATION_FAILED",
    "CANCELLED",
]


class RemediationProposalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    action_id: str
    incident_id: uuid.UUID
    thread_id: str
    action_type: str
    target_project: str
    target_service: str
    target_container: str
    action_description: str
    justification: str
    supporting_evidence: list[str]
    risk_level: str
    expected_result: str
    approval_payload_hash: str
    approval_status: str
    decision_by: str | None = None
    decision_note: str | None = None
    decided_at: datetime | None = None
    expires_at: datetime
    executed_at: datetime | None = None
    execution_result: dict[str, Any] | None = None
    verification_outcome: str | None = None
    verification_details: dict[str, Any] | None = None
    created_at: datetime


class ApprovalDecisionRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)


class ApprovalActionResultResponse(BaseModel):
    approval: RemediationProposalResponse
    investigation_status: str
    verification_outcome: str | None = None
    final_report: dict[str, Any] | None = None
