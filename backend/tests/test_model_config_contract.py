from pathlib import Path

from app.config import BACKEND_DIR, PROJECT_ENV_FILE, Settings


ROOT = Path(__file__).resolve().parents[2]


def test_local_ollama_default_uses_project_model() -> None:
    settings = Settings(_env_file=None)

    assert settings.insight_agent_provider == "ollama"
    assert settings.thought_agent_provider == "ollama"
    assert settings.score_agent_provider == "ollama"
    assert settings.ollama_base_url == "http://127.0.0.1:11434"
    assert settings.ollama_model == "qwen2.5-coder:7b"


def test_runtime_env_file_uses_project_root_absolute_path() -> None:
    env_file = Settings.model_config["env_file"]

    assert env_file == str(PROJECT_ENV_FILE)
    assert Path(env_file).is_absolute()
    assert Path(env_file).name == ".env"


def test_relative_sqlite_database_url_resolves_against_backend_dir() -> None:
    settings = Settings(_env_file=None, database_url="sqlite:///./custom.db")

    assert settings.database_url == f"sqlite:///{BACKEND_DIR / './custom.db'}"


def test_absolute_sqlite_database_url_is_preserved() -> None:
    database_url = "sqlite:////tmp/ai-era-signals.db"

    settings = Settings(_env_file=None, database_url=database_url)

    assert settings.database_url == database_url


def test_in_memory_sqlite_database_url_is_preserved() -> None:
    database_url = "sqlite:///:memory:"

    settings = Settings(_env_file=None, database_url=database_url)

    assert settings.database_url == database_url


def test_documented_ollama_model_matches_runtime_default() -> None:
    env_example = (ROOT / ".env.example").read_text()
    readme = (ROOT / "README.md").read_text()

    assert "BACKEND_OLLAMA_MODEL=qwen2.5-coder:7b" in env_example
    assert "BACKEND_OLLAMA_MODEL=qwen2.5-coder:7b" in readme
    assert "BACKEND_OLLAMA_MODEL=gpt-oss:120b-cloud" not in env_example
    assert "BACKEND_OLLAMA_MODEL=gpt-oss:120b-cloud" not in readme
    assert "BACKEND_SCORE_AGENT_PROVIDER=ollama" in env_example
    assert "BACKEND_SCORE_AGENT_PROVIDER=ollama" in readme
