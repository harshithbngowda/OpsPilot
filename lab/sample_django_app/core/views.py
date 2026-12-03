import logging
import os
import time
from pathlib import Path

from django.db import OperationalError, connection
from django.http import HttpResponse, JsonResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest

logger = logging.getLogger("opspilot.lab.django")

FAULT_FILE = Path(os.environ.get("FAULT_MODE_FILE", "/tmp/opspilot_fault_mode"))

REQUEST_COUNT = Counter(
    "lab_django_requests_total",
    "Total HTTP requests to the sample Django app",
    ["endpoint", "status"],
)
APP_HEALTHY = Gauge(
    "lab_django_healthy",
    "1 if Django app and database are healthy, 0 otherwise",
)


def _get_fault_mode() -> str:
    """Read the current fault injection mode from FAULT_FILE if present."""
    if FAULT_FILE.exists():
        return FAULT_FILE.read_text(encoding="utf-8").strip().lower()
    return "none"


def _check_database() -> tuple[bool, str]:
    """Execute a lightweight SELECT 1 against PostgreSQL to verify connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.fetchone()
        return True, "connected"
    except OperationalError as exc:
        logger.error("Database connectivity check failed: %s", exc)
        return False, str(exc)


def index(request):
    """Root endpoint returning application status or simulated HTTP 500."""
    fault = _get_fault_mode()
    if fault == "http_500":
        logger.error("Simulated HTTP 500 fault active on /")
        REQUEST_COUNT.labels(endpoint="/", status="500").inc()
        return JsonResponse(
            {"error": "Internal Server Error (simulated fault: http_500)"},
            status=500,
        )

    if fault == "high_cpu":
        logger.warning("Simulated high CPU load active (bounded 1.5s burn)")
        deadline = time.monotonic() + 1.5
        x = 0
        while time.monotonic() < deadline:
            x += 1

    db_ok, db_detail = _check_database()
    status_code = 200 if db_ok else 503
    REQUEST_COUNT.labels(endpoint="/", status=str(status_code)).inc()
    return JsonResponse(
        {
            "service": "opspilot-sample-django",
            "status": "ok" if db_ok else "degraded",
            "database": db_detail,
        },
        status=status_code,
    )


def health(request):
    """Health check endpoint used by Docker, Nginx, and OpsPilot verification."""
    fault = _get_fault_mode()
    if fault == "health_fail":
        APP_HEALTHY.set(0)
        logger.error("Health check failed due to active fault_mode=health_fail")
        REQUEST_COUNT.labels(endpoint="/health/", status="503").inc()
        return JsonResponse(
            {"status": "unhealthy", "reason": "health_fail fault active"},
            status=503,
        )

    if fault == "http_500":
        APP_HEALTHY.set(0)
        logger.error("Health check returning 500 due to active fault_mode=http_500")
        REQUEST_COUNT.labels(endpoint="/health/", status="500").inc()
        return JsonResponse(
            {"status": "unhealthy", "reason": "http_500 fault active"},
            status=500,
        )

    db_ok, db_detail = _check_database()
    if not db_ok:
        APP_HEALTHY.set(0)
        REQUEST_COUNT.labels(endpoint="/health/", status="503").inc()
        return JsonResponse(
            {"status": "unhealthy", "database": db_detail},
            status=503,
        )

    APP_HEALTHY.set(1)
    REQUEST_COUNT.labels(endpoint="/health/", status="200").inc()
    return JsonResponse({"status": "healthy", "database": "connected"}, status=200)


def api_status(request):
    """Simple JSON API endpoint for smoke testing."""
    db_ok, db_detail = _check_database()
    REQUEST_COUNT.labels(endpoint="/api/status/", status="200" if db_ok else "503").inc()
    return JsonResponse(
        {
            "service": "django_app",
            "database_connected": db_ok,
            "database_detail": db_detail,
            "fault_mode": _get_fault_mode(),
        },
        status=200 if db_ok else 503,
    )


def metrics(request):
    """Prometheus metrics endpoint."""
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)
