# Runbook: Django Startup Failures

## Symptoms
- `opspilot-lab-django` exits immediately with non-zero exit code (`ExitCode != 0`) or stays in `Restarting` / `unhealthy` state.
- Container logs show `gunicorn` failing to bind port `8001`, `ImproperlyConfigured`, or missing Python module errors.

## Diagnostic Steps
1. Run `get_container_status` for `django_app` to inspect `exit_code`, `oom_killed`, and `restart_count`.
2. Run `get_container_logs` for `django_app` (tail 50–100) to locate the Python traceback or Gunicorn startup error.
3. Run `inspect_service_dependencies` for `django_app` to confirm `lab_postgres` is healthy before `django_app` starts.

## Safe Remediation
- If `lab_postgres` is healthy and `django_app` exited due to a transient startup race, propose restarting `django_app` via `restart_approved_service` (requires human approval).
- If `django_app` fails due to a code or configuration error in logs, escalate to an engineer rather than repeatedly restarting.
