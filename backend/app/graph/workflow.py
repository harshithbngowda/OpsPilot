"""LangGraph StateGraph definition and conditional routing for OpsPilot."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.composer import run_composer
from app.agents.knowledge import run_knowledge
from app.agents.observability import run_observability
from app.agents.rca import run_rca
from app.agents.supervisor import run_supervisor
from app.graph.state import InvestigationState
from app.mcp.client import MCPClientAdapter
from app.rag.embeddings import EmbeddingClient
from app.services.ollama_client import OllamaClient


def route_after_supervisor(state: InvestigationState) -> str:
    """Route from Supervisor to Observability, Knowledge, or error composer."""
    next_agent = state.get("next_agent", "observability")
    if next_agent == "error":
        return "error"
    if next_agent == "knowledge":
        return "knowledge"
    return "observability"


def route_after_observability(state: InvestigationState) -> str:
    """Route from Observability to Knowledge (if selected) or directly to RCA."""
    if "knowledge" in state.get("selected_agents", []):
        return "knowledge"
    return "rca"


def build_investigation_graph(
    ollama: OllamaClient,
    mcp: MCPClientAdapter,
    embedder: EmbeddingClient,
    db: Session | None = None,
    checkpointer: Any = None,
):
    """Compile the OpsPilot LangGraph multi-agent StateGraph."""

    async def supervisor_node(state: InvestigationState) -> dict[str, Any]:
        return await run_supervisor(state, ollama=ollama)

    async def observability_node(state: InvestigationState) -> dict[str, Any]:
        return await run_observability(state, ollama=ollama, mcp=mcp, db=db)

    async def knowledge_node(state: InvestigationState) -> dict[str, Any]:
        return await run_knowledge(state, embedder=embedder, db=db)

    async def rca_node(state: InvestigationState) -> dict[str, Any]:
        return await run_rca(state, ollama=ollama)

    def composer_node(state: InvestigationState) -> dict[str, Any]:
        return run_composer(state)

    builder = StateGraph(InvestigationState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("observability", observability_node)
    builder.add_node("knowledge", knowledge_node)
    builder.add_node("rca", rca_node)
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
    builder.add_edge("rca", "composer")
    builder.add_edge("composer", END)

    return builder.compile(checkpointer=checkpointer)
