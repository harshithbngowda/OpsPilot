import json
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SERVER_SCRIPT = PROJECT_ROOT / "mcp_server" / "server.py"


def _server_params() -> StdioServerParameters:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    return StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
        env=env,
    )


@pytest.mark.asyncio
async def test_mcp_tool_discovery_and_no_write_tools():
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {t.name for t in tools.tools}
            assert names == {
                "list_project_services",
                "get_container_status",
                "get_container_logs",
                "get_service_health",
                "inspect_service_dependencies",
            }
            assert "restart_approved_service" not in names


@pytest.mark.asyncio
async def test_mcp_real_docker_inspection_and_rejection():
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            svc_res = await session.call_tool("list_project_services", {})
            svc_data = json.loads(svc_res.content[0].text)
            assert svc_data["ok"] is True
            assert svc_data["project"] == "opspilot-lab"
            found = {s["service"] for s in svc_data["services"]}
            assert {"django_app", "lab_postgres", "nginx"}.issubset(found)

            status_res = await session.call_tool("get_container_status", {"service": "django_app"})
            status_data = json.loads(status_res.content[0].text)
            assert status_data["ok"] is True
            assert status_data["running"] is True

            logs_res = await session.call_tool(
                "get_container_logs", {"service": "django_app", "tail": 10}
            )
            logs_data = json.loads(logs_res.content[0].text)
            assert logs_data["ok"] is True
            assert logs_data["line_count"] <= 10

            health_res = await session.call_tool("get_service_health", {"service": "django_app"})
            health_data = json.loads(health_res.content[0].text)
            assert health_data["ok"] is True
            assert health_data["overall_healthy"] is True

            dep_res = await session.call_tool(
                "inspect_service_dependencies", {"service": "nginx"}
            )
            dep_data = json.loads(dep_res.content[0].text)
            assert dep_data["ok"] is True
            assert dep_data["depends_on"] == ["django_app"]

            bad_res = await session.call_tool(
                "get_container_status", {"service": "unauthorized_container"}
            )
            bad_data = json.loads(bad_res.content[0].text)
            assert bad_data["ok"] is False
            assert bad_data["rejected"] is True
