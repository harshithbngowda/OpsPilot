from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rag.embeddings import EXPECTED_EMBEDDING_DIM, EmbeddingClient

RUNBOOKS_DIR = Path(__file__).resolve().parents[2] / "documents" / "runbooks"


@pytest.mark.ollama_live
@pytest.mark.asyncio
async def test_live_nomic_embed_text_dimension():
    embedder = EmbeddingClient()
    vec = await embedder.embed_text("Nginx 502 Bad Gateway upstream connection refused")
    assert len(vec) == EXPECTED_EMBEDDING_DIM


@pytest.mark.ollama_live
def test_live_rag_ingest_evaluate_and_end_to_end_investigation():
    client = TestClient(app)

    runbook_files = sorted(RUNBOOKS_DIR.glob("*.md"))
    assert len(runbook_files) == 4

    uploaded_ids: list[str] = []
    for path in runbook_files:
        resp = client.post(
            "/api/v1/documents/upload",
            files={"file": (path.name, path.read_bytes(), "text/markdown")},
            data={"source_reference": f"documents/runbooks/{path.name}"},
        )
        assert resp.status_code == 201
        uploaded_ids.append(resp.json()["document"]["id"])

    # Verify list & detail
    list_resp = client.get("/api/v1/documents?limit=20&offset=0")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 4

    # Semantic search evaluation
    eval_queries = [
        ("What causes Nginx to return 502 when Django is stopped?", "nginx-502-bad-gateway.md"),
        ("How do I troubleshoot a Django database connection failure?", "django-db-connection-failure.md"),
        ("How do I verify PostgreSQL availability?", "docker-container-healthchecks.md"),
        ("Why does Django exit during startup?", "django-startup-failures.md"),
    ]
    for query, expected_file in eval_queries:
        s_resp = client.post(
            "/api/v1/knowledge/search",
            json={"query": query, "top_k": 3, "similarity_threshold": 0.35},
        )
        assert s_resp.status_code == 200
        hits = s_resp.json()["hits"]
        assert len(hits) >= 1, f"Expected hits for: {query}"
        assert any(h["filename"] == expected_file for h in hits), (
            f"Expected {expected_file} in top hits for '{query}', got {[h['filename'] for h in hits]}"
        )

    # No-match query must return 0 hits at high threshold
    no_match = client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "How do I configure Kubernetes Istio Envoy mTLS ingress certificates?",
            "top_k": 3,
            "similarity_threshold": 0.65,
        },
    )
    assert no_match.status_code == 200
    assert no_match.json()["count"] == 0

    # End-to-end AI investigation combining MCP + search_runbooks
    inv = client.post(
        "/api/v1/assistant/investigate",
        json={
            "question": (
                "Check django_app status and search_runbooks for Nginx 502 Bad Gateway. "
                "Explain the observed status and cite the relevant runbook."
            )
        },
    )
    assert inv.status_code == 200
    inv_data = inv.json()
    assert inv_data["status"] == "completed"
    assert inv_data["assessment"] is not None
    assert "search_runbooks" in inv_data["assessment"]["tools_used"]
    assert len(inv_data["assessment"]["citations"]) >= 1
