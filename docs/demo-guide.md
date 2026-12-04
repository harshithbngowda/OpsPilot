# OpsPilot Live Demonstration Guide (3–5 Minute Walkthrough)

## 1. Start All Services
1. **Control-Plane PostgreSQL + pgvector**:
   ```powershell
   docker compose -p opspilot-control -f docker-compose.yml up -d
   ```
2. **OpsPilot Docker Infrastructure Lab**:
   ```powershell
   docker compose -p opspilot-lab -f lab/docker-compose.yml up -d
   ```
3. **Ollama** (ensure `qwen2.5:3b` and `nomic-embed-text` are pulled):
   ```powershell
   ollama serve
   ```
4. **FastAPI Backend (`127.0.0.1:8000`)**:
   ```powershell
   $env:PYTHONPATH="d:\OpsPilot;d:\OpsPilot\backend"
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
5. **Next.js Frontend (`127.0.0.1:3000`)**:
   ```powershell
   cd frontend
   npm run dev
   ```

## 2. Demo Script
1. **Healthy Baseline**: Open `http://127.0.0.1:3000` → show `django_app`, `lab_postgres`, `nginx` all `running` & `healthy`.
2. **Inject Outage**:
   ```powershell
   .\scripts\lab.ps1 -Action fault-502
   ```
   Confirm `http://127.0.0.1:8080/health/` returns `502 Bad Gateway`.
3. **AI Investigation**: Go to `/investigations`, submit:
   `"My Django application is returning 502 Bad Gateway. Investigate the problem and fix it if possible."`
   Point out `Supervisor → Observability (MCP) → Knowledge (RAG) → RCA → Remediation` and the `nginx-502-bad-gateway.md` citation.
4. **Human-in-the-Loop Approval**: Show the `Human Approval Required` banner, open `/approvals`, click **Approve & Execute**, review the confirmation dialog (`restart_approved_service` on `django_app`), and confirm.
5. **Verified Recovery & History**: Show `EXECUTED` + `verification=RECOVERED`, then open `/history` to show the persisted `resolved` incident report.
