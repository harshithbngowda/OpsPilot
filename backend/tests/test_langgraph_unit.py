import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from langgraph.checkpoint.memory import MemorySaver

from app.agents.composer import run_composer
from app.agents.supervisor import run_supervisor
from app.graph.orchestrator import MultiAgentOrchestrator
from app.graph.workflow import build_investigation_graph, route_after_observability, route_after_supervisor
from app.rag.embeddings import EmbeddingClient
from app.services.ollama_client import OllamaClient, OllamaUnavailableError


FAKE_MCP_TOOLS = [
    {"name": "list_project_services", "description": "List", "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_service_health", "description": "Health", "input_schema": {"type": "object", "properties": {"service": {"type": "string"}}}},
]


def test_conditional_routing_helpers():
    assert route_after_supervisor({"next_agent": "observability"}) == "observability"
    assert route_after_supervisor({"next_agent": "knowledge"}) == "knowledge"
    assert route_after_supervisor({"next_agent": "error"}) == "error"
    assert route_after_observability({"selected_agents": ["observability", "knowledge"]}) == "knowledge"
    assert route_after_observability({"selected_agents": ["observability"]}) == "rca"


@pytest.mark.asyncio
async def test_supervisor_handles_ollama_unavailable():
    ollama = OllamaClient(model="qwen2.5:3b")
    ollama.chat = AsyncMock(side_effect=OllamaUnavailableError("Ollama offline"))
    res = await run_supervisor({"user_request": "Why is django down?"}, ollama=ollama)
    assert res["next_agent"] == "error"
    assert res["investigation_status"] == "failed"


@pytest.mark.asyncio
async def test_documentation_only_skips_observability_agent():
    ollama = OllamaClient(model="qwen2.5:3b")
    ollama.chat = AsyncMock(
        side_effect=[
            # Supervisor selects knowledge only
            {
                "message": {
                    "role": "assistant",
                    "content": json.dumps({
                        "incident_type": "documentation_query",
                        "investigation_plan": ["Search runbooks"],
                        "selected_agents": ["knowledge"],
                    }),
                }
            },
            # RCA
            {
                "message": {
                    "role": "assistant",
                    "content": json.dumps({
                        "confirmed_observations": ["Runbook steps retrieved."],
                        "root_cause_hypotheses": ["Documentation request answered from runbooks."],
                        "supporting_evidence": ["django-db-connection-failure.md"],
                        "confidence_level": "high",
                        "missing_information": [],
                        "recommended_actions": [],
                    }),
                }
            },
        ]
    )

    mcp = AsyncMock()
    mcp.list_tools.return_value = FAKE_MCP_TOOLS

    embedder = EmbeddingClient()
    embedder.embed_text = AsyncMock(return_value=[0.0] * 768)

    db = MagicMock()
    db.execute.return_value.all.return_value = []

    saver = MemorySaver()
    graph = build_investigation_graph(
        ollama=ollama,
        mcp=mcp,
        embedder=embedder,
        db=db,
        checkpointer=saver,
    )
    final_state = await graph.ainvoke(
        {"incident_id": "00000000-0000-0000-0000-000000000001", "thread_id": "t-doc", "user_request": "Explain the DB runbook"},
        config={"configurable": {"thread_id": "t-doc"}},
    )

    mcp.call_tool.assert_not_called()
    agents_ran = [t["agent"] for t in final_state["timeline"]]
    assert agents_ran == ["supervisor", "knowledge", "rca", "remediation", "composer"]
    assert final_state["final_report"]["incident_type"] == "documentation_query"


@pytest.mark.asyncio
async def test_full_multi_agent_coordination_and_checkpoint_resume():
    ollama = OllamaClient(model="qwen2.5:3b")
    ollama.chat = AsyncMock(
        side_effect=[
            # Supervisor
            {
                "message": {
                    "role": "assistant",
                    "content": json.dumps({
                        "incident_type": "infrastructure_incident",
                        "investigation_plan": ["Check django_app health", "Search 502 runbook", "Correlate"],
                        "selected_agents": ["observability", "knowledge"],
                    }),
                }
            },
            # Observability tool call
            {
                "message": {
                    "role": "assistant",
                    "tool_calls": [{"function": {"name": "get_service_health", "arguments": {"service": "django_app"}}}],
                }
            },
            # Observability stop
            {"message": {"role": "assistant", "content": "django_app is stopped and returning 502."}},
            # RCA
            {
                "message": {
                    "role": "assistant",
                    "content": json.dumps({
                        "confirmed_observations": ["django_app container_running=false, HTTP 502"],
                        "root_cause_hypotheses": ["django_app container is stopped causing Nginx 502"],
                        "supporting_evidence": ["get_service_health returned 502"],
                        "confidence_level": "high",
                        "missing_information": [],
                        "recommended_actions": [
                            {
                                "action": "restart_approved_service",
                                "target_service": "django_app",
                                "rationale": "Restore upstream WSGI service",
                                "risk": "low",
                            }
                        ],
                    }),
                }
            },
        ]
    )

    mcp = AsyncMock()
    mcp.list_tools.return_value = FAKE_MCP_TOOLS
    mcp.call_tool.return_value = {
        "ok": True,
        "service": "django_app",
        "overall_healthy": True,
        "container_running": True,
        "http_check": {"status_code": 200},
    }

    embedder = EmbeddingClient()
    embedder.embed_text = AsyncMock(return_value=[0.0] * 768)

    db = MagicMock()
    db.get.return_value = None
    db.execute.return_value.all.return_value = []

    saver = MemorySaver()
    orch = MultiAgentOrchestrator(ollama_client=ollama, mcp_client=mcp, embedding_client=embedder)
    import uuid
    fake_id = uuid.uuid4()
    db.refresh.side_effect = lambda obj: setattr(obj, "id", fake_id)
    res = await orch.investigate(
        question="My app is returning 502",
        db=db,
        incident_id=fake_id,
        thread_id="t-502-unit",
        checkpointer_override=saver,
    )

    assert res.status == "completed"
    assert res.agents_involved == ["supervisor", "observability", "knowledge", "rca", "composer"]
    assert res.assessment is not None
    assert res.assessment.confidence_level == "high"
    assert "django_app" in res.assessment.identified_services

    # Verify checkpoint state retrieval
    saved = await orch.get_checkpoint_state(thread_id="t-502-unit", checkpointer_override=saver)
    assert saved is not None
    assert saved["thread_id"] == "t-502-unit"
    assert saved["investigation_status"] == "completed"


def test_composer_builds_all_required_report_fields():
    out = run_composer({
        "incident_id": "inc-1",
        "thread_id": "thr-1",
        "incident_type": "health_check",
        "selected_agents": ["observability"],
        "services_inspected": ["django_app"],
        "confirmed_observations": ["django_app healthy"],
        "retrieved_document_citations": [],
        "root_cause_hypotheses": ["Service is healthy"],
        "supporting_evidence": ["HTTP 200"],
        "confidence_level": "high",
        "recommended_actions": [],
        "tools_used": ["get_service_health"],
        "missing_information": [],
        "execution_errors": [],
        "timeline": [],
    })
    report = out["final_report"]
    for key in [
        "incident_summary",
        "investigation_timeline",
        "agents_involved",
        "services_inspected",
        "infrastructure_observations",
        "retrieved_documentation",
        "root_cause_hypotheses",
        "supporting_evidence",
        "confidence_assessment",
        "recommended_next_steps",
        "tools_executed",
        "unresolved_questions",
    ]:
        assert key in report
