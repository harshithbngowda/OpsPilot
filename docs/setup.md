# OpsPilot Setup & Environment Guide

## Hardware & OS Compatibility

OpsPilot is designed to run 100% locally at zero cost:
- **Minimum**: 4 CPU cores, 16 GB RAM, 15 GB free disk space.
- **Recommended**: 8+ CPU cores, 16–32+ GB RAM, optional GPU (CPU-only works reliably with 3B–7B quantized models).
- **Supported OS**: Windows 10/11 (with Docker Desktop / WSL2) and Ubuntu/Linux.

## 1. Local LLM Setup (Ollama)

Install Ollama from [https://ollama.com/download](https://ollama.com/download) (or `winget install Ollama.Ollama` on Windows / `curl -fsSL https://ollama.com/install.sh | sh` on Linux).

Pull the recommended models (both under 5 GB total):
```bash
ollama pull qwen2.5:3b          # ~1.9 GB — fast CPU inference & reliable tool calling
ollama pull nomic-embed-text    # ~274 MB — local RAG embeddings
```
Optional higher-capacity model (4.7 GB, still under 5 GB):
```bash
ollama pull qwen2.5:7b
```

## 2. Environment Variables

```powershell
Copy-Item .env.example .env
```
Review `.env` and ensure all services remain bound to `127.0.0.1` for local development.

## 3. Running the Phase 1 Infrastructure Lab

```powershell
docker compose -p opspilot-lab -f lab/docker-compose.yml up -d --build
```
Check status:
```powershell
docker compose -p opspilot-lab -f lab/docker-compose.yml ps
curl.exe -i http://127.0.0.1:8080/health/
```
