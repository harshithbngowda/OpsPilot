"""PostgreSQL-backed LangGraph checkpointer with strict serialization and Windows loop safety."""

from __future__ import annotations

import asyncio
import threading
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Sequence

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.core.config import get_settings


def create_strict_serializer() -> JsonPlusSerializer:
    """Create a strict JSON/MessagePack serializer with pickle fallback disabled."""
    return JsonPlusSerializer(pickle_fallback=False)


class AsyncThreadSafePostgresSaver(PostgresSaver):
    """Wraps sync PostgresSaver so it works on both Windows ProactorEventLoop and SelectorEventLoop."""

    def __init__(self, conn: Any, pipe: Any = None, serde: Any = None) -> None:
        super().__init__(conn=conn, pipe=pipe, serde=serde)
        self._lock = threading.Lock()

    async def aget_tuple(self, config: RunnableConfig) -> CheckpointTuple | None:
        def _run() -> CheckpointTuple | None:
            with self._lock:
                return self.get_tuple(config)

        return await asyncio.to_thread(_run)

    async def alist(
        self,
        config: RunnableConfig | None,
        *,
        filter: dict[str, Any] | None = None,
        before: RunnableConfig | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[CheckpointTuple]:
        def _run() -> list[CheckpointTuple]:
            with self._lock:
                return list(self.list(config, filter=filter, before=before, limit=limit))

        for item in await asyncio.to_thread(_run):
            yield item

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        def _run() -> RunnableConfig:
            with self._lock:
                return self.put(config, checkpoint, metadata, new_versions)

        return await asyncio.to_thread(_run)

    async def aput_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        def _run() -> None:
            with self._lock:
                self.put_writes(config, writes, task_id, task_path)

        await asyncio.to_thread(_run)

    async def adelete_thread(self, thread_id: str) -> None:
        def _run() -> None:
            with self._lock:
                self.delete_thread(thread_id)

        await asyncio.to_thread(_run)


@asynccontextmanager
async def get_postgres_checkpointer(
    conn_string: str | None = None,
) -> AsyncIterator[AsyncThreadSafePostgresSaver]:
    """Open a thread-safe PostgresSaver backed by OpsPilot's PostgreSQL database."""
    settings = get_settings()
    dsn = conn_string or settings.checkpoint_database_url
    serde = create_strict_serializer()
    with PostgresSaver.from_conn_string(dsn) as base_saver:
        saver = AsyncThreadSafePostgresSaver(conn=base_saver.conn, serde=serde)
        await asyncio.to_thread(saver.setup)
        yield saver
