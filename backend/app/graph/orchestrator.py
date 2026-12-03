"""Multi-agent orchestrator service with PostgreSQL checkpoint persistence."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.graph.checkpointer import get_postgres_checkpointer
from app.graph.workflow import build_investigation_graph
from app.mcp.client import MCPClientAdapter
from app.models.incident import Incident
from app.rag.embeddings import EmbeddingClient
from app.schemas.assistant import (
    IncidentAssessment,
    InvestigateResponse,
    ToolCallTrace,
)
from app.services.ollama_client import OllamaClient


class MultiAgentOrchestrator:
    """Runs and inspects stateful LangGraph multi-agent investigations."""

    def __init__(
        self,
        ollama_client: OllamaClient,
        mcp_client: MCPClientAdapter,
        embedding_client: EmbeddingClient,
    ) -> None:
        self.ollama = ollama_client
        self.mcp = mcp_client
        self.embedder = embedding_client
        self.settings = get_settings()

    async def investigate(
        self,
        question: str,
        db: Session,
        incident_id: uuid.UUID | None = None,
        thread_id: str | None = None,
        checkpointer_override: Any = None,
    ) -> InvestigateResponse:
        """Execute a new or resumed multi-agent investigation persisted in PostgreSQL."""
        incident: Incident | None = None
        if incident_id is not None:
            incident = db.get(Incident, incident_id)

        if incident is None:
            resolved_thread = thread_id or f"thread-{uuid.uuid4()}"
            incident = Incident(
                title=question[:200],
                description=question,
                status="investigating",
                severity="medium",
                thread_id=resolved_thread,
            )
            db.add(incident)
            db.commit()
            db.refresh(incident)
        else:
            resolved_thread = thread_id or incident.thread_id or f"thread-{uuid.uuid4()}"
            if not incident.thread_id:
                incident.thread_id = resolved_thread
                db.commit()

        initial_state = {
            "incident_id": str(incident.id),
            "thread_id": resolved_thread,
            "user_request": question,
        }
        config = {
            "configurable": {"thread_id": resolved_thread},
            "recursion_limit": self.settings.langgraph_max_steps,
        }

        if checkpointer_override is not None:
            graph = build_investigation_graph(
                ollama=self.ollama,
                mcp=self.mcp,
                embedder=self.embedder,
                db=db,
                checkpointer=checkpointer_override,
            )
            final_state = await graph.ainvoke(initial_state, config=config)
        else:
            async with get_postgres_checkpointer() as saver:
                graph = build_investigation_graph(
                    ollama=self.ollama,
                    mcp=self.mcp,
                    embedder=self.embedder,
                    db=db,
                    checkpointer=saver,
                )
                final_state = await graph.ainvoke(initial_state, config=config)

        report = final_state.get("final_report") or {}
        errors = final_state.get("execution_errors", [])
        inv_status = final_state.get("investigation_status", "completed")

        # Persist summary onto Incident record
        incident.observations = final_state.get("observability_findings", [])
        incident.hypotheses = [
            {"hypothesis": h, "confidence": final_state.get("confidence_level", "low")}
            for h in final_state.get("root_cause_hypotheses", [])
        ]
        incident.status = "investigated" if inv_status == "completed" else "failed"
        services = list(dict.fromkeys(final_state.get("services_inspected", [])))
        if services and not incident.target_service:
            incident.target_service = services[0]
        db.commit()

        if inv_status == "failed" and not final_state.get("observability_findings") and not final_state.get("knowledge_findings"):
            return InvestigateResponse(
                status="unavailable",
                model=self.ollama.model,
                incident_id=incident.id,
                thread_id=resolved_thread,
                agents_involved=report.get("agents_involved", []),
                timeline=final_state.get("timeline", []),
                final_report=report,
                error="; ".join(errors) if errors else "Investigation failed",
            )

        tool_traces = [
            ToolCallTrace(
                tool_name=f.get("tool_name", ""),
                arguments=f.get("arguments", {}),
                status=f.get("status", "success"),
                duration_ms=f.get("duration_ms"),
                result=f.get("result", {}),
            )
            for f in final_state.get("observability_findings", [])
        ]
        if "search_runbooks" in final_state.get("tools_used", []):
            tool_traces.append(
                ToolCallTrace(
                    tool_name="search_runbooks",
                    arguments={"query": question},
                    status="success",
                    result={"hits": final_state.get("knowledge_findings", [])},
                )
            )

        assessment = IncidentAssessment(
            incident_summary=report.get("incident_summary", ""),
            identified_services=services,
            observations=final_state.get("confirmed_observations", []),
            supporting_evidence=final_state.get("supporting_evidence", []),
            probable_root_causes=final_state.get("root_cause_hypotheses", []),
            confidence_level=final_state.get("confidence_level", "low"),
            missing_information=final_state.get("missing_information", []),
            recommended_next_steps=[
                f"{a.get('action')} ({a.get('target_service') or 'general'}): {a.get('rationale')}"
                for a in final_state.get("recommended_actions", [])
            ],
            citations=list(dict.fromkeys(final_state.get("retrieved_document_citations", []))),
            tools_used=list(final_state.get("tools_used", [])),
        )

        return InvestigateResponse(
            status="completed",
            model=self.ollama.model,
            incident_id=incident.id,
            thread_id=resolved_thread,
            agents_involved=report.get("agents_involved", []),
            timeline=final_state.get("timeline", []),
            final_report=report,
            assessment=assessment,
            tool_calls=tool_traces,
        )

    async def get_checkpoint_state(
        self,
        thread_id: str,
        checkpointer_override: Any = None,
    ) -> dict[str, Any] | None:
        """Retrieve sanitized checkpointed LangGraph state for a given thread_id."""
        config = {"configurable": {"thread_id": thread_id}}
        if checkpointer_override is not None:
            graph = build_investigation_graph(
                ollama=self.ollama,
                mcp=self.mcp,
                embedder=self.embedder,
                db=None,
                checkpointer=checkpointer_override,
            )
            snapshot = await graph.aget_state(config)
        else:
            async with get_postgres_checkpointer() as saver:
                graph = build_investigation_graph(
                    ollama=self.ollama,
                    mcp=self.mcp,
                    embedder=self.embedder,
                    db=None,
                    checkpointer=saver,
                )
                snapshot = await graph.aget_state(config)

        if snapshot is None or not snapshot.values:
            return None

        vals = dict(snapshot.values)
        return {
            "incident_id": vals.get("incident_id"),
            "thread_id": vals.get("thread_id"),
            "incident_type": vals.get("incident_type"),
            "investigation_plan": vals.get("investigation_plan", []),
            "selected_agents": vals.get("selected_agents", []),
            "investigation_status": vals.get("investigation_status"),
            "services_inspected": list(dict.fromkeys(vals.get("services_inspected", []))),
            "retrieved_document_citations": list(dict.fromkeys(vals.get("retrieved_document_citations", []))),
            "root_cause_hypotheses": vals.get("root_cause_hypotheses", []),
            "confidence_level": vals.get("confidence_level"),
            "timeline": vals.get("timeline", []),
            "final_report": vals.get("final_report"),
        }
