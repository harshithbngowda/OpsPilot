"""Read-only Docker & service health inspection tools for the opspilot-lab project."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from typing import Any

import httpx

from mcp_server.config import get_mcp_settings
from mcp_server.security import (
    ALLOWED_SERVICES,
    ToolValidationError,
    validate_log_tail,
    validate_service_name,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_docker(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Execute a fixed-argument Docker CLI command safely with shell=False and timeout."""
    settings = get_mcp_settings()
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        shell=False,
        timeout=settings.mcp_command_timeout_seconds,
        check=False,
    )


def _parse_compose_ps_json(raw: str) -> list[dict[str, Any]]:
    """Parse `docker compose ps --format json` output (supports JSON array or NDJSON)."""
    text = raw.strip()
    if not text:
        return []
    if text.startswith("["):
        parsed = json.loads(text)
        return parsed if isinstance(parsed, list) else []
    items: list[dict[str, Any]] = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            items.append(json.loads(line))
    return items


def list_project_services() -> dict[str, Any]:
    """List all services in the opspilot-lab Docker Compose project."""
    settings = get_mcp_settings()
    try:
        proc = _run_docker(
            [
                "compose",
                "-p",
                settings.lab_compose_project,
                "-f",
                settings.lab_compose_file,
                "ps",
                "--all",
                "--format",
                "json",
            ]
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error": "Docker command timed out while listing project services.",
            "project": settings.lab_compose_project,
            "observed_at": _utc_now_iso(),
        }
    except OSError as exc:
        return {
            "ok": False,
            "error": f"Docker CLI unavailable: {exc}",
            "project": settings.lab_compose_project,
            "observed_at": _utc_now_iso(),
        }

    if proc.returncode != 0:
        return {
            "ok": False,
            "error": proc.stderr.strip() or f"docker compose ps exited with {proc.returncode}",
            "project": settings.lab_compose_project,
            "observed_at": _utc_now_iso(),
        }

    raw_items = _parse_compose_ps_json(proc.stdout)
    services: list[dict[str, Any]] = []
    for item in raw_items:
        svc_name = item.get("Service", "")
        if svc_name in ALLOWED_SERVICES:
            services.append(
                {
                    "service": svc_name,
                    "container_name": item.get("Name"),
                    "state": item.get("State"),
                    "health": item.get("Health") or "unknown",
                    "status": item.get("Status"),
                    "publishers": item.get("Publishers", []),
                }
            )

    return {
        "ok": True,
        "project": settings.lab_compose_project,
        "allowed_services": sorted(ALLOWED_SERVICES.keys()),
        "services": services,
        "observed_at": _utc_now_iso(),
    }


def get_container_status(service: str) -> dict[str, Any]:
    """Inspect detailed Docker status for an allow-listed opspilot-lab service."""
    validated = validate_service_name(service)
    container_name = str(ALLOWED_SERVICES[validated]["container_name"])

    try:
        proc = _run_docker(["inspect", container_name])
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": "Docker inspect timed out.",
            "observed_at": _utc_now_iso(),
        }
    except OSError as exc:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": f"Docker CLI unavailable: {exc}",
            "observed_at": _utc_now_iso(),
        }

    if proc.returncode != 0:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": proc.stderr.strip() or f"Container '{container_name}' not found.",
            "observed_at": _utc_now_iso(),
        }

    data = json.loads(proc.stdout)
    if not data:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": "Empty docker inspect response.",
            "observed_at": _utc_now_iso(),
        }

    info = data[0]
    state = info.get("State", {})
    health = state.get("Health", {})
    config = info.get("Config", {})

    return {
        "ok": True,
        "service": validated,
        "container_name": container_name,
        "container_id": info.get("Id", "")[:12],
        "image": config.get("Image"),
        "running": bool(state.get("Running", False)),
        "status": state.get("Status"),
        "exit_code": state.get("ExitCode"),
        "oom_killed": bool(state.get("OOMKilled", False)),
        "restart_count": info.get("RestartCount", 0),
        "started_at": state.get("StartedAt"),
        "finished_at": state.get("FinishedAt"),
        "health_status": health.get("Status", "none"),
        "observed_at": _utc_now_iso(),
    }


def get_container_logs(service: str, tail: int = 50) -> dict[str, Any]:
    """Retrieve bounded recent logs for an allow-listed opspilot-lab service."""
    validated = validate_service_name(service)
    bounded_tail = validate_log_tail(tail)
    container_name = str(ALLOWED_SERVICES[validated]["container_name"])

    try:
        proc = _run_docker(["logs", "--tail", str(bounded_tail), "--timestamps", container_name])
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": "Docker logs command timed out.",
            "observed_at": _utc_now_iso(),
        }
    except OSError as exc:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": f"Docker CLI unavailable: {exc}",
            "observed_at": _utc_now_iso(),
        }

    if proc.returncode != 0:
        return {
            "ok": False,
            "service": validated,
            "container_name": container_name,
            "error": proc.stderr.strip() or f"Failed to read logs for '{container_name}'.",
            "observed_at": _utc_now_iso(),
        }

    combined = "\n".join(part for part in [proc.stdout.strip(), proc.stderr.strip()] if part)
    lines = combined.splitlines()[-bounded_tail:] if combined else []

    return {
        "ok": True,
        "service": validated,
        "container_name": container_name,
        "tail_requested": bounded_tail,
        "line_count": len(lines),
        "logs": lines,
        "observed_at": _utc_now_iso(),
    }


def get_service_health(service: str) -> dict[str, Any]:
    """Check actual service health via Docker inspect and HTTP health endpoint (if exposed)."""
    validated = validate_service_name(service)
    spec = ALLOWED_SERVICES[validated]
    container_status = get_container_status(validated)
    health_url = spec.get("health_url")

    http_check: dict[str, Any] | None = None
    if isinstance(health_url, str):
        try:
            with httpx.Client(trust_env=False, timeout=5.0) as client:
                resp = client.get(health_url)
            http_check = {
                "url": health_url,
                "reachable": True,
                "status_code": resp.status_code,
                "healthy": 200 <= resp.status_code < 300,
                "body": resp.text[:500],
            }
        except httpx.HTTPError as exc:
            http_check = {
                "url": health_url,
                "reachable": False,
                "status_code": None,
                "healthy": False,
                "error": str(exc),
            }

    container_running = bool(container_status.get("running", False))
    container_health = container_status.get("health_status", "none")

    if http_check is not None:
        overall_healthy = container_running and bool(http_check["healthy"])
    else:
        overall_healthy = container_running and container_health == "healthy"

    return {
        "ok": bool(container_status.get("ok", False)),
        "service": validated,
        "overall_healthy": overall_healthy,
        "container_running": container_running,
        "container_health": container_health,
        "http_check": http_check,
        "observed_at": _utc_now_iso(),
    }


def inspect_service_dependencies(service: str) -> dict[str, Any]:
    """Inspect configured dependencies for an allow-listed service and their current status."""
    validated = validate_service_name(service)
    deps: list[str] = list(ALLOWED_SERVICES[validated]["depends_on"])  # type: ignore[arg-type]

    dep_statuses: list[dict[str, Any]] = []
    for dep in deps:
        status = get_container_status(dep)
        dep_statuses.append(
            {
                "service": dep,
                "running": bool(status.get("running", False)),
                "status": status.get("status"),
                "health_status": status.get("health_status"),
                "ok": bool(status.get("ok", False)),
            }
        )

    return {
        "ok": True,
        "service": validated,
        "depends_on": deps,
        "dependencies": dep_statuses,
        "observed_at": _utc_now_iso(),
    }
