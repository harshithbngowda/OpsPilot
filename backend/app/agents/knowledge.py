"""Knowledge Agent: retrieves relevant runbooks and documentation via local RAG."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.graph.state import InvestigationState
from app.models.tool_execution import ToolExecution
from app.rag.embeddings import EmbeddingClient
from app.rag.retrieval import search_knowledge

logger = logging.getLogger("opspilot.agents.knowledge")


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _build_search_query(state: InvestigationState) -> str:
    """Build a focused semantic search query from user request + observability findings."""
    parts = [state["user_request"]]
    for f in state.get("observability_findings", []):
        res = f.get("result") or {}
        if res.get("overall_healthy") is False:
            parts.append(f"{res.get('service', '')} unhealthy")
        http = res.get("http_check") or {}
        if isinstance(http, dict) and http.get("status_code") and http["status_code"] >= 500:
            parts.append(f"HTTP {http['status_code']} {res.get('service', '')}")
    return " | ".join(p for p in parts if p).strip()[:500]


async def run_knowledge(
    state: InvestigationState,
    embedder: EmbeddingClient,
    db: Session | None = None,
    top_k: int = 4,
    similarity_threshold: float = 0.65,
) -> dict[str, Any]:
    """Search PostgreSQL/pgvector runbooks and return grounded findings with citations."""
    query = _build_search_query(state)
    incident_uuid = uuid.UUID(state["incident_id"]) if state.get("incident_id") else None

    if db is None:
        err = "Database session unavailable for Knowledge Agent RAG search."
        return {
            "execution_errors": [err],
            "next_agent": "rca",
            "timeline": [{"agent": "knowledge", "status": "failed", "timestamp": _utc_iso(), "detail": err}],
        }

    start = time.perf_counter()
    try:
        hits = await search_knowledge(
            db=db,
            embedder=embedder,
            query=query,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
        )
    except Exception as exc:
        duration_ms = int((time.perf_counter() - start) * 1000)
        err = f"Knowledge Agent RAG search failed: {exc}"
        logger.error(err)
        db.add(
            ToolExecution(
                incident_id=incident_uuid,
                tool_name="search_runbooks",
                arguments={"query": query, "top_k": top_k},
                status="error",
                is_write_action=False,
                duration_ms=duration_ms,
                result={"ok": False, "error": str(exc)},
                error_message=str(exc),
            )
        )
        db.commit()
        return {
            "execution_errors": [err],
            "next_agent": "rca",
            "timeline": [{"agent": "knowledge", "status": "failed", "timestamp": _utc_iso(), "detail": err}],
        }

    duration_ms = int((time.perf_counter() - start) * 1000)
    findings: list[dict[str, Any]] = []
    citations: list[str] = []

    for h in hits:
        src = h.source_reference or h.filename
        label = f"{src} (Section: {h.section_title})" if h.section_title else str(src)
        if label not in citations:
            citations.append(label)
        findings.append(
            {
                "filename": h.filename,
                "source_reference": src,
                "section_title": h.section_title,
                "similarity": h.similarity,
                "content": h.content[:1000],
            }
        )

    db.add(
        ToolExecution(
            incident_id=incident_uuid,
            tool_name="search_runbooks",
            arguments={"query": query, "top_k": top_k},
            status="success",
            is_write_action=False,
            duration_ms=duration_ms,
            result={"ok": True, "count": len(findings), "citations": citations},
        )
    )
    db.commit()

    detail = (
        f"Retrieved {len(findings)} runbook passage(s): {citations}"
        if findings
        else "No relevant documentation found above similarity threshold."
    )
    return {
        "knowledge_findings": findings,
        "retrieved_document_citations": citations,
        "tools_used": ["search_runbooks"],
        "next_agent": "rca",
        "timeline": [
            {
                "agent": "knowledge",
                "status": "completed",
                "timestamp": _utc_iso(),
                "detail": detail,
            }
        ],
    }
