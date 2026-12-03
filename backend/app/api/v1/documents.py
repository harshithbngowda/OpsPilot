import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.document import Document
from app.rag.embeddings import EmbeddingClient, get_embedding_client
from app.rag.ingestion import (
    DocumentValidationError,
    delete_document,
    ingest_document,
    reindex_document,
)
from app.schemas.knowledge import (
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from app.services.ollama_client import OllamaError

router = APIRouter(prefix="/documents", tags=["documents"])


def _sanitize_meta(doc: Document) -> Document:
    """Return a copy-safe view without exposing full raw_text in list metadata."""
    if doc.metadata_json and "raw_text" in doc.metadata_json:
        cleaned = {k: v for k, v in doc.metadata_json.items() if k != "raw_text"}
        doc.metadata_json = cleaned
    return doc


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    source_reference: str | None = Form(default=None),
    db: Session = Depends(get_db),
    embedder: EmbeddingClient = Depends(get_embedding_client),
) -> DocumentUploadResponse:
    """Upload, validate, chunk, embed, and index a Markdown or TXT document."""
    raw_bytes = await file.read()
    try:
        doc, duplicate = await ingest_document(
            db=db,
            embedder=embedder,
            filename=file.filename or "untitled.txt",
            raw_bytes=raw_bytes,
            source_reference=source_reference,
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return DocumentUploadResponse(
        document=DocumentResponse.model_validate(_sanitize_meta(doc)),
        duplicate=duplicate,
    )


@router.get("", response_model=DocumentListResponse)
def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """List uploaded documents with pagination."""
    total = int(db.scalar(select(func.count(Document.id))) or 0)
    stmt = (
        select(Document)
        .order_by(Document.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    docs = [_sanitize_meta(d) for d in db.scalars(stmt).all()]
    return DocumentListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[DocumentResponse.model_validate(d) for d in docs],
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> DocumentDetailResponse:
    """Retrieve document metadata and its indexed chunks."""
    stmt = (
        select(Document)
        .options(selectinload(Document.chunks))
        .where(Document.id == document_id)
    )
    doc = db.scalar(stmt)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    return DocumentDetailResponse.model_validate(_sanitize_meta(doc))


@router.post("/{document_id}/reindex", response_model=DocumentResponse)
async def reindex_existing_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    embedder: EmbeddingClient = Depends(get_embedding_client),
) -> DocumentResponse:
    """Re-chunk and re-embed an existing document atomically."""
    try:
        doc = await reindex_document(db=db, embedder=embedder, document_id=document_id)
    except DocumentValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    return DocumentResponse.model_validate(_sanitize_meta(doc))


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def remove_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete a document and all its vector chunks."""
    deleted = delete_document(db=db, document_id=document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    return {"status": "deleted", "document_id": str(document_id)}
