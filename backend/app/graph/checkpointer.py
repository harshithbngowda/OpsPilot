"""PostgreSQL-backed LangGraph checkpointer with strict serialization."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.core.config import get_settings


def create_strict_serializer() -> JsonPlusSerializer:
    """Create a strict JSON/MessagePack serializer with pickle fallback disabled."""
    return JsonPlusSerializer(pickle_fallback=False)


@asynccontextmanager
async def get_postgres_checkpointer(
    conn_string: str | None = None,
) -> AsyncIterator[AsyncPostgresSaver]:
    """Open an AsyncPostgresSaver backed by OpsPilot's PostgreSQL database."""
    settings = get_settings()
    dsn = conn_string or settings.checkpoint_database_url
    serde = create_strict_serializer()
    async with AsyncPostgresSaver.from_conn_string(dsn, serde=serde) as saver:
        await saver.setup()
        yield saver
