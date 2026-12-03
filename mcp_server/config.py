from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class MCPSettings(BaseSettings):
    """Configuration for the OpsPilot MCP Server."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    lab_compose_project: str = "opspilot-lab"
    lab_compose_file: str = str(PROJECT_ROOT / "lab" / "docker-compose.yml")
    lab_nginx_url: str = "http://127.0.0.1:8080"
    mcp_command_timeout_seconds: int = 15


def get_mcp_settings() -> MCPSettings:
    return MCPSettings()
