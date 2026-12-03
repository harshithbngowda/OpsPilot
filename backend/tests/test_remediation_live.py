import subprocess

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app


def _run_lab(action: str) -> None:
    subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", r"d:\OpsPilot\scripts\lab.ps1", "-Action", action],
        check=True,
    )


@pytest.mark.ollama_live
def test_live_scenario_a_fault_502_approve_restart_and_verify_recovery():
    client = TestClient(app)
    _run_lab("fault-502")
    try:
        # Confirm 502 before investigation
        with httpx.Client(trust_env=False, timeout=5.0) as hc:
            assert hc.get("http://127.0.0.1:8080/health/").status_code == 502

        # 1. Start investigation -> pauses at human_approval interrupt()
        inv = client.post(
            "/api/v1/assistant/investigate",
            json={"question": "My Django application is returning 502. Investigate and fix it."},
        )
        assert inv.status_code == 200
        inv_data = inv.json()
        assert inv_data["status"] == "awaiting_approval"
        assert inv_data["pending_approval"] is not None
        action_id = inv_data["pending_approval"]["action_id"]
        assert inv_data["pending_approval"]["target_service"] == "django_app"

        # Confirm NO restart happened before approval
        with httpx.Client(trust_env=False, timeout=5.0) as hc:
            assert hc.get("http://127.0.0.1:8080/health/").status_code == 502

        # 2. Approve via API -> resumes LangGraph -> executes restart -> verifies health
        res = client.post(
            f"/api/v1/assistant/approvals/{action_id}/approve",
            json={"note": "Live Scenario A operator approval"},
        )
        assert res.status_code == 200
        res_data = res.json()
        assert res_data["approval"]["approval_status"] == "EXECUTED"
        assert res_data["verification_outcome"] == "RECOVERED"
        assert res_data["investigation_status"] == "resolved"

        # 3. Confirm replay is blocked
        replay = client.post(f"/api/v1/assistant/approvals/{action_id}/approve")
        assert replay.status_code == 409

        # 4. Confirm live health endpoint returns HTTP 200
        with httpx.Client(trust_env=False, timeout=5.0) as hc:
            h = hc.get("http://127.0.0.1:8080/health/")
            assert h.status_code == 200
            assert h.json()["status"] == "healthy"
    finally:
        _run_lab("restore")
