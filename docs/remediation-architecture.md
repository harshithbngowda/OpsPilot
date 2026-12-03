# Remediation Architecture

OpsPilot's Phase 6 remediation pipeline separates **AI proposal** from **human approval**, **deterministic execution**, and **independent post-action verification**:

```mermaid
flowchart TD
    RCA[Root Cause Analysis] --> REM[Remediation Agent<br/>Propose Only]
    REM -->|Not justified| COMP[Final Report Composer]
    REM -->|Justified: django_app| PERSIST[Persist PENDING Approval<br/>SHA-256 Hash + 5m Expiry]
    PERSIST --> INT["LangGraph interrupt()"]
    INT --> WAIT{Human Decision via API}
    WAIT -->|Rejected / Expired| COMP
    WAIT -->|Approved + Row Lock| EXEC[Controlled Executor<br/>shell=False, Label Check]
    EXEC --> VER[Post-Action Verification<br/>django_app + lab_postgres + nginx]
    VER --> COMP
```
