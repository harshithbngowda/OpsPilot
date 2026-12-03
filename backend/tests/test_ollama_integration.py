import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.ollama_live
def test_real_ollama_status_and_basic_prompt():
    client = TestClient(app)
    status_resp = client.get("/api/v1/llm/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["ollama_reachable"] is True
    assert status_data["model_available"] is True
    assert status_data["mcp_tools_count"] == 5

    # Healthy lab investigation
    inv_resp = client.post(
        "/api/v1/assistant/investigate",
        json={"question": "Check the status and health of django_app and tell me if it is healthy."},
    )
    assert inv_resp.status_code == 200
    data = inv_resp.json()
    assert data["status"] == "completed"
    assert data["assessment"] is not None
    assert len(data["tool_calls"]) >= 1
    assert any(tc["status"] == "success" for tc in data["tool_calls"])
    assert len(data["assessment"]["tools_used"]) >= 1
