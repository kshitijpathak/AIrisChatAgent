from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "AIrisChatAgent"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+asyncpg://airis:airis_dev_only@localhost:5432/airis"
    )
    cors_origins: str = "http://localhost:3000"
    llm_provider: str = "none"
    llm_api_key: str = ""
    llm_model: str = ""
    admin_dashboard_token: str = ""
    log_level: str = "INFO"
    session_ttl_hours: int = 24

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
