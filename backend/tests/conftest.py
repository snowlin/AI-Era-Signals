import pytest

from app.services import insight_agent as insight_agent_module


@pytest.fixture(autouse=True)
def use_local_insight_agent_by_default(monkeypatch):
    monkeypatch.setattr(insight_agent_module.settings, "insight_agent_provider", "local")
