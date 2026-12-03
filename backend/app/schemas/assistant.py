import uuid
from typing import Any, Literal
from pydantic import BaseModel, Field


class InvestigateRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    incident_id: uuid.UUID | None = None
    thread_id: str | None = Field(default=None, max_length=128)


class ToolCallTrace(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: str
    duration_ms: int | None = None
    result: dict[str, Any] = Field(default_factory=dict)


class IncidentAssessment(BaseModel):
    incident_summary: str
    identified_services: list[str] = Field(default_factory=list)
    observations: list[str] = Field(default_factory=list)
    supporting_evidence: list[str] = Field(default_factory=list)
    probable_root_causes: list[str] = Field(default_factory=list)
    confidence_level: Literal["low", "medium", "high"] = "low"
    missing_information: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)


from app.schemas.remediation import RemediationProposalResponse


class InvestigateResponse(BaseModel):
    status: Literal["completed", "awaiting_approval", "unavailable", "validation_failed"]
    model: str
    incident_id: uuid.UUID | None = None
    thread_id: str | None = None
    agents_involved: list[str] = Field(default_factory=list)
    timeline: list[dict[str, Any]] = Field(default_factory=list)
    final_report: dict[str, Any] | None = None
    pending_approval: RemediationProposalResponse | None = None
    assessment: IncidentAssessment | None = None
    tool_calls: list[ToolCallTrace] = Field(default_factory=list)
    error: str | None = None


class LLMStatusResponse(BaseModel):
    ollama_reachable: bool
    base_url: str
    configured_model: str
    model_available: bool
    available_models: list[str] = Field(default_factory=list)
    mcp_tools_count: int = 0
    detail: str
