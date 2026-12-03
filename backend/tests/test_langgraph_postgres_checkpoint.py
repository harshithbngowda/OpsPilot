import json
import uuid
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.assistant import get_orchestrator
from app.core.database import SessionLocal
from app.graph.orchestrator import MultiAgentOrchestrator
from app.main import app
from app.rag.embeddings import EmbeddingClient
from app.services.ollama_client import OllamaClient


@pytest.mark.asyncio
async def test_postgres_checkpointer_persistence_and_thread_isolation():
    ollama = OllamaClient(model="qwen2.5:3b")
    ollama.chat = AsyncMock(
        side_effect=[
            {"message": {"role": "assistant", "content": json.dumps({"incident_type": "documentation_query", "investigation_plan": ["Search"], "selected_agents": ["knowledge"]})}},
            {"message": {"role": "assistant", "content": json.dumps({"confirmed_observations": ["Thread A obs"], "root_cause_hypotheses": ["Thread A hyp"], "supporting_evidence": [], "confidence_level": "medium", "missing_information": [], "recommended_actions": []})}},
            {"message": {"role": "assistant", "content": json.dumps({"incident_type": "documentation_query", "investigation_plan": ["Search"], "selected_agents": ["knowledge"]})}},
            {"message": {"role": "assistant", "content": json.dumps({"confirmed_observations": ["Thread B obs"], "root_cause_hypotheses": ["Thread B hyp"], "supporting_evidence": [], "confidence_level": "high", "missing_information": [], "recommended_actions": []})}},
        ]
    )
    mcp = AsyncMock()
    embedder = EmbeddingClient()
    embedder.embed_text = AsyncMock(return_value=[0.0] * 768)

    db = SessionLocal()
    try:
        orch1 = MultiAgentOrchestrator(ollama_client=ollama, mcp_client=mcp, embedding_client=embedder)
        t_a = f"test-pg-a-{uuid.uuid4()}"
        t_b = f"test-pg-b-{uuid.uuid4()}"

        res_a = await orch1.investigate("Question A", db=db, thread_id=t_a)
        res_b = await orch1.investigate("Question B", db=db, thread_id=t_b)
        assert res_a.status == "completed"
        assert res_b.status == "completed"

        # Simulate backend restart with a brand new MultiAgentOrchestrator instance
        orch2 = MultiAgentOrchestrator(ollama_client=ollama, mcp_client=mcp, embedding_client=embedder)
        state_a = await orch2.get_checkpoint_state(thread_id=t_a)
        state_b = await orch2.get_checkpoint_state(thread_id=t_b)

        assert state_a is not None and state_b is not None
        assert state_a["root_cause_hypotheses"] == ["Thread A hyp"]
        assert state_b["root_cause_hypotheses"] == ["Thread B hyp"]
        assert state_a["thread_id"] != state_b["thread_id"]

        # Verify FastAPI GET /api/v1/assistant/investigations/{id} and /state
        app.dependency_overrides[get_orchestrator] = lambda: orch2
        client = TestClient(app)
        rec = client.get(f"/api/v1/assistant/investigations/{res_a.incident_id}")
        assert rec.status_code == 200
        assert rec.json()["thread_id"] == t_a

        st = client.get(f"/api/v1/assistant/investigations/{res_a.incident_id}/state")
        assert st.status_code == 200
        assert st.json()["thread_id"] == t_a
    finally:
        app.dependency_overrides.clear()
        db.close()
