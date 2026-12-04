# OpsPilot Performance & Reliability Review

## Measured Latencies (Windows 10, 8 CPU Cores, CPU-Only Inference)

| Operation | Measured Latency | Notes |
| :--- | :--- | :--- |
| **RAG Embedding (`nomic-embed-text`)** | `~0.4s – 1.3s` | Per document/query via local `/api/embed` |
| **pgvector Cosine Search** | `< 0.1s` | 15 chunks across 4 runbooks |
| **MCP Tool Call (`stdio` → Docker)** | `1.3s – 6.1s` | Subprocess `stdio` + `docker inspect`/`logs`/`health` |
| **Single-Agent `qwen2.5:3b` Investigation** | `30s – 150s` | CPU-only inference |
| **Multi-Agent Doc-Only (Scenario D/E)** | `53.36s – 55.82s` | `Supervisor → Knowledge → RCA → Composer` |
| **Multi-Agent Full Outage (Scenario A/B/C)** | `123.78s – 206.47s` | `Supervisor → Observability → Knowledge → RCA → Composer` |
| **Approved Restart + Post-Action Verification** | `~6s – 12s` | `docker compose restart django_app` + MCP health polling |

## Optimizations Applied
1. **Compact Evidence Digest**: Phase B structured output and RCA receive bounded excerpts (`1400` chars observability, `1000` chars knowledge) rather than raw multi-kilobyte log dumps, reducing CPU prompt-evaluation time from `>240s` (`ReadTimeout`) down to `~45–110s`.
2. **Structured Findings Preservation**: `observability.py` preserves structured `services`/`http_check` fields while bounding `logs` to the last 15 lines.
3. **Async Background Start + PostgreSQL Polling**: `POST /api/v1/assistant/investigations/start` returns `202 Accepted` immediately while `AsyncThreadSafePostgresSaver` persists checkpoints for browser polling.
4. **Sequential Specialist Execution**: Deliberately sequential on CPU to avoid parallel Ollama contention.
