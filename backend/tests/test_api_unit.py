from fastapi.testclient import TestClient

from app.core.database import get_db
from app.main import app
from app.mcp.client import get_mcp_client


class FakeMCPClient:
    async def list_tools(self):
        return [{"name": "list_project_services", "description": "mock", "input_schema": {}}]

    async def call_tool(self, tool_name, arguments=None, db=None, incident_id=None):
        if arguments and arguments.get("service") == "bad_svc":
            return {"ok": False, "rejected": True, "error": "Service not allowed"}
        if tool_name == "get_container_status":
            return {"ok": False, "error": "Docker daemon unreachable"}
        return {"ok": True, "tool": tool_name}


def _override_db():
    yield None


def test_unit_rejected_service_returns_400():
    app.dependency_overrides[get_mcp_client] = lambda: FakeMCPClient()
    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        resp = client.get("/api/v1/infrastructure/services/bad_svc/status")
        assert resp.status_code == 400
        assert "not allowed" in resp.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()


def test_unit_unreachable_docker_returns_503():
    app.dependency_overrides[get_mcp_client] = lambda: FakeMCPClient()
    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        resp = client.get("/api/v1/infrastructure/services/django_app/status")
        assert resp.status_code == 503
        assert "unreachable" in resp.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
