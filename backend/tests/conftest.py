import pytest

from app.config import settings
from app.services import insight_agent as insight_agent_module
from app.services import extraction as extraction_module
from app.services import thought_agent as thought_agent_module


@pytest.fixture(autouse=True)
def use_local_insight_agent_by_default(monkeypatch):
    monkeypatch.setattr(settings, "langfuse_enabled", False)
    monkeypatch.setattr(extraction_module.settings, "score_agent_provider", "local")
    monkeypatch.setattr(insight_agent_module.settings, "insight_agent_provider", "local")
    monkeypatch.setattr(thought_agent_module.settings, "thought_agent_provider", "local")
