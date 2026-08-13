from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DB_PATH = BACKEND_DIR / "ai_era_signals.db"
PROJECT_ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"
    review_confidence_threshold: float = 0.72
    insight_agent_provider: str = "ollama"
    thought_agent_provider: str = "ollama"
    score_agent_provider: str = "ollama"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    ollama_timeout_seconds: float = 120.0
    ollama_num_predict: int = 360
    thought_ollama_num_predict: int = 4096
    score_ollama_num_predict: int = 240
    ollama_debug: bool = False
    ollama_strict: bool = False
    run_id: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-5.6"
    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    phoenix_enabled: bool = False
    phoenix_port: int = 6006
    admin_emails: str = ""
    app_public_url: str = "http://localhost:3000"
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    auth_email_mode: str = "dev"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "no-reply@localhost"
    smtp_use_tls: bool = True

    @field_validator("database_url")
    @classmethod
    def normalize_sqlite_database_url(cls, value: str) -> str:
        sqlite_prefix = "sqlite:///"
        if not value.startswith(sqlite_prefix) or value == "sqlite:///:memory:":
            return value

        database_path = value.removeprefix(sqlite_prefix)
        if database_path.startswith("/"):
            return value

        return f"sqlite:///{BACKEND_DIR / database_path}"

    model_config = SettingsConfigDict(
        env_prefix="BACKEND_",
        env_file=str(PROJECT_ENV_FILE),
        extra="ignore",
    )


settings = Settings()
