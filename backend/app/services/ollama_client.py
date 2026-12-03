"""Local Ollama HTTP client for chat, tool calling, and model health checks."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger("opspilot.backend.ollama")


class OllamaError(Exception):
    """Base exception for Ollama communication errors."""


class OllamaUnavailableError(OllamaError):
    """Raised when the local Ollama server cannot be reached."""


class OllamaModelNotFoundError(OllamaError):
    """Raised when the configured model is not pulled in Ollama."""


class OllamaResponseError(OllamaError):
    """Raised when Ollama returns an unexpected or malformed HTTP response."""


class OllamaClient:
    """Async client for the local Ollama REST API (no external APIs or keys)."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_chat_model
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds

    async def list_models(self) -> list[str]:
        """Return the list of locally available model names from Ollama."""
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                trust_env=False,
                timeout=10.0,
            ) as client:
                resp = await client.get("/api/tags")
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Ollama unreachable at {self.base_url}: {exc}") from exc

        models = data.get("models", [])
        return [str(m.get("name", "")) for m in models if m.get("name")]

    async def check_status(self) -> tuple[bool, bool, list[str], str]:
        """Check Ollama reachability and whether the configured chat model is available."""
        try:
            available = await self.list_models()
        except OllamaUnavailableError as exc:
            return False, False, [], str(exc)

        model_found = any(
            m == self.model or m.split(":")[0] == self.model
            for m in available
        )
        detail = (
            f"Ollama reachable; model '{self.model}' ready"
            if model_found
            else f"Ollama reachable, but model '{self.model}' is not installed (run: ollama pull {self.model})"
        )
        return True, model_found, available, detail

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        format_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a chat completion request to local Ollama /api/chat."""
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.1, "num_ctx": 4096, "num_predict": 512},
        }
        if tools:
            payload["tools"] = tools
        if format_schema is not None:
            payload["format"] = format_schema

        logger.info(
            "Sending chat request to Ollama (model=%s, messages=%d, tools=%d, structured=%s)",
            self.model,
            len(messages),
            len(tools or []),
            format_schema is not None,
        )

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                trust_env=False,
                timeout=float(self.timeout_seconds),
            ) as client:
                resp = await client.post("/api/chat", json=payload)
        except httpx.HTTPError as exc:
            detail = str(exc) or type(exc).__name__
            raise OllamaUnavailableError(f"Ollama request failed ({type(exc).__name__}): {detail}") from exc

        if resp.status_code == 404:
            raise OllamaModelNotFoundError(
                f"Model '{self.model}' not found in Ollama. Pull it with: ollama pull {self.model}"
            )
        if resp.status_code >= 400:
            raise OllamaResponseError(f"Ollama HTTP {resp.status_code}: {resp.text[:300]}")

        try:
            data = resp.json()
        except ValueError as exc:
            raise OllamaResponseError(f"Ollama returned invalid JSON: {exc}") from exc

        if "message" not in data or not isinstance(data["message"], dict):
            raise OllamaResponseError("Ollama response missing 'message' object.")
        return data


def get_ollama_client() -> OllamaClient:
    return OllamaClient()
