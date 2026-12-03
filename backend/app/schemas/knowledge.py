import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    status: str
    content_hash: str | None
    source_reference: str | None
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    duplicate: bool = False


class DocumentListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[DocumentResponse]


class DocumentChunkSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    chunk_index: int
    section_title: str | None
    content: str


class DocumentDetailResponse(DocumentResponse):
    chunks: list[DocumentChunkSummary] = []


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=20)
    similarity_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    document_id: uuid.UUID | None = None


class KnowledgeSearchHit(BaseModel):
    document_id: uuid.UUID
    filename: str
    source_reference: str | None
    section_title: str | None
    chunk_index: int
    similarity: float
    content: str


class KnowledgeSearchResponse(BaseModel):
    query: str
    count: int
    hits: list[KnowledgeSearchHit]
