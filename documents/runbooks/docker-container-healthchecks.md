# Runbook: Docker Container Health Checks & PostgreSQL Availability

## Docker Health Check Mechanics
- Every service in `opspilot-lab` defines a Docker Compose `healthcheck`:
  - `lab_postgres`: runs `pg_isready -U sample_user -d sample_app` every 5 seconds.
  - `django_app`: runs `curl -fsS http://127.0.0.1:8001/health/` every 10 seconds (which executes `SELECT 1` against `lab_postgres`).
  - `nginx`: runs `wget -q -O - http://127.0.0.1/nginx-health` every 10 seconds.

## Verifying PostgreSQL Availability
1. Call `get_container_status` on `lab_postgres` and verify `running=true` and `health_status="healthy"`.
2. Call `get_service_health` on `lab_postgres` to inspect Docker healthcheck state.
3. Call `get_container_logs` on `lab_postgres` to check for `database system is ready to accept connections` or shutdown/crash messages.
