import json
import threading
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.v1.assistant import get_orchestrator
from app.core.database import SessionLocal
from app.graph.orchestrator import MultiAgentOrchestrator
from app.main import app
from app.models.incident import Incident
from app.models.remediation import RemediationApproval
from app.rag.embeddings import EmbeddingClient
from app.services.approval_service import (
    ALLOWED_ACTION,
    ALLOWED_CONTAINER,
    ALLOWED_PROJECT,
    ALLOWED_SERVICE,
    ApprovalConflictError,
    ApprovalExpiredError,
    ApprovalIntegrityError,
    claim_approval_decision,
    create_approval_proposal,
)
from app.services.ollama_client import OllamaClient


def _seed_incident(db, thread_id: str | None = None) -> Incident:
    inc = Incident(
        title="Test 502 incident",
        description="Django stopped",
        status="investigating",
        severity="high",
        thread_id=thread_id or f"thr-{uuid.uuid4()}",
    )
    db.add(inc)
    db.commit()
    db.refresh(inc)
    return inc


@pytest.mark.parametrize("bad_service", ["lab_postgres", "nginx", "unrelated_container", ""])
def test_scenario_f_unauthorized_service_rejected(bad_service: str):
    db = SessionLocal()
    try:
        inc = _seed_incident(db)
        with pytest.raises(ApprovalIntegrityError):
            create_approval_proposal(
                db,
                incident_id=inc.id,
                thread_id=inc.thread_id,
                action_type=ALLOWED_ACTION,
                target_project=ALLOWED_PROJECT,
                target_service=bad_service,
                target_container=ALLOWED_CONTAINER,
                action_description="Restart",
                justification="Test",
                supporting_evidence=[],
                risk_level="low",
                expected_result="Healthy",
            )
    finally:
        db.close()


def test_scenario_c_expired_approval_denied():
    db = SessionLocal()
    try:
        inc = _seed_incident(db)
        prop = create_approval_proposal(
            db,
            incident_id=inc.id,
            thread_id=inc.thread_id,
            action_type=ALLOWED_ACTION,
            target_project=ALLOWED_PROJECT,
            target_service=ALLOWED_SERVICE,
            target_container=ALLOWED_CONTAINER,
            action_description="Restart django_app",
            justification="Expired test",
            supporting_evidence=[],
            risk_level="low",
            expected_result="Healthy",
            expiry_minutes=-1,
        )
        with pytest.raises(ApprovalExpiredError):
            claim_approval_decision(db, action_id=prop.action_id, approved=True)
        db.refresh(prop)
        assert prop.approval_status == "EXPIRED"
    finally:
        db.close()


def test_scenario_e_modified_payload_rejected():
    db = SessionLocal()
    try:
        inc = _seed_incident(db)
        prop = create_approval_proposal(
            db,
            incident_id=inc.id,
            thread_id=inc.thread_id,
            action_type=ALLOWED_ACTION,
            target_project=ALLOWED_PROJECT,
            target_service=ALLOWED_SERVICE,
            target_container=ALLOWED_CONTAINER,
            action_description="Restart django_app",
            justification="Tamper test",
            supporting_evidence=[],
            risk_level="low",
            expected_result="Healthy",
        )
        # Simulate tampering with target_container after proposal creation
        prop.target_container = "opspilot-lab-postgres"
        db.commit()

        with pytest.raises(ApprovalIntegrityError):
            claim_approval_decision(db, action_id=prop.action_id, approved=True)
    finally:
        db.close()


def test_scenario_i_concurrent_approval_only_one_wins():
    db = SessionLocal()
    try:
        inc = _seed_incident(db)
        prop = create_approval_proposal(
            db,
            incident_id=inc.id,
            thread_id=inc.thread_id,
            action_type=ALLOWED_ACTION,
            target_project=ALLOWED_PROJECT,
            target_service=ALLOWED_SERVICE,
            target_container=ALLOWED_CONTAINER,
            action_description="Restart django_app",
            justification="Concurrency test",
            supporting_evidence=[],
            risk_level="low",
            expected_result="Healthy",
        )
        action_id = prop.action_id
    finally:
        db.close()

    results: list[str] = []
    lock = threading.Lock()

    def worker():
        s = SessionLocal()
        try:
            claim_approval_decision(s, action_id=action_id, approved=True)
            with lock:
                results.append("won")
        except ApprovalConflictError:
            with lock:
                results.append("conflict")
        finally:
            s.close()

    t1 = threading.Thread(target=worker)
    t2 = threading.Thread(target=worker)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert results.count("won") == 1
    assert results.count("conflict") == 1


