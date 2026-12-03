"""Remediation Agent: evaluates justification and proposes allow-listed actions."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.graph.state import InvestigationState
from app.services.approval_service import (
    ALLOWED_ACTION,
    ALLOWED_CONTAINER,
    ALLOWED_PROJECT,
    ALLOWED_SERVICE,
    create_approval_proposal,
)


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_django_restart_justified(state: InvestigationState) -> tuple[bool, str, list[str]]:
    """Determine from real observations whether restarting django_app is justified."""
    findings = state.get("observability_findings", [])
    django_unhealthy = False
    postgres_down = False
    evidence: list[str] = []

    for f in findings:
        res = f.get("result") or {}
        svc = res.get("service")
        if svc == "lab_postgres" and (res.get("overall_healthy") is False or res.get("running") is False):
            postgres_down = True
            evidence.append("lab_postgres observed unhealthy/stopped")
        if svc == "django_app":
            if res.get("overall_healthy") is False or res.get("running") is False:
                django_unhealthy = True
                evidence.append(f"django_app observed unhealthy (running={res.get('container_running', res.get('running'))})")
            http = res.get("http_check") or {}
            if isinstance(http, dict) and http.get("status_code") in (500, 502, 503):
                django_unhealthy = True
                evidence.append(f"django_app HTTP check returned {http.get('status_code')}")
        for s in res.get("services", []):
            if isinstance(s, dict):
                if s.get("service") == "lab_postgres" and s.get("state") != "running":
                    postgres_down = True
                if s.get("service") == "django_app" and s.get("state") != "running":
                    django_unhealthy = True
                    evidence.append(f"list_project_services: django_app state={s.get('state')}")

    if postgres_down:
        return False, "lab_postgres is down; automated database repair is prohibited.", evidence
    if django_unhealthy:
        return (
            True,
            "django_app is stopped or failing health checks while lab_postgres is healthy; restarting django_app is safe and allow-listed.",
            evidence,
        )
    return False, "No unhealthy allow-listed service requiring restart was observed.", evidence


def run_remediation_propose(
    state: InvestigationState,
    db: Session | None = None,
) -> dict[str, Any]:
    """Propose and persist an allow-listed remediation action if justified by evidence."""
    if state.get("pending_action_id"):
        # Idempotent if graph re-enters node
        return {"remediation_required": True, "pending_action_id": state["pending_action_id"]}

    justified, reason, evidence = _is_django_restart_justified(state)
    if not justified or db is None:
        return {
            "remediation_required": False,
            "pending_action_id": None,
            "timeline": [
                {
                    "agent": "remediation",
                    "status": "skipped",
                    "timestamp": _utc_iso(),
                    "detail": reason if db is not None else "Database session unavailable.",
                }
            ],
        }

    incident_uuid = uuid.UUID(str(state["incident_id"]))
    combined_evidence = list(dict.fromkeys([*evidence, *state.get("supporting_evidence", [])]))[:10]
    record = create_approval_proposal(
        db=db,
        incident_id=incident_uuid,
        thread_id=str(state["thread_id"]),
        action_type=ALLOWED_ACTION,
        target_project=ALLOWED_PROJECT,
        target_service=ALLOWED_SERVICE,
        target_container=ALLOWED_CONTAINER,
        action_description="Restart the allow-listed opspilot-lab-django (django_app) container.",
        justification=reason,
        supporting_evidence=combined_evidence,
        risk_level="low",
        expected_result="django_app starts cleanly and http://127.0.0.1:8080/health/ returns HTTP 200.",
    )

    return {
        "remediation_required": True,
        "pending_action_id": record.action_id,
        "investigation_status": "awaiting_approval",
        "timeline": [
            {
                "agent": "remediation",
                "status": "awaiting_approval",
                "timestamp": _utc_iso(),
                "detail": f"Proposed {ALLOWED_ACTION} on {ALLOWED_SERVICE} (action_id={record.action_id}).",
            }
        ],
    }
