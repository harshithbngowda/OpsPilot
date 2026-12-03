"""Local Ollama embedding generation with strict dimension verification."""

from __future__ import annotations

import logging

import httpx

from app.core.config import get_settings
from app.services.ollama_client import (
    OllamaError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaUnavailableError,
)

logger = logging.getLogger("opspilot.backend.rag.embeddings")

EXPECTED_EMBEDDING_DIM = 768


class EmbeddingDimensionError(OllamaError):
    """Raised when the embedding vector dimension does not match pgvector schema (768)."""


class EmbeddingClient:
    """Generates local text embeddings via Ollama (/api/embed)."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 60,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_embed_model
        self.timeout_seconds = timeout_seconds

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate 768-d embeddings for a batch of texts using local Ollama."""
        if not texts:
            return []

        payload = {"model": self.model, "input": texts}
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                trust_env=False,
                timeout=float(self.timeout_seconds),
            ) as client:
                resp = await client.post("/api/embed", json=payload)
        except httpx.HTTPError as exc:
            detail = str(exc) or type(exc).__name__
            raise OllamaUnavailableError(
                f"Ollama embedding request failed ({type(exc).__name__}): {detail}"
            ) from exc

        if resp.status_code == 404:
            raise OllamaModelNotFoundError(
                f"Embedding model '{self.model}' not found. Pull it with: ollama pull {self.model}"
            )
        if resp.status_code >= 400:
            raise OllamaResponseError(f"Ollama embed HTTP {resp.status_code}: {resp.text[:300]}")

        try:
            data = resp.json()
        except ValueError as exc:
            raise OllamaResponseError(f"Ollama embed returned invalid JSON: {exc}") from exc

        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise OllamaResponseError("Ollama embed response missing expected 'embeddings' list.")

        for idx, vec in enumerate(embeddings):
            if not isinstance(vec, list) or len(vec) != EXPECTED_EMBEDDING_DIM:
                actual = len(vec) if isinstance(vec, list) else type(vec).__name__
                raise EmbeddingDimensionError(
                    f"Expected {EXPECTED_EMBEDDING_DIM}-dim embedding at index {idx}, got {actual}."
                )
        return embeddings

    async def embed_text(self, text: str) -> list[float]:
        """Generate a single 768-d embedding."""
        vectors = await self.embed_texts([text])
        return vectors[0]


def get_embedding_client() -> EmbeddingClient:
    return EmbeddingClient()
