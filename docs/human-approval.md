# Human-in-the-Loop Approval Lifecycle

- **Persistence**: `remediation_approvals` table (`action_id`, `incident_id`, `thread_id`, `approval_payload_hash`, `expires_at`, `approval_status`).
- **States**: `PENDING` → `APPROVED` → `EXECUTING` → `EXECUTED` (or `REJECTED`, `EXPIRED`, `EXECUTION_FAILED`, `VERIFICATION_FAILED`, `CANCELLED`).
- **Security Controls**:
  - 5-minute expiry (`DEFAULT_EXPIRY_MINUTES=5`).
  - Single-use atomic claim via PostgreSQL `SELECT ... FOR UPDATE` + conditional `UPDATE ... WHERE approval_status = 'APPROVED'`.
  - Immutable SHA-256 payload hash binding `action_id`, `incident_id`, `thread_id`, `action_type`, `target_project`, `target_service`, and `target_container`.
  - Resumes the exact paused LangGraph thread via `Command(resume=...)` and `AsyncPostgresSaver`.
- **Single-User Local Prototype Limitation**: Local APIs bind to `127.0.0.1` without user authentication. Production deployment must add OAuth/OIDC authentication, RBAC, and TLS.
