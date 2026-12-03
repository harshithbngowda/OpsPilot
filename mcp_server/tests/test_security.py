import pytest

from mcp_server.security import (
    ALLOWED_SERVICES,
    ToolValidationError,
    validate_log_tail,
    validate_service_name,
)


def test_allowed_services_only_contains_lab_services():
    assert set(ALLOWED_SERVICES.keys()) == {"django_app", "lab_postgres", "nginx"}


@pytest.mark.parametrize("service", ["django_app", "lab_postgres", "nginx", " django_app "])
def test_validate_service_name_accepts_allow_listed(service: str):
    assert validate_service_name(service) in ALLOWED_SERVICES


@pytest.mark.parametrize(
    "bad_service",
    [
        "",
        "postgres",
        "opspilot-postgres",
        "django_app; rm -rf /",
        "django_app && whoami",
        "../etc/passwd",
        123,
    ],
)
def test_validate_service_name_rejects_disallowed(bad_service):
    with pytest.raises(ToolValidationError):
        validate_service_name(bad_service)  # type: ignore[arg-type]


@pytest.mark.parametrize("tail", [1, 50, 200])
def test_validate_log_tail_accepts_bounds(tail: int):
    assert validate_log_tail(tail) == tail


@pytest.mark.parametrize("bad_tail", [0, -5, 201, 1000, True, "50"])
def test_validate_log_tail_rejects_out_of_bounds(bad_tail):
    with pytest.raises(ToolValidationError):
        validate_log_tail(bad_tail)  # type: ignore[arg-type]
