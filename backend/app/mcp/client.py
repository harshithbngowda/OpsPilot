"""MCP Client Adapter for communicating with the OpsPilot MCP Server over stdio."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, get_settings
from app.models.tool_execution import ToolExecution

logger = logging.getLogger("opspilot.backend.mcp")


class MCPClientAdapter:
    """Async client adapter for discovering and invoking OpsPilot MCP tools."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _server_params(self) -> StdioServerParameters:
        env = os.environ.copy()
        existing_pp = env.get("PYTHONPATH", "")
        root_str = str(PROJECT_ROOT)
        env["PYTHONPATH"] = f"{root_str}{os.pathsep}{existing_pp}" if existing_pp else root_str
        return StdioServerParameters(
            command=self.settings.mcp_server_python,
            args=[self.settings.mcp_server_script],
            env=env,
        )

    async def list_tools(self) -> list[dict[str, Any]]:
        """Connect to the MCP server and discover available tools."""
        async with stdio_client(self._server_params()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                response = await session.list_tools()
                return [
                    {
                        "name": tool.name,
                        "description": tool.description or "",
                        "input_schema": tool.inputSchema,
                    }
                    for tool in response.tools
                ]

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        db: Session | None = None,
        incident_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Invoke an MCP tool over stdio and optionally persist an audit record."""
        args = arguments or {}
        start = time.perf_counter()
        status = "success"
        error_msg: str | None = None
        parsed_result: dict[str, Any] | None = None

        try:
            async with stdio_client(self._server_params()) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, args)
                    raw_text = ""
                    if result.content:
                        raw_text = getattr(result.content[0], "text", str(result.content[0]))
                    try:
                        parsed_result = json.loads(raw_text) if raw_text else {"ok": False}
                    except json.JSONDecodeError:
                        parsed_result = {"ok": not result.isError, "raw": raw_text}

                    if result.isError or parsed_result.get("rejected"):
                        status = "denied" if parsed_result.get("rejected") else "error"
                        error_msg = parsed_result.get("error") or raw_text
                    elif parsed_result.get("ok") is False:
                        status = "error"
                        error_msg = parsed_result.get("error")
        except Exception as exc:
            logger.exception("MCP tool call '%s' failed", tool_name)
            status = "error"
            error_msg = str(exc)
            parsed_result = {"ok": False, "error": error_msg}

        duration_ms = int((time.perf_counter() - start) * 1000)

        if db is not None:
            record = ToolExecution(
                incident_id=incident_id,
                tool_name=tool_name,
                arguments=args,
                status=status,
                is_write_action=False,
                duration_ms=duration_ms,
                result=parsed_result,
                error_message=error_msg,
            )
            db.add(record)
            db.commit()

        return parsed_result or {"ok": False, "error": error_msg or "Unknown MCP error"}


def get_mcp_client() -> MCPClientAdapter:
    return MCPClientAdapter()
