"""Post-action health verification service using read-only MCP inspection."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.mcp.client import MCPClientAdapter
from app.models.remediation import RemediationApproval
from app.services.approval_service import append_audit


async def verify_recovery(
    *,
    mcp_client: MCPClientAdapter,
    db: Session,
    action_id: str,
    incident_id: uuid.UUID,
    thread_id: str,
    max_attempts: int = 4,
    delay_seconds: float = 3.0,
) -> dict[str, Any]:
    """Independently verify django_app, lab_postgres, and nginx health after remediation."""
    last_checks: dict[str, Any] = {}
    outcome = "NOT_RECOVERED"

    for attempt in range(1, max_attempts + 1):
        try:
            django_h = await mcp_client.call_tool(
                "get_service_health", {"service": "django_app"}, db=db, incident_id=incident_id
            )
            pg_h = await mcp_client.call_tool(
                "get_service_health", {"service": "lab_postgres"}, db=db, incident_id=incident_id
            )
            nginx_h = await mcp_client.call_tool(
                "get_service_health", {"service": "nginx"}, db=db, incident_id=incident_id
            )
        except Exception as exc:
            outcome = "VERIFICATION_FAILED"
            last_checks = {"error": str(exc), "attempt": attempt}
            break

        last_checks = {
            "attempt": attempt,
            "django_app": django_h,
            "lab_postgres": pg_h,
            "nginx": nginx_h,
        }

        d_ok = bool(django_h.get("overall_healthy"))
        p_ok = bool(pg_h.get("overall_healthy"))
        n_ok = bool(nginx_h.get("overall_healthy"))

        if d_ok and p_ok and n_ok:
            outcome = "RECOVERED"
            break
        if p_ok or n_ok:
            outcome = "PARTIALLY_RECOVERED" if d_ok else "NOT_RECOVERED"
        else:
            outcome = "NOT_RECOVERED"

        if attempt < max_attempts:
            await asyncio.sleep(delay_seconds)

    record = db.query(RemediationApproval).filter(RemediationApproval.action_id == action_id).first()
    if record is not None:
        record.verification_outcome = outcome
        record.verification_details = last_checks
        if outcome != "RECOVERED" and record.approval_status == "EXECUTED":
            record.approval_status = "VERIFICATION_FAILED"
        append_audit(
            db,
            action_id=action_id,
            incident_id=incident_id,
            thread_id=thread_id,
            event_type=f"POST_ACTION_{outcome}",
            actor="verification_service",
            details={"outcome": outcome, "attempt": last_checks.get("attempt")},
        )
        db.commit()

    return {"outcome": outcome, "checks": last_checks}
