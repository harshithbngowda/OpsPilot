"""Controlled infrastructure remediation executor (strictly isolated from LLM reasoning)."""

from __future__ import annotations

import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Any

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.models.remediation import RemediationApproval
from app.models.tool_execution import ToolExecution
from app.services.approval_service import (
    ALLOWED_CONTAINER,
    ALLOWED_PROJECT,
    ALLOWED_SERVICE,
    ApprovalConflictError,
    ApprovalError,
    ApprovalExpiredError,
    ApprovalIntegrityError,
    ApprovalNotFoundError,
    append_audit,
    utcnow,
    verify_record_integrity,
)

logger = logging.getLogger("opspilot.backend.executor")

LAB_COMPOSE_FILE = str(PROJECT_ROOT / "lab" / "docker-compose.yml")


def _run_docker_fixed(args: list[str], timeout: int = 30) -> subprocess.CompletedProcess[str]:
    """Execute a fixed-argument Docker command with shell=False and explicit timeout."""
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        shell=False,
        timeout=timeout,
        check=False,
    )


def _verify_lab_container_labels() -> tuple[bool, dict[str, Any]]:
    """Inspect opspilot-lab-django and verify its compose project and service labels."""
    try:
        proc = _run_docker_fixed(["inspect", ALLOWED_CONTAINER], timeout=15)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return False, {"error": f"Docker inspect failed: {exc}"}

    if proc.returncode != 0:
        return False, {"error": proc.stderr.strip() or f"Container '{ALLOWED_CONTAINER}' not found."}

    data = json.loads(proc.stdout)
    if not data:
        return False, {"error": "Empty docker inspect response."}

    info = data[0]
    labels = info.get("Config", {}).get("Labels", {})
    proj = labels.get("com.docker.compose.project")
    svc = labels.get("com.docker.compose.service")
    if proj != ALLOWED_PROJECT or svc != ALLOWED_SERVICE:
        return False, {
            "error": f"Container label mismatch: project={proj!r}, service={svc!r}",
        }
    return True, {"state": info.get("State", {}).get("Status"), "labels": {"project": proj, "service": svc}}


def execute_approved_restart(db: Session, action_id: str) -> dict[str, Any]:
    """Atomically claim an APPROVED proposal, re-validate it, and restart django_app."""
    record = db.query(RemediationApproval).filter(RemediationApproval.action_id == action_id).first()
    if record is None:
        raise ApprovalNotFoundError(f"Approval '{action_id}' not found.")

    # Verify expiry and payload integrity before claiming execution
    now = utcnow()
    expires = record.expires_at
    if expires.tzinfo is None:
        from datetime import timezone
        expires = expires.replace(tzinfo=timezone.utc)
    if now >= expires:
        raise ApprovalExpiredError(f"Approval '{action_id}' has expired.")

    verify_record_integrity(record)

    # Atomic single-use transition APPROVED -> EXECUTING
    res = db.execute(
        update(RemediationApproval)
        .where(
            RemediationApproval.action_id == action_id,
            RemediationApproval.approval_status == "APPROVED",
        )
        .values(approval_status="EXECUTING")
    )
    db.commit()
    if res.rowcount != 1:
        raise ApprovalConflictError(
            f"Approval '{action_id}' could not be claimed for execution (status={record.approval_status})."
        )

    db.refresh(record)
    start = time.perf_counter()

    # Re-verify container identity & labels via Docker
    labels_ok, label_info = _verify_lab_container_labels()
    if not labels_ok:
        duration_ms = int((time.perf_counter() - start) * 1000)
        exec_res = {"ok": False, "error": label_info.get("error")}
        record.approval_status = "EXECUTION_FAILED"
        record.executed_at = utcnow()
        record.execution_result = exec_res
        db.add(
            ToolExecution(
                incident_id=record.incident_id,
                tool_name="restart_approved_service",
                arguments={"service": ALLOWED_SERVICE, "action_id": action_id},
                status="error",
                is_write_action=True,
                duration_ms=duration_ms,
                result=exec_res,
                error_message=exec_res["error"],
            )
        )
        append_audit(
            db,
            action_id=action_id,
            incident_id=record.incident_id,
            thread_id=record.thread_id,
            event_type="EXECUTION_FAILED",
            actor="remediation_executor",
            details=exec_res,
        )
        db.commit()
        return exec_res

    # Execute fixed, server-controlled Docker Compose restart command
    try:
        proc = _run_docker_fixed(
            [
                "compose",
                "-p",
                ALLOWED_PROJECT,
                "-f",
                LAB_COMPOSE_FILE,
                "restart",
                ALLOWED_SERVICE,
            ],
            timeout=30,
        )
        duration_ms = int((time.perf_counter() - start) * 1000)
        ok = proc.returncode == 0
        exec_res = {
            "ok": ok,
            "action": "restart_approved_service",
            "project": ALLOWED_PROJECT,
            "service": ALLOWED_SERVICE,
            "container": ALLOWED_CONTAINER,
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "duration_ms": duration_ms,
        }
    except (subprocess.TimeoutExpired, OSError) as exc:
        duration_ms = int((time.perf_counter() - start) * 1000)
        ok = False
        exec_res = {"ok": False, "error": f"Restart command failed: {exc}", "duration_ms": duration_ms}

    record.approval_status = "EXECUTED" if ok else "EXECUTION_FAILED"
    record.executed_at = utcnow()
    record.execution_result = exec_res
    db.add(
        ToolExecution(
            incident_id=record.incident_id,
            tool_name="restart_approved_service",
            arguments={"service": ALLOWED_SERVICE, "action_id": action_id},
            status="success" if ok else "error",
            is_write_action=True,
            duration_ms=duration_ms,
            result=exec_res,
            error_message=None if ok else exec_res.get("error") or exec_res.get("stderr"),
        )
    )
    append_audit(
        db,
        action_id=action_id,
        incident_id=record.incident_id,
        thread_id=record.thread_id,
        event_type="ACTION_EXECUTED" if ok else "EXECUTION_FAILED",
        actor="remediation_executor",
        details=exec_res,
    )
    db.commit()
    return exec_res
