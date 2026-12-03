# Graph Persistence & Checkpointing

OpsPilot persists LangGraph state in PostgreSQL using `AsyncPostgresSaver` (`langgraph-checkpoint-postgres==2.0.25`) with strict serialization:

- **Serializer**: `JsonPlusSerializer(pickle_fallback=False)` — disables arbitrary pickle deserialization.
- **Thread Isolation**: Each investigation receives a unique `thread_id` stored on `incidents.thread_id`.
- **Resume & Inspection**: `GET /api/v1/assistant/investigations/{incident_id}/state` loads the latest checkpoint from PostgreSQL using `graph.aget_state({"configurable": {"thread_id": ...}})` even across backend restarts.
- **Windows Compatibility**: `asyncio.WindowsSelectorEventLoopPolicy()` is configured in `app/main.py` for `psycopg` async support.
