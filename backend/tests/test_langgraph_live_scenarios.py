import subprocess
import time

import pytest
from fastapi.testclient import TestClient

from app.main import app


def _run_lab(action: str) -> None:
    subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", r"d:\OpsPilot\scripts\lab.ps1", "-Action", action],
        check=True,
    )


@pytest.mark.ollama_live
def test_live_langgraph_five_scenarios():
    client = TestClient(app)

    # Scenario A: Healthy application
    t0 = time.perf_counter()
    r_a = client.post(
        "/api/v1/assistant/investigate",
        json={"question": "Check whether my Django application is healthy."},
    )
    lat_a = round(time.perf_counter() - t0, 2)
    assert r_a.status_code == 200
    d_a = r_a.json()
    assert d_a["status"] == "completed"
    assert "observability" in d_a["agents_involved"]
    assert len(d_a["tool_calls"]) >= 1
    print(f"\n[Scenario A - Healthy] latency={lat_a}s agents={d_a['agents_involved']} tools={d_a['assessment']['tools_used']}")

    # Scenario B: Nginx 502 failure
    _run_lab("fault-502")
    try:
        t0 = time.perf_counter()
        r_b = client.post(
            "/api/v1/assistant/investigate",
            json={"question": "My application is showing 502 Bad Gateway. Investigate the problem."},
        )
        lat_b = round(time.perf_counter() - t0, 2)
        assert r_b.status_code == 200
        d_b = r_b.json()
        assert d_b["status"] == "completed"
        assert "observability" in d_b["agents_involved"]
        assert "knowledge" in d_b["agents_involved"]
        assert len(d_b["assessment"]["citations"]) >= 1
        print(f"[Scenario B - 502] latency={lat_b}s agents={d_b['agents_involved']} citations={d_b['assessment']['citations']}")
        print(f"  summary={d_b['assessment']['incident_summary']}")
    finally:
        _run_lab("restore")

    # Scenario C: Database connection failure
    _run_lab("fault-db-stop")
    try:
        t0 = time.perf_counter()
        r_c = client.post(
            "/api/v1/assistant/investigate",
            json={"question": "My Django app is failing health checks with database errors. Investigate."},
        )
        lat_c = round(time.perf_counter() - t0, 2)
        assert r_c.status_code == 200
        d_c = r_c.json()
        assert d_c["status"] == "completed"
        assert "observability" in d_c["agents_involved"]
        assert "knowledge" in d_c["agents_involved"]
        print(f"[Scenario C - DB Stop] latency={lat_c}s agents={d_c['agents_involved']} citations={d_c['assessment']['citations']}")
        print(f"  summary={d_c['assessment']['incident_summary']}")
    finally:
        _run_lab("restore")

    # Scenario D: Documentation-only question
    t0 = time.perf_counter()
    r_d = client.post(
        "/api/v1/assistant/investigate",
        json={"question": "Explain the steps in the Django database troubleshooting runbook."},
    )
    lat_d = round(time.perf_counter() - t0, 2)
    assert r_d.status_code == 200
    d_d = r_d.json()
    assert d_d["status"] == "completed"
    assert "knowledge" in d_d["agents_involved"]
    assert len(d_d["assessment"]["citations"]) >= 1
    print(f"[Scenario D - Doc Only] latency={lat_d}s agents={d_d['agents_involved']} citations={d_d['assessment']['citations']}")

    # Scenario E: No supporting documentation
    t0 = time.perf_counter()
    r_e = client.post(
        "/api/v1/assistant/investigate",
        json={"question": "How do I configure Kubernetes Istio Envoy mTLS ingress certificates?"},
    )
    lat_e = round(time.perf_counter() - t0, 2)
    assert r_e.status_code == 200
    d_e = r_e.json()
    assert d_e["status"] == "completed"
    assert d_e["assessment"]["citations"] == []
    print(f"[Scenario E - No Match] latency={lat_e}s agents={d_e['agents_involved']} citations={d_e['assessment']['citations']}")

    # Verify checkpoint state endpoint for Scenario B
    st_b = client.get(f"/api/v1/assistant/investigations/{d_b['incident_id']}/state")
    assert st_b.status_code == 200
    assert st_b.json()["thread_id"] == d_b["thread_id"]
