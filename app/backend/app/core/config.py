from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env relative to backend root (app/backend/), so it loads regardless of cwd
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _BACKEND_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Supabase
    supabase_url: str = ""
    supabase_service_role_key: str = ""

    # Tavily
    tavily_api_key: str = ""

    # Google Trends MCP
    google_trends_mcp_url: str = "http://google-trends-mcp:8080"

    # LLM (use one)
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # MCP JWT (optional; dev use test token, production can use Supabase JWT)
    mcp_jwt_token: str | None = None

    # Chat memory
    chat_history_limit: int = 20

    # CORS
    cors_origins: str = "http://localhost:5173"

    # Rate limiting
    rate_limit_per_minute: int = 60

    # Server (for run.py; use 8001 if 8000 gives WinError 10013 on Windows)
    port: int = 8000

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def get_settings() -> Settings:
    return Settings()