@pytest.mark.asyncio
async def test_scenarios_b_d_g_h_interrupt_resume_reject_replay_and_restart():
    def _make_mock_ollama():
        ollama = OllamaClient(model="qwen2.5:3b")
        ollama.chat = AsyncMock(
            side_effect=[
                # Supervisor
                {"message": {"role": "assistant", "content": json.dumps({"incident_type": "infrastructure_incident", "investigation_plan": ["Check django_app"], "selected_agents": ["observability", "knowledge"]})}},
                # Observability tool call
                {"message": {"role": "assistant", "tool_calls": [{"function": {"name": "get_service_health", "arguments": {"service": "django_app"}}}]}},
                # Observability stop
                {"message": {"role": "assistant", "content": "django_app stopped (502)."}},
                # RCA
                {"message": {"role": "assistant", "content": json.dumps({"confirmed_observations": ["django_app stopped"], "root_cause_hypotheses": ["django_app exited"], "supporting_evidence": ["502"], "confidence_level": "high", "missing_information": [], "recommended_actions": []})}},
            ]
        )
        return ollama

    mcp = AsyncMock()
    mcp.list_tools.return_value = [{"name": "get_service_health", "description": "h", "input_schema": {"type": "object", "properties": {"service": {"type": "string"}}}}]
    mcp.call_tool.return_value = {"ok": True, "service": "django_app", "overall_healthy": False, "container_running": False, "http_check": {"status_code": 502}}

    embedder = EmbeddingClient()
    embedder.embed_text = AsyncMock(return_value=[0.0] * 768)

    db = SessionLocal()
    try:
        # Scenario B: Rejected recovery
        orch1 = MultiAgentOrchestrator(_make_mock_ollama(), mcp, embedder)
        inv_b = await orch1.investigate("Django 502", db=db, thread_id=f"thr-b-{uuid.uuid4()}")
        assert inv_b.status == "awaiting_approval"
        assert inv_b.pending_approval is not None
        act_b = inv_b.pending_approval.action_id

        with patch("app.graph.workflow.execute_approved_restart") as mock_exec:
            rej = await orch1.resume_after_decision(action_id=act_b, approved=False, db=db, note="Reject test")
            mock_exec.assert_not_called()
        assert rej.approval.approval_status == "REJECTED"
        assert rej.investigation_status == "rejected"

        # Scenario H + D + G: Backend restart while awaiting approval, verification failure, and replay protection
        orch2 = MultiAgentOrchestrator(_make_mock_ollama(), mcp, embedder)
        thr_h = f"thr-h-{uuid.uuid4()}"
        inv_h = await orch2.investigate("Django 502", db=db, thread_id=thr_h)
        assert inv_h.status == "awaiting_approval"
        act_h = inv_h.pending_approval.action_id

        # Simulate backend restart with brand-new orchestrator instance
        orch_restarted = MultiAgentOrchestrator(_make_mock_ollama(), mcp, embedder)
        app.dependency_overrides[get_orchestrator] = lambda: orch_restarted
        client = TestClient(app)

        pend = client.get("/api/v1/assistant/approvals/pending")
        assert pend.status_code == 200
        assert any(p["action_id"] == act_h for p in pend.json())

        # Scenario G: execute succeeds, but verify_recovery returns NOT_RECOVERED
        with (
            patch("app.graph.workflow.execute_approved_restart", return_value={"ok": True}) as mock_exec,
            patch("app.graph.workflow.verify_recovery", AsyncMock(return_value={"outcome": "NOT_RECOVERED", "checks": {"django_app": {"overall_healthy": False}}})),
        ):
            app_resp = client.post(f"/api/v1/assistant/approvals/{act_h}/approve", json={"note": "Approved after restart"})
            mock_exec.assert_called_once()
        assert app_resp.status_code == 200
        assert app_resp.json()["verification_outcome"] == "NOT_RECOVERED"
        assert app_resp.json()["investigation_status"] == "verification_failed"

        # Scenario D: Replay protection -> second approval returns 409 Conflict
        replay = client.post(f"/api/v1/assistant/approvals/{act_h}/approve")
        assert replay.status_code == 409
    finally:
        app.dependency_overrides.clear()
        db.close()
