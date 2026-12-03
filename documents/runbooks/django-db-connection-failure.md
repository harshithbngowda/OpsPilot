# Runbook: Django Database Connection Failure (HTTP 503)

## Symptoms
- `django_app` is running, but `/health/` or `/` returns `HTTP 503 Service Unavailable`.
- Django logs show `django.db.utils.OperationalError: could not translate host name "lab_postgres"` or `connection refused`.

## Diagnostic Steps
1. Check `get_container_status` for `lab_postgres`.
2. Inspect `lab_postgres` logs for startup or shutdown messages.
3. Do NOT attempt automated database repair, volume deletion, or schema modification.

## Escalation & Safe Handling
- Report the confirmed database outage to the human operator.
- Automated remediation is intentionally restricted from modifying or restarting PostgreSQL data volumes without manual SRE intervention.
