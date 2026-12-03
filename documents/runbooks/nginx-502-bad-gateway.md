# Runbook: Nginx 502 Bad Gateway

## Symptoms
- External requests to `http://localhost:8080/` or `/health/` return `HTTP 502 Bad Gateway`.
- Nginx error logs show `connect() failed (111: Connection refused) while connecting to upstream` or `no live upstreams` for `django_upstream` (`django_app:8001`).

## Diagnostic Steps
1. Check container status for `opspilot-lab` (`get_container_status`).
2. Inspect `opspilot-lab-nginx` logs (`get_container_logs`) to confirm upstream connection errors.
3. Inspect `opspilot-lab-django` status and logs to determine whether the Django container exited, crashed, or is unhealthy.
4. Check `opspilot-lab-postgres` health if Django exited due to database startup failure.

## Safe Remediation
- If `django_app` is stopped or crashed and `lab_postgres` is healthy:
  - Restart the allow-listed `django_app` service (`restart_approved_service` with human approval).
- Verify recovery by calling `get_service_health` on `http://127.0.0.1:8080/health/` and confirming HTTP 200 `{"status": "healthy"}`.
