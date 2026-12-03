from fastapi.testclient import TestClient

from app.main import app


def test_backend_health_real_db_and_mcp():
    client = TestClient(app)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database_connected"] is True
    assert data["pgvector_enabled"] is True
    assert data["mcp_server_reachable"] is True
    assert data["mcp_tool_count"] == 5


def test_infrastructure_endpoints_and_audit_logging():
    client = TestClient(app)

    tools_resp = client.get("/api/v1/tools/available")
    assert tools_resp.status_code == 200
    assert len(tools_resp.json()) == 5

    services_resp = client.get("/api/v1/infrastructure/services")
    assert services_resp.status_code == 200
    assert services_resp.json()["ok"] is True

    status_resp = client.get("/api/v1/infrastructure/services/django_app/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["running"] is True

    logs_resp = client.get("/api/v1/infrastructure/services/django_app/logs?tail=5")
    assert logs_resp.status_code == 200
    assert logs_resp.json()["ok"] is True

    health_resp = client.get("/api/v1/infrastructure/services/django_app/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["overall_healthy"] is True

    bad_resp = client.get("/api/v1/infrastructure/services/evil_service/status")
    assert bad_resp.status_code == 400

    execs_resp = client.get("/api/v1/tools/executions?limit=10")
    assert execs_resp.status_code == 200
    execs = execs_resp.json()
    assert len(execs) >= 4
    assert any(e["tool_name"] == "get_container_status" and e["status"] == "denied" for e in execs)


def test_incident_crud_persistence():
    client = TestClient(app)
    create_resp = client.post(
        "/api/v1/incidents",
        json={
            "title": "Integration test 502 check",
            "description": "Verifying PostgreSQL incident persistence in Phase 2.",
            "severity": "high",
            "target_service": "django_app",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    incident_id = created["id"]

    list_resp = client.get("/api/v1/incidents")
    assert list_resp.status_code == 200
    assert any(item["id"] == incident_id for item in list_resp.json())

    detail_resp = client.get(f"/api/v1/incidents/{incident_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["title"] == "Integration test 502 check"
