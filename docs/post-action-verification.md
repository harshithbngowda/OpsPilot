# Post-Action Verification

A `docker compose restart` returning exit code `0` is **never** treated as proof of recovery.

`verification_service.py` independently polls `get_service_health` via MCP (up to 4 attempts, 3s apart) for `django_app`, `lab_postgres`, and `nginx`:
- **`RECOVERED`**: All 3 services healthy and HTTP `/health/` + `/nginx-health` return `200 OK`.
- **`PARTIALLY_RECOVERED`**: Some checks pass while others remain degraded.
- **`NOT_RECOVERED`**: `django_app` remains unhealthy or unreachable.
- **`VERIFICATION_FAILED`**: Verification could not be completed.
