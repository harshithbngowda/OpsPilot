"""Semantic vector search over indexed runbooks and technical docs using pgvector."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.rag.embeddings import EmbeddingClient


@dataclass(frozen=True)
class RetrievedChunk:
    document_id: uuid.UUID
    filename: str
    source_reference: str | None
    section_title: str | None
    chunk_index: int
    similarity: float
    content: str


async def search_knowledge(
    db: Session,
    embedder: EmbeddingClient,
    query: str,
    top_k: int = 4,
    similarity_threshold: float = 0.35,
    document_id: uuid.UUID | None = None,
) -> list[RetrievedChunk]:
    """Embed `query` and retrieve top-K chunks from pgvector meeting `similarity_threshold`."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return []

    bounded_k = min(max(top_k, 1), 20)
    query_vector = await embedder.embed_text(cleaned_query)

    distance_expr = DocumentChunk.embedding.cosine_distance(query_vector)
    similarity_expr = (1.0 - distance_expr).label("similarity")

    stmt = (
        select(DocumentChunk, Document, similarity_expr)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(
            Document.status == "indexed",
            DocumentChunk.embedding.is_not(None),
        )
        .order_by(distance_expr.asc())
        .limit(bounded_k)
    )
    if document_id is not None:
        stmt = stmt.where(Document.id == document_id)

    rows = db.execute(stmt).all()
    results: list[RetrievedChunk] = []
    for chunk, doc, sim in rows:
        score = float(sim)
        if score >= similarity_threshold:
            results.append(
                RetrievedChunk(
                    document_id=doc.id,
                    filename=doc.filename,
                    source_reference=doc.source_reference,
                    section_title=chunk.section_title,
                    chunk_index=chunk.chunk_index,
                    similarity=round(score, 4),
                    content=chunk.content,
                )
            )
    return results
