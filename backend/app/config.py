from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "ai_era_signals.db"


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"
    review_confidence_threshold: float = 0.72
    insight_agent_provider: str = "ollama"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    ollama_timeout_seconds: float = 45.0
    ollama_num_predict: int = 360
    openai_api_key: str = ""
    openai_model: str = "gpt-5.6"

    model_config = SettingsConfigDict(
        env_prefix="BACKEND_",
        env_file="../.env",
        extra="ignore",
    )


settings = Settings()
