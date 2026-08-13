import json
from urllib.error import URLError

import pytest

from app.services import extraction as extraction_module
from app.services import thought_agent as thought_agent_module
from app.services.extraction import OllamaScoreAgent, ScoreInput
from app.services.thought_agent import OllamaThoughtAgent, ThoughtInput


def make_thought_input() -> ThoughtInput:
    return ThoughtInput(
        person_name="Sam Altman",
        organization="OpenAI",
        role_title="CEO",
        title="OpenAI agents change product engineering workflows",
        source_url="https://example.com/openai-agents",
        viewpoint="AI agents can change product engineering workflows.",
        summary_zh="来源内容提到 AI agent 对产品工程工作流的影响。",
        career_implication_zh="职业侧应关注团队职责如何从执行转向 AI 协作和质量把关。",
        growth_implication_zh="成长侧应练习 agent workflow、结果核验和复盘。",
        evidence_excerpt=(
            "OpenAI described AI agents that help teams review code, coordinate workflow, "
            "and turn repeated product engineering work into reusable automation patterns."
        ),
        raw_text=(
            "OpenAI described AI agents that help product engineering teams review code, "
            "coordinate workflow, and turn repeated work into reusable automation patterns."
        ),
        quote_type="media_summary",
        confidence_score=0.84,
    )


def test_ollama_debug_logs_request_and_success(monkeypatch, capsys) -> None:
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def read(self) -> bytes:
            return json.dumps(
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "career_relevance_score": 0.67,
                                "growth_relevance_score": 0.91,
                                "confidence_score": 0.84,
                            }
                        )
                    }
                }
            ).encode("utf-8")

    def fake_urlopen(request, timeout):
        return FakeResponse()

    monkeypatch.setattr(extraction_module.settings, "ollama_debug", True, raising=False)
    monkeypatch.setattr(extraction_module.settings, "run_id", "debug-test-run")
    monkeypatch.setattr(extraction_module.request, "urlopen", fake_urlopen)

    result = OllamaScoreAgent(
        base_url="http://127.0.0.1:11434",
        model="gpt-oss:120b-cloud",
        num_predict=240,
    ).score(
        ScoreInput(
            title="AI learning signal",
            raw_text="AI tools are changing how employees learn new skills and improve work.",
            evidence_excerpt="AI tools are changing how employees learn new skills and improve work.",
            viewpoint="AI tools are changing employee learning.",
            quote_type="media_summary",
        )
    )

    stderr = capsys.readouterr().err
    assert result.confidence_score == 0.84
    assert "[run=debug-test-run]" in stderr
    assert "[ollama][score][request]" in stderr
    assert "model=gpt-oss:120b-cloud" in stderr
    assert "url=http://127.0.0.1:11434/api/chat" in stderr
    assert "num_predict=240" in stderr
    assert "[ollama][score][success]" in stderr
    assert "response_chars=" in stderr


def test_ollama_strict_raises_instead_of_falling_back(monkeypatch, capsys) -> None:
    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    class FallbackMustNotRun:
        def analyze(self, thought_input):
            raise AssertionError("strict mode should not call fallback")

    monkeypatch.setattr(thought_agent_module.settings, "ollama_debug", True, raising=False)
    monkeypatch.setattr(thought_agent_module.settings, "ollama_strict", True, raising=False)
    monkeypatch.setattr(thought_agent_module.settings, "run_id", "strict-test-run")
    monkeypatch.setattr(thought_agent_module.request, "urlopen", fake_urlopen)

    with pytest.raises(RuntimeError, match="Ollama Thought Agent failed"):
        OllamaThoughtAgent(
            base_url="http://127.0.0.1:11434",
            model="gpt-oss:120b-cloud",
            fallback_agent=FallbackMustNotRun(),
        ).analyze(make_thought_input())

    stderr = capsys.readouterr().err
    assert "[run=strict-test-run]" in stderr
    assert "[ollama][thought][request]" in stderr
    assert "[ollama][thought][failure]" in stderr
    assert "connection refused" in stderr
