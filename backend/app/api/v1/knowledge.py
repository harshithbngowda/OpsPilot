from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.rag.embeddings import EmbeddingClient, get_embedding_client
from app.rag.retrieval import search_knowledge
from app.schemas.knowledge import (
    KnowledgeSearchHit,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
)
from app.services.ollama_client import OllamaError

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge_base(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    embedder: EmbeddingClient = Depends(get_embedding_client),
) -> KnowledgeSearchResponse:
    """Perform semantic pgvector search over indexed technical documentation."""
    try:
        hits = await search_knowledge(
            db=db,
            embedder=embedder,
            query=payload.query,
            top_k=payload.top_k,
            similarity_threshold=payload.similarity_threshold,
            document_id=payload.document_id,
        )
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return KnowledgeSearchResponse(
        query=payload.query,
        count=len(hits),
        hits=[
            KnowledgeSearchHit(
                document_id=h.document_id,
                filename=h.filename,
                source_reference=h.source_reference,
                section_title=h.section_title,
                chunk_index=h.chunk_index,
                similarity=h.similarity,
                content=h.content,
            )
            for h in hits
        ],
    )
