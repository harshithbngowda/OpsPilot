# UI Components & Pages

- `AppShell` (`src/components/AppShell.tsx`): Responsive dark SRE sidebar, top live status bar (Backend API, Ollama model, MCP tool count).
- `StatusBadge` (`src/components/StatusBadge.tsx`): Accessible status pills with icon + text (never color-only).
- **Pages**:
  - `/` — Operational Overview (live lab services, active incidents, pending approvals, audit log)
  - `/investigations` — AI Investigation workspace (5 specialist agent stages, timeline, tool results, RAG citations, final report)
  - `/approvals` — Approval Center (pending proposals, confirmation dialog, Approve/Reject, execution & verification outcome)
  - `/infrastructure` — Read-only Docker container status, HTTP health, dependencies, bounded log viewer
  - `/knowledge` — Runbook upload (`.md`/`.txt`), chunk inspector, re-index, delete, semantic search tester
  - `/history` — Searchable/filterable incident history & details
  - `/settings` — Live backend, PostgreSQL/pgvector, Ollama, and MCP tool availability
