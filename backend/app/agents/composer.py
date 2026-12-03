"""Final Response Composer: deterministically builds the structured incident report."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.graph.state import InvestigationState


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_composer(state: InvestigationState) -> dict[str, Any]:
    """Assemble the final evidence-backed incident report from validated graph state."""
    hypotheses = state.get("root_cause_hypotheses", [])
    observations = state.get("confirmed_observations", [])
    citations = list(dict.fromkeys(state.get("retrieved_document_citations", [])))
    services = list(dict.fromkeys(state.get("services_inspected", [])))
    tools_used = list(state.get("tools_used", []))
    errors = state.get("execution_errors", [])

    if hypotheses:
        summary = hypotheses[0]
    elif observations:
        summary = observations[0]
    elif errors:
        summary = f"Investigation encountered errors: {errors[0]}"
    else:
        summary = "Investigation completed with no anomalies reported."

    timeline = [
        *state.get("timeline", []),
        {
            "agent": "composer",
            "status": "completed",
            "timestamp": _utc_iso(),
            "detail": "Compiled final structured incident report.",
        },
    ]

    final_report = {
        "incident_id": state.get("incident_id"),
        "thread_id": state.get("thread_id"),
        "incident_type": state.get("incident_type", "unknown"),
        "incident_summary": summary,
        "investigation_timeline": timeline,
        "agents_involved": ["supervisor", *state.get("selected_agents", []), "rca", "composer"],
        "services_inspected": services,
        "infrastructure_observations": observations,
        "retrieved_documentation": citations,
        "root_cause_hypotheses": hypotheses,
        "supporting_evidence": state.get("supporting_evidence", []),
        "confidence_assessment": state.get("confidence_level", "low"),
        "recommended_next_steps": state.get("recommended_actions", []),
        "tools_executed": tools_used,
        "unresolved_questions": state.get("missing_information", []),
        "execution_errors": errors,
        "remediation_action_id": state.get("pending_action_id"),
        "approval_decision": state.get("approval_decision"),
        "execution_result": state.get("execution_result"),
        "verification_outcome": state.get("verification_outcome"),
        "verification_details": state.get("verification_details"),
    }

    outcome = state.get("verification_outcome")
    if outcome == "RECOVERED":
        final_status = "resolved"
    elif state.get("approval_decision") == "rejected":
        final_status = "rejected"
    elif outcome in ("NOT_RECOVERED", "PARTIALLY_RECOVERED", "VERIFICATION_FAILED"):
        final_status = "verification_failed"
    else:
        final_status = "completed" if not errors or observations or citations else "failed"

    return {
        "investigation_status": final_status,
        "final_report": final_report,
        "timeline": [
            {
                "agent": "composer",
                "status": "completed",
                "timestamp": _utc_iso(),
                "detail": "Compiled final structured incident report.",
            }
        ],
    }
