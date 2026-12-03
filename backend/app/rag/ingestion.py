"""Document validation, idempotent ingestion, re-indexing, and deletion."""

from __future__ import annotations

import hashlib
import logging
import re
import uuid
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.rag.chunking import chunk_text
from app.rag.embeddings import EmbeddingClient

logger = logging.getLogger("opspilot.backend.rag.ingestion")

ALLOWED_EXTENSIONS = {".md", ".txt"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class DocumentValidationError(ValueError):
    """Raised when an uploaded document fails extension, size, or encoding checks."""


def sanitize_filename(raw_filename: str) -> str:
    """Prevent path traversal and normalize uploaded filenames."""
    base = Path(raw_filename or "untitled.txt").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return cleaned or "document.txt"


def validate_and_decode(filename: str, raw_bytes: bytes) -> tuple[str, str, str]:
    """Validate filename extension, size, and UTF-8 content."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise DocumentValidationError(f"Unsupported file type '{ext}'. Allowed: {allowed}")

    if not raw_bytes:
        raise DocumentValidationError("Uploaded file is empty.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise DocumentValidationError(
            f"File exceeds maximum size of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DocumentValidationError("File must be valid UTF-8 text.") from exc

    if not text.strip():
        raise DocumentValidationError("Document contains no readable text.")

    content_type = "text/markdown" if ext == ".md" else "text/plain"
    return safe_name, content_type, text


def compute_content_hash(text: str) -> str:
    """Compute SHA-256 hash of normalized text for idempotent ingestion."""
    normalized = text.replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


async def ingest_document(
    db: Session,
    embedder: EmbeddingClient,
    filename: str,
    raw_bytes: bytes,
    source_reference: str | None = None,
) -> tuple[Document, bool]:
    """Ingest a document idempotently, chunk it, and store pgvector embeddings.

    Returns:
        (Document, duplicate_found)
    """
    safe_name, content_type, text = validate_and_decode(filename, raw_bytes)
    content_hash = compute_content_hash(text)

    existing = db.scalar(
        select(Document).where(
            Document.content_hash == content_hash,
            Document.status == "indexed",
        )
    )
    if existing is not None:
        logger.info("Duplicate document detected (hash=%s, id=%s)", content_hash[:12], existing.id)
        return existing, True

    chunks = chunk_text(text)
    if not chunks:
        raise DocumentValidationError("Document produced zero chunks.")

    embeddings = await embedder.embed_texts([c.content for c in chunks])

    doc = Document(
        filename=safe_name,
        content_type=content_type,
        size_bytes=len(raw_bytes),
        status="indexed",
        content_hash=content_hash,
        source_reference=source_reference or safe_name,
        metadata_json={
            "chunk_count": len(chunks),
            "embedding_model": embedder.model,
            "raw_text": text,
        },
    )
    db.add(doc)
    db.flush()

    for chunk, vector in zip(chunks, embeddings, strict=True):
        db.add(
            DocumentChunk(
                document_id=doc.id,
                chunk_index=chunk.chunk_index,
                section_title=chunk.section_title,
                content=chunk.content,
                embedding=vector,
            )
        )

    db.commit()
    db.refresh(doc)
    logger.info("Indexed document '%s' (%d chunks)", doc.filename, len(chunks))
    return doc, False


async def reindex_document(
    db: Session,
    embedder: EmbeddingClient,
    document_id: uuid.UUID,
) -> Document | None:
    """Atomically re-chunk and re-embed an existing document without leaving partial chunks."""
    doc = db.get(Document, document_id)
    if doc is None:
        return None

    raw_text = (doc.metadata_json or {}).get("raw_text")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise DocumentValidationError("Document raw text is unavailable for re-indexing.")

    chunks = chunk_text(raw_text)
    embeddings = await embedder.embed_texts([c.content for c in chunks])

    # Replace chunks atomically inside the current transaction
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))
    for chunk, vector in zip(chunks, embeddings, strict=True):
        db.add(
            DocumentChunk(
                document_id=doc.id,
                chunk_index=chunk.chunk_index,
                section_title=chunk.section_title,
                content=chunk.content,
                embedding=vector,
            )
        )

    meta = dict(doc.metadata_json or {})
    meta["chunk_count"] = len(chunks)
    meta["embedding_model"] = embedder.model
    doc.metadata_json = meta
    doc.status = "indexed"

    db.commit()
    db.refresh(doc)
    return doc


def delete_document(db: Session, document_id: uuid.UUID) -> bool:
    """Delete a document and cascade-delete all its chunks."""
    doc = db.get(Document, document_id)
    if doc is None:
        return False
    db.delete(doc)
    db.commit()
    return True
