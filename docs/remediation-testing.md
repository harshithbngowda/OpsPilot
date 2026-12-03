# Remediation Testing Matrix

| Scenario | Type | Verified Behaviour |
| :--- | :--- | :--- |
| **A: Approved Recovery** | Live Docker + Ollama + MCP + Postgres (`test_remediation_live.py`) | 502 detected → `interrupt()` → `POST /approve` → `docker compose restart django_app` → `RECOVERED` (`200 OK`) |
| **B: Rejected Recovery** | PostgreSQL + LangGraph (`test_remediation_unit.py`) | `POST /reject` → executor never called → `REJECTED` |
| **C: Expired Approval** | PostgreSQL (`test_remediation_unit.py`) | Expired proposal → `ApprovalExpiredError` / `EXPIRED` |
| **D: Replay Protection** | PostgreSQL + API (`test_remediation_unit.py` & `live`) | Second `POST /approve` → `409 Conflict` |
| **E: Modified Payload** | PostgreSQL (`test_remediation_unit.py`) | Tampered `target_container` → `ApprovalIntegrityError` |
| **F: Unauthorized Service** | Unit + DB (`test_remediation_unit.py`) | `lab_postgres`, `nginx`, `unrelated_container` → rejected |
| **G: Verification Failure** | Mocked verifier + Postgres (`test_remediation_unit.py`) | `NOT_RECOVERED` → `verification_failed` (never claims resolved) |
| **H: Backend Restart** | Fresh orchestrator + Postgres (`test_remediation_unit.py`) | Pending approval retrieved & resumed across restart |
| **I: Concurrent Approval** | Multi-threaded Postgres `FOR UPDATE` (`test_remediation_unit.py`) | Exactly 1 winner, 1 `ApprovalConflictError` |
