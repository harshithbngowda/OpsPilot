from functools import lru_cache
from pathlib import Path
from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    opspilot_env: str = "development"
    opspilot_host: str = "127.0.0.1"
    opspilot_port: int = 8000
    opspilot_log_level: str = "INFO"

    # Control-plane PostgreSQL + pgvector
    opspilot_db_host: str = "127.0.0.1"
    opspilot_db_port: int = 5432
    opspilot_db_name: str = "opspilot"
    opspilot_db_user: str = "opspilot"
    opspilot_db_password: str = "opspilot_local_dev_pw"

    # MCP Server & Lab Isolation
    lab_compose_project: str = "opspilot-lab"
    lab_nginx_url: str = "http://127.0.0.1:8080"
    lab_django_health_url: str = "http://127.0.0.1:8080/health/"
    mcp_command_timeout_seconds: int = 15
    mcp_server_python: str = str(PROJECT_ROOT / ".venv" / "Scripts" / "python.exe")
    mcp_server_script: str = str(PROJECT_ROOT / "mcp_server" / "server.py")

    # Local LLM (Ollama)
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_chat_model: str = "qwen2.5:3b"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_timeout_seconds: int = 240
    llm_max_tool_calls: int = 5
    llm_max_structured_retries: int = 2
    langgraph_max_steps: int = 12

    @computed_field
    @property
    def database_url(self) -> str:
        """Construct the SQLAlchemy PostgreSQL connection URL."""
        return (
            f"postgresql+psycopg2://{self.opspilot_db_user}:{self.opspilot_db_password}"
            f"@{self.opspilot_db_host}:{self.opspilot_db_port}/{self.opspilot_db_name}"
        )

    @computed_field
    @property
    def checkpoint_database_url(self) -> str:
        """Construct the psycopg3 PostgreSQL connection URL for LangGraph AsyncPostgresSaver."""
        return (
            f"postgresql://{self.opspilot_db_user}:{self.opspilot_db_password}"
            f"@{self.opspilot_db_host}:{self.opspilot_db_port}/{self.opspilot_db_name}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
