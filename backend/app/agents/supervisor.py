"""Supervisor Agent: classifies incident, plans investigation, and routes specialists."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.graph.state import InvestigationState
from app.services.ollama_client import OllamaClient, OllamaError

logger = logging.getLogger("opspilot.agents.supervisor")

SUPERVISOR_PROMPT = """You are the OpsPilot Supervisor Agent (Incident Coordinator).
Your job is to classify the user's request, create a concise investigation plan, and select which specialist agents must run.

Available specialist agents:
- "observability": Inspects live Docker containers, service health, logs, and dependencies via read-only MCP tools.
- "knowledge": Searches operational runbooks and technical docs via RAG.

Routing rules:
- For live infrastructure incidents, errors (e.g. 502, 500, 503, DB failure), or service health checks: select BOTH ["observability", "knowledge"].
- Only if the user explicitly asks purely about documentation/runbooks without asking to check live infrastructure: select ["knowledge"].
- Never invent infrastructure observations. Return valid JSON matching SupervisorPlan."""


class SupervisorPlan(BaseModel):
    incident_type: Literal["infrastructure_incident", "health_check", "documentation_query"]
    investigation_plan: list[str] = Field(min_length=1, max_length=5)
    selected_agents: list[Literal["observability", "knowledge"]] = Field(min_length=1)


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_supervisor(
    state: InvestigationState,
    ollama: OllamaClient,
) -> dict[str, Any]:
    """Classify the request and produce the investigation plan and specialist routing."""
    user_request = state["user_request"]
    messages = [
        {"role": "system", "content": SUPERVISOR_PROMPT},
        {"role": "user", "content": user_request},
    ]

    plan: SupervisorPlan | None = None
    errors: list[str] = []

    try:
        resp = await ollama.chat(
            messages=messages,
            tools=None,
            format_schema=SupervisorPlan.model_json_schema(),
        )
        raw = str(resp["message"].get("content", "")).strip()
        plan = SupervisorPlan.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        logger.warning("Supervisor structured plan failed validation, using safe default: %s", exc)
        errors.append(f"Supervisor fallback used due to validation error: {exc}")
    except OllamaError as exc:
        logger.error("Supervisor Ollama call failed: %s", exc)
        return {
            "incident_type": "unknown",
            "investigation_plan": ["Abort: local LLM unavailable"],
            "selected_agents": [],
            "next_agent": "error",
            "investigation_status": "failed",
            "execution_errors": [str(exc)],
            "timeline": [{"agent": "supervisor", "status": "failed", "timestamp": _utc_iso(), "detail": str(exc)}],
        }

    if plan is None:
        plan = SupervisorPlan(
            incident_type="infrastructure_incident",
            investigation_plan=[
                "Inspect live Docker services and health via Observability Agent",
                "Search operational runbooks via Knowledge Agent",
                "Correlate evidence via Root Cause Analysis Agent",
            ],
            selected_agents=["observability", "knowledge"],
        )

    next_agent = "observability" if "observability" in plan.selected_agents else "knowledge"
    return {
        "incident_type": plan.incident_type,
        "investigation_plan": plan.investigation_plan,
        "selected_agents": list(plan.selected_agents),
        "next_agent": next_agent,
        "investigation_status": "investigating",
        "execution_errors": errors,
        "timeline": [
            {
                "agent": "supervisor",
                "status": "completed",
                "timestamp": _utc_iso(),
                "detail": f"Classified as {plan.incident_type}; routed to {plan.selected_agents}",
            }
        ],
    }
