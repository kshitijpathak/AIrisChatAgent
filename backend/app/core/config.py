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
    llm_model: str = ""
    openai_api_key: str = ""
    llm_data_sharing_approved: bool = False
    admin_dashboard_token: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    intake_notification_email: str = ""
    smtp_use_ssl: bool = False
    email_include_patient_data: bool = False
    email_data_sharing_approved: bool = False
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
