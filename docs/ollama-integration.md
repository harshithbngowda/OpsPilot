# Ollama Local AI Integration

OpsPilot uses **Ollama** as its 100% local, zero-cost LLM runtime (`http://127.0.0.1:11434`).

## Why Ollama + `qwen2.5:3b`

- **Zero paid APIs**: No OpenAI, Anthropic, or cloud API keys required.
- **CPU-friendly**: `qwen2.5:3b` (~1.9 GB) runs comfortably on 8 CPU cores and 22+ GB available RAM while supporting native tool/function calling and JSON schema structured outputs (`format`).
- **Local-only**: `OllamaClient` connects strictly to `OLLAMA_BASE_URL` (`127.0.0.1:11434`) with `trust_env=False` so system proxies do not intercept localhost traffic.

## Backend Integration

- `backend/app/services/ollama_client.py` wraps:
  - `GET /api/tags` (`list_models()`, `check_status()`)
  - `POST /api/chat` (`chat(messages, tools, format_schema)`)
- Error handling explicitly surfaces `OllamaUnavailableError` (`503 Service Unavailable`), `OllamaModelNotFoundError`, and `OllamaResponseError` — never falling back to fake AI responses.

## Setup

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:3b
```
Verify via OpsPilot:
```powershell
curl.exe --noproxy "*" http://127.0.0.1:8000/api/v1/llm/status
```
