"""Server-side input validation and allow-lists for OpsPilot MCP tools."""

ALLOWED_SERVICES: dict[str, dict[str, object]] = {
    "django_app": {
        "container_name": "opspilot-lab-django",
        "depends_on": ["lab_postgres"],
        "health_url": "http://127.0.0.1:8080/health/",
        "health_via": "nginx_proxy",
    },
    "lab_postgres": {
        "container_name": "opspilot-lab-postgres",
        "depends_on": [],
        "health_url": None,
        "health_via": "docker_healthcheck",
    },
    "nginx": {
        "container_name": "opspilot-lab-nginx",
        "depends_on": ["django_app"],
        "health_url": "http://127.0.0.1:8080/nginx-health",
        "health_via": "direct_http",
    },
}

MIN_LOG_TAIL = 1
MAX_LOG_TAIL = 200


class ToolValidationError(ValueError):
    """Raised when an MCP tool receives an invalid or disallowed argument."""


def validate_service_name(service: str) -> str:
    """Validate that `service` is in the strict opspilot-lab allow-list."""
    if not isinstance(service, str):
        raise ToolValidationError("Service name must be a string.")
    cleaned = service.strip()
    if cleaned not in ALLOWED_SERVICES:
        allowed = ", ".join(sorted(ALLOWED_SERVICES.keys()))
        raise ToolValidationError(
            f"Service '{cleaned}' is not in the opspilot-lab allow-list ({allowed})."
        )
    return cleaned


def validate_log_tail(tail: int) -> int:
    """Validate and bound the requested number of log lines."""
    if not isinstance(tail, int) or isinstance(tail, bool):
        raise ToolValidationError("Parameter 'tail' must be an integer.")
    if tail < MIN_LOG_TAIL or tail > MAX_LOG_TAIL:
        raise ToolValidationError(
            f"Parameter 'tail' must be between {MIN_LOG_TAIL} and {MAX_LOG_TAIL}."
        )
    return tail
