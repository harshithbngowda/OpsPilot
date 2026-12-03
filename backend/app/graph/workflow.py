"""LangGraph StateGraph definition with human-in-the-loop interrupt/resume for OpsPilot."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from sqlalchemy.orm import Session

from app.agents.composer import run_composer
from app.agents.knowledge import run_knowledge
from app.agents.observability import run_observability
from app.agents.rca import run_rca
from app.agents.remediation import run_remediation_propose
from app.agents.supervisor import run_supervisor
from app.graph.state import InvestigationState
from app.mcp.client import MCPClientAdapter
from app.rag.embeddings import EmbeddingClient
from app.services.ollama_client import OllamaClient
from app.services.remediation_executor import execute_approved_restart
from app.services.verification_service import verify_recovery


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def route_after_supervisor(state: InvestigationState) -> str:
    next_agent = state.get("next_agent", "observability")
    if next_agent == "error":
        return "error"
    if next_agent == "knowledge":
        return "knowledge"
    return "observability"


def route_after_observability(state: InvestigationState) -> str:
    if "knowledge" in state.get("selected_agents", []):
        return "knowledge"
    return "rca"


def route_after_remediation(state: InvestigationState) -> str:
    if state.get("remediation_required") and state.get("pending_action_id"):
        return "human_approval"
    return "composer"


def route_after_approval(state: InvestigationState) -> str:
    if state.get("approval_decision") == "approved":
        return "execute_remediation"
    return "composer"


def build_investigation_graph(
    ollama: OllamaClient,
    mcp: MCPClientAdapter,
    embedder: EmbeddingClient,
    db: Session | None = None,
    checkpointer: Any = None,
):
    """Compile the OpsPilot LangGraph multi-agent StateGraph with approval checkpoint."""

    async def supervisor_node(state: InvestigationState) -> dict[str, Any]:
        return await run_supervisor(state, ollama=ollama)

    async def observability_node(state: InvestigationState) -> dict[str, Any]:
        return await run_observability(state, ollama=ollama, mcp=mcp, db=db)

    async def knowledge_node(state: InvestigationState) -> dict[str, Any]:
        return await run_knowledge(state, embedder=embedder, db=db)

    async def rca_node(state: InvestigationState) -> dict[str, Any]:
        return await run_rca(state, ollama=ollama)

    def remediation_propose_node(state: InvestigationState) -> dict[str, Any]:
        return run_remediation_propose(state, db=db)

    def human_approval_node(state: InvestigationState) -> dict[str, Any]:
        payload = interrupt(
            {
                "action_id": state.get("pending_action_id"),
                "target_service": "django_app",
                "action_type": "restart_approved_service",
            }
        )
        decision = "rejected"
        if isinstance(payload, dict):
            decision = str(payload.get("decision", "rejected"))
        return {
            "approval_decision": decision,
            "timeline": [
                {
                    "agent": "human_approval",
                    "status": decision,
                    "timestamp": _utc_iso(),
                    "detail": f"Human decision recorded: {decision}",
                }
            ],
        }

    def execute_remediation_node(state: InvestigationState) -> dict[str, Any]:
        action_id = str(state["pending_action_id"])
        if db is None:
            return {
                "execution_result": {"ok": False, "error": "Database unavailable"},
                "execution_errors": ["Database unavailable for remediation execution."],
            }
        try:
            res = execute_approved_restart(db=db, action_id=action_id)
        except Exception as exc:
            res = {"ok": False, "error": str(exc)}
        return {
            "execution_result": res,
            "tools_used": ["restart_approved_service"] if res.get("ok") else [],
            "timeline": [
                {
                    "agent": "executor",
                    "status": "completed" if res.get("ok") else "failed",
                    "timestamp": _utc_iso(),
                    "detail": f"restart_approved_service on django_app: ok={res.get('ok')}",
                }
            ],
        }

    async def verify_recovery_node(state: InvestigationState) -> dict[str, Any]:
        action_id = str(state["pending_action_id"])
        incident_uuid = uuid.UUID(str(state["incident_id"]))
        thread_id = str(state["thread_id"])
        if db is None:
            return {"verification_outcome": "VERIFICATION_FAILED", "verification_details": {"error": "No DB"}}

        res = await verify_recovery(
            mcp_client=mcp,
            db=db,
            action_id=action_id,
            incident_id=incident_uuid,
            thread_id=thread_id,
        )
        return {
            "verification_outcome": res["outcome"],
            "verification_details": res["checks"],
            "timeline": [
                {
                    "agent": "verification",
                    "status": res["outcome"].lower(),
                    "timestamp": _utc_iso(),
                    "detail": f"Post-action verification outcome: {res['outcome']}",
                }
            ],
        }

    def composer_node(state: InvestigationState) -> dict[str, Any]:
        return run_composer(state)

    builder = StateGraph(InvestigationState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("observability", observability_node)
    builder.add_node("knowledge", knowledge_node)
    builder.add_node("rca", rca_node)
    builder.add_node("remediation_propose", remediation_propose_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("execute_remediation", execute_remediation_node)
    builder.add_node("verify_recovery", verify_recovery_node)
    builder.add_node("composer", composer_node)

    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "observability": "observability",
            "knowledge": "knowledge",
            "error": "composer",
        },
    )
    builder.add_conditional_edges(
        "observability",
        route_after_observability,
        {
            "knowledge": "knowledge",
            "rca": "rca",
        },
    )
    builder.add_edge("knowledge", "rca")
    builder.add_edge("rca", "remediation_propose")
    builder.add_conditional_edges(
        "remediation_propose",
        route_after_remediation,
        {
            "human_approval": "human_approval",
            "composer": "composer",
        },
    )
    builder.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "execute_remediation": "execute_remediation",
            "composer": "composer",
        },
    )
    builder.add_edge("execute_remediation", "verify_recovery")
    builder.add_edge("verify_recovery", "composer")
    builder.add_edge("composer", END)

    return builder.compile(checkpointer=checkpointer)
