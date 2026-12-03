"""Multi-agent orchestrator service with PostgreSQL checkpointing and interrupt/resume."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.types import Command
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.graph.checkpointer import get_postgres_checkpointer
from app.graph.workflow import build_investigation_graph
from app.mcp.client import MCPClientAdapter
from app.models.incident import Incident
from app.models.remediation import RemediationApproval
from app.rag.embeddings import EmbeddingClient
from app.schemas.assistant import (
    IncidentAssessment,
    InvestigateResponse,
    ToolCallTrace,
)
from app.schemas.remediation import ApprovalActionResultResponse, RemediationProposalResponse
from app.services.approval_service import claim_approval_decision
from app.services.ollama_client import OllamaClient


class MultiAgentOrchestrator:
    """Runs, pauses, resumes, and inspects stateful LangGraph multi-agent investigations."""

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

    def _build_assessment(self, state: dict[str, Any], report: dict[str, Any]) -> IncidentAssessment:
        services = list(dict.fromkeys(state.get("services_inspected", [])))
        return IncidentAssessment(
            incident_summary=report.get("incident_summary", ""),
            identified_services=services,
            observations=state.get("confirmed_observations", []),
            supporting_evidence=state.get("supporting_evidence", []),
            probable_root_causes=state.get("root_cause_hypotheses", []),
            confidence_level=state.get("confidence_level", "low"),
            missing_information=state.get("missing_information", []),
            recommended_next_steps=[
                f"{a.get('action')} ({a.get('target_service') or 'general'}): {a.get('rationale')}"
                for a in state.get("recommended_actions", [])
            ],
            citations=list(dict.fromkeys(state.get("retrieved_document_citations", []))),
            tools_used=list(state.get("tools_used", [])),
        )

    async def investigate(
        self,
        question: str,
        db: Session,
        incident_id: uuid.UUID | None = None,
        thread_id: str | None = None,
        checkpointer_override: Any = None,
    ) -> InvestigateResponse:
        """Execute a multi-agent investigation; pauses at interrupt() if approval is needed."""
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
            snapshot = await graph.aget_state(config)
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
                snapshot = await graph.aget_state(config)

        # Check if graph paused at human_approval interrupt()
        is_interrupted = bool(snapshot and snapshot.next and "human_approval" in snapshot.next)
        state_vals = dict(snapshot.values) if snapshot and snapshot.values else dict(final_state)

        services = list(dict.fromkeys(state_vals.get("services_inspected", [])))
        incident.observations = state_vals.get("observability_findings", [])
        incident.hypotheses = [
            {"hypothesis": h, "confidence": state_vals.get("confidence_level", "low")}
            for h in state_vals.get("root_cause_hypotheses", [])
        ]
        if services and not incident.target_service:
            incident.target_service = services[0]

        tool_traces = [
            ToolCallTrace(
                tool_name=f.get("tool_name", ""),
                arguments=f.get("arguments", {}),
                status=f.get("status", "success"),
                duration_ms=f.get("duration_ms"),
                result=f.get("result", {}),
            )
            for f in state_vals.get("observability_findings", [])
        ]
        if "search_runbooks" in state_vals.get("tools_used", []):
            tool_traces.append(
                ToolCallTrace(
                    tool_name="search_runbooks",
                    arguments={"query": question},
                    status="success",
                    result={"hits": state_vals.get("knowledge_findings", [])},
                )
            )

        if is_interrupted:
            action_id = state_vals.get("pending_action_id")
            approval_row = (
                db.query(RemediationApproval)
                .filter(RemediationApproval.action_id == action_id)
                .first()
                if action_id
                else None
            )
            incident.status = "awaiting_approval"
            incident.proposed_action = (
                {
                    "action_id": action_id,
                    "action_type": approval_row.action_type,
                    "target_service": approval_row.target_service,
                }
                if approval_row
                else None
            )
            db.commit()
            return InvestigateResponse(
                status="awaiting_approval",
                model=self.ollama.model,
                incident_id=incident.id,
                thread_id=resolved_thread,
                agents_involved=["supervisor", *state_vals.get("selected_agents", []), "rca", "remediation"],
                timeline=state_vals.get("timeline", []),
                pending_approval=(
                    RemediationProposalResponse.model_validate(approval_row)
                    if approval_row
                    else None
                ),
                assessment=self._build_assessment(state_vals, {}),
                tool_calls=tool_traces,
            )

        report = state_vals.get("final_report") or {}
        errors = state_vals.get("execution_errors", [])
        inv_status = state_vals.get("investigation_status", "completed")
        incident.status = "investigated" if inv_status == "completed" else "failed"
        db.commit()

        if inv_status == "failed" and not state_vals.get("observability_findings") and not state_vals.get("knowledge_findings"):
            return InvestigateResponse(
                status="unavailable",
                model=self.ollama.model,
                incident_id=incident.id,
                thread_id=resolved_thread,
                agents_involved=report.get("agents_involved", []),
                timeline=state_vals.get("timeline", []),
                final_report=report,
                error="; ".join(errors) if errors else "Investigation failed",
            )

        return InvestigateResponse(
            status="completed",
            model=self.ollama.model,
            incident_id=incident.id,
            thread_id=resolved_thread,
            agents_involved=report.get("agents_involved", []),
            timeline=state_vals.get("timeline", []),
            final_report=report,
            assessment=self._build_assessment(state_vals, report),
            tool_calls=tool_traces,
        )

    async def resume_after_decision(
        self,
        *,
        action_id: str,
        approved: bool,
        db: Session,
        note: str | None = None,
        checkpointer_override: Any = None,
    ) -> ApprovalActionResultResponse:
        """Record human decision atomically and resume the paused LangGraph thread."""
        record = claim_approval_decision(
            db,
            action_id=action_id,
            approved=approved,
            note=note,
        )
        config = {
            "configurable": {"thread_id": record.thread_id},
            "recursion_limit": self.settings.langgraph_max_steps,
        }
        resume_cmd = Command(
            resume={
                "decision": "approved" if approved else "rejected",
                "action_id": action_id,
            }
        )

        if checkpointer_override is not None:
            graph = build_investigation_graph(
                ollama=self.ollama,
                mcp=self.mcp,
                embedder=self.embedder,
                db=db,
                checkpointer=checkpointer_override,
            )
            final_state = await graph.ainvoke(resume_cmd, config=config)
        else:
            async with get_postgres_checkpointer() as saver:
                graph = build_investigation_graph(
                    ollama=self.ollama,
                    mcp=self.mcp,
                    embedder=self.embedder,
                    db=db,
                    checkpointer=saver,
                )
                final_state = await graph.ainvoke(resume_cmd, config=config)

        db.refresh(record)
        incident = db.get(Incident, record.incident_id)
        if incident is not None:
            incident.executed_action = record.execution_result
            incident.verified_outcome = (
                {"outcome": record.verification_outcome, "details": record.verification_details}
                if record.verification_outcome
                else None
            )
            if not approved:
                incident.status = "rejected"
            elif record.verification_outcome == "RECOVERED":
                incident.status = "resolved"
            else:
                incident.status = "verification_failed"
            db.commit()

        report = final_state.get("final_report") or {}
        outcome = final_state.get("verification_outcome") or record.verification_outcome
        return ApprovalActionResultResponse(
            approval=RemediationProposalResponse.model_validate(record),
            investigation_status=str(final_state.get("investigation_status", "completed")),
            verification_outcome=outcome,
            final_report=report,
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
            "pending_action_id": vals.get("pending_action_id"),
            "approval_decision": vals.get("approval_decision"),
            "verification_outcome": vals.get("verification_outcome"),
            "services_inspected": list(dict.fromkeys(vals.get("services_inspected", []))),
            "retrieved_document_citations": list(dict.fromkeys(vals.get("retrieved_document_citations", []))),
            "root_cause_hypotheses": vals.get("root_cause_hypotheses", []),
            "confidence_level": vals.get("confidence_level"),
            "timeline": vals.get("timeline", []),
            "final_report": vals.get("final_report"),
        }
