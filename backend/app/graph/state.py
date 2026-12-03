"""Typed shared state schema for the OpsPilot LangGraph multi-agent workflow."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class InvestigationState(TypedDict, total=False):
    """JSON-serializable shared state persisted via LangGraph PostgreSQL checkpointer."""

    incident_id: str
    thread_id: str
    user_request: str
    incident_type: str
    investigation_plan: list[str]
    selected_agents: list[str]
    next_agent: str

    # Accumulated specialist findings (reducers)
    observability_findings: Annotated[list[dict[str, Any]], operator.add]
    services_inspected: Annotated[list[str], operator.add]
    knowledge_findings: Annotated[list[dict[str, Any]], operator.add]
    retrieved_document_citations: Annotated[list[str], operator.add]
    tools_used: Annotated[list[str], operator.add]
    execution_errors: Annotated[list[str], operator.add]
    timeline: Annotated[list[dict[str, Any]], operator.add]

    # Root Cause Analysis & Final Report
    confirmed_observations: list[str]
    root_cause_hypotheses: list[str]
    supporting_evidence: list[str]
    confidence_level: str
    missing_information: list[str]
    recommended_actions: list[dict[str, Any]]
    remediation_required: bool
    pending_action_id: str | None
    approval_decision: str | None
    execution_result: dict[str, Any] | None
    verification_outcome: str | None
    verification_details: dict[str, Any] | None
    investigation_status: str
    final_report: dict[str, Any] | None
