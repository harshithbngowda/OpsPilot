import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)
    severity: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    target_service: str | None = Field(default=None, max_length=128)


class ToolExecutionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID | None
    tool_name: str
    arguments: dict[str, Any]
    status: str
    is_write_action: bool
    duration_ms: int | None
    result: dict[str, Any] | None
    error_message: str | None
    created_at: datetime


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    status: str
    severity: str
    target_service: str | None
    thread_id: str | None = None
    observations: list[dict[str, Any]]
    hypotheses: list[dict[str, Any]]
    confirmed_diagnosis: str | None
    proposed_action: dict[str, Any] | None
    executed_action: dict[str, Any] | None
    verified_outcome: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(IncidentResponse):
    tool_executions: list[ToolExecutionSummary] = []
