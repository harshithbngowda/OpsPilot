# OpsPilot Frontend Architecture

The OpsPilot dashboard is built with **Next.js 15 (App Router)**, **React 19**, **TypeScript**, and **Tailwind CSS** in `frontend/`.

## Communication with FastAPI
- A centralized typed client (`frontend/src/lib/api.ts`) communicates with `NEXT_PUBLIC_API_URL` (default `http://127.0.0.1:8000`).
- **Long-running investigations**: `POST /api/v1/assistant/investigations/start` returns `202 Accepted` with `{incident_id, thread_id, status: "queued"}` and runs LangGraph in the background, persisting every node transition to PostgreSQL (`AsyncPostgresSaver`). The UI polls `GET /api/v1/assistant/investigations/{id}/state` every 3 seconds and stores `?id=...` in the URL so browser refreshes never lose progress.
- **No frontend authorization**: Approval security (expiry, payload hash, single-use `FOR UPDATE` locking, allow-list) is strictly enforced by FastAPI/PostgreSQL.
