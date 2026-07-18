import json
from urllib.error import URLError

from app.services import insight_agent as insight_agent_module
from app.services.insight_agent import InsightInput, InsightResult, LocalInsightAgent


def test_local_insight_agent_generates_source_specific_implications() -> None:
    insight = LocalInsightAgent().analyze(
        InsightInput(
            person_name="Dario Amodei",
            organization="Anthropic",
            role_title="CEO",
            title="Anthropic CEO says AI coding tools will reshape entry-level software work",
            source_url="https://example.com/anthropic-ai-work",
            viewpoint=(
                "Anthropic CEO Dario Amodei said AI coding tools could change entry-level "
                "software jobs and push workers to learn supervision skills."
            ),
            evidence_excerpt=(
                "Anthropic CEO Dario Amodei said AI coding tools could change entry-level "
                "software jobs and push workers to learn supervision skills."
            ),
            raw_text=(
                "Anthropic CEO Dario Amodei said AI coding tools could change entry-level "
                "software jobs and push workers to learn supervision skills."
            ),
            quote_type="media_summary",
        )
    )

    assert "Dario Amodei" in insight.career_implication_zh
    assert "入门" in insight.career_implication_zh or "岗位" in insight.career_implication_zh
    assert "监督" in insight.growth_implication_zh or "工具" in insight.growth_implication_zh
    assert "该信号来自原始来源文本" not in insight.career_implication_zh
    assert "可结合原文判断" not in insight.growth_implication_zh
    assert insight.needs_review is False


def test_local_insight_agent_marks_thin_evidence_for_review() -> None:
    insight = LocalInsightAgent().analyze(
        InsightInput(
            person_name="Sam Altman",
            organization="OpenAI",
            role_title="CEO",
            title="AI update",
            source_url="https://example.com/thin",
            viewpoint="AI update.",
            evidence_excerpt="AI update.",
            raw_text="AI update.",
            quote_type="media_summary",
        )
    )

    assert insight.needs_review is True
    assert "证据" in insight.confidence_reason


def test_local_insight_agent_uses_title_when_signal_is_broad() -> None:
    insight = LocalInsightAgent().analyze(
        InsightInput(
            person_name="David Autor",
            organization="MIT",
            role_title="Professor",
            title="MIT research examines how AI changes labor-market tasks",
            source_url="https://example.com/mit-ai-labor",
            viewpoint="MIT research examines how AI changes labor-market tasks.",
            evidence_excerpt="MIT research examines how AI changes labor-market tasks.",
            raw_text="MIT research examines how AI changes labor-market tasks.",
            quote_type="media_summary",
        )
    )

    assert "MIT research" in insight.career_implication_zh
    assert "MIT research" in insight.growth_implication_zh


def test_ollama_insight_agent_uses_local_model_response(monkeypatch) -> None:
    requests: list[dict[str, object]] = []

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
                                "career_implication_zh": "职业侧应评估客服和知识工作岗位如何被 AI 重新分工。",
                                "growth_implication_zh": "成长侧应练习提示词、结果核验和跨工具工作流设计。",
                                "confidence_reason": "来源证据包含人物、组织、岗位和工作变化。",
                                "needs_review": False,
                            },
                            ensure_ascii=False,
                        )
                    }
                },
                ensure_ascii=False,
            ).encode("utf-8")

    def fake_urlopen(request, timeout):
        requests.append(
            {
                "full_url": request.full_url,
                "timeout": timeout,
                "payload": json.loads(request.data.decode("utf-8")),
            }
        )
        return FakeResponse()

    monkeypatch.setattr(insight_agent_module.request, "urlopen", fake_urlopen)

    insight = insight_agent_module.OllamaInsightAgent(
        base_url="http://127.0.0.1:11434",
        model="qwen2.5:7b",
    ).analyze(
        InsightInput(
            person_name="Yann LeCun",
            organization="Meta AI",
            role_title="Chief AI Scientist",
            title="Yann LeCun refutes AI job apocalypse claim",
            source_url="https://example.com/yann-ai-jobs",
            viewpoint="Yann LeCun argued that AI will transform work rather than erase most jobs.",
            evidence_excerpt="Yann LeCun argued that AI will transform work rather than erase most jobs.",
            raw_text="Yann LeCun argued that AI will transform work rather than erase most jobs.",
            quote_type="media_summary",
        )
    )

    assert insight.career_implication_zh.startswith("职业侧应评估")
    assert insight.growth_implication_zh.startswith("成长侧应练习")
    assert insight.needs_review is False
    assert requests[0]["full_url"] == "http://127.0.0.1:11434/api/chat"
    payload = requests[0]["payload"]
    assert payload["model"] == "qwen2.5:7b"
    assert payload["stream"] is False
    assert payload["options"]["num_predict"] == 360
    assert "Yann LeCun" in payload["messages"][1]["content"]


def test_ollama_insight_agent_falls_back_when_local_model_is_unavailable(monkeypatch) -> None:
    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(insight_agent_module.request, "urlopen", fake_urlopen)

    class FixedFallbackAgent:
        def analyze(self, insight_input: InsightInput) -> InsightResult:
            return InsightResult(
                career_implication_zh="本地回退职业启示。",
                growth_implication_zh="本地回退成长启示。",
                confidence_reason="回退规则可用。",
                needs_review=False,
            )

    insight = insight_agent_module.OllamaInsightAgent(
        base_url="http://127.0.0.1:11434",
        model="qwen2.5:7b",
        fallback_agent=FixedFallbackAgent(),
    ).analyze(
        InsightInput(
            person_name="Sam Altman",
            organization="OpenAI",
            role_title="CEO",
            title="OpenAI work update",
            source_url="https://example.com/openai",
            viewpoint="OpenAI work update.",
            evidence_excerpt="OpenAI work update.",
            raw_text="OpenAI work update.",
            quote_type="media_summary",
        )
    )

    assert insight.career_implication_zh == insight_agent_module.OLLAMA_UNAVAILABLE_CAREER
    assert insight.growth_implication_zh == insight_agent_module.OLLAMA_UNAVAILABLE_GROWTH
    assert insight.needs_review is True
    assert "Ollama 智能体不可用" in insight.confidence_reason


def test_get_insight_agent_defaults_to_ollama(monkeypatch) -> None:
    monkeypatch.setattr(insight_agent_module.settings, "insight_agent_provider", "ollama")
    monkeypatch.setattr(insight_agent_module.settings, "ollama_base_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(insight_agent_module.settings, "ollama_model", "qwen2.5:7b")

    agent = insight_agent_module.get_insight_agent()

    assert isinstance(agent, insight_agent_module.OllamaInsightAgent)
