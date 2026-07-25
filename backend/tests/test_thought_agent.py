import json
from pathlib import Path
from urllib.error import URLError

from app.models import RawItem
from app.services.extraction import ExtractionResult
from app.services.thought_agent import LocalThoughtAgent, ThoughtInput
from app.services import thought_agent as thought_agent_module
from app.services.thought_card_service import build_thought_card_fields


ROOT = Path(__file__).resolve().parents[1]
THOUGHT_AGENT_PROMPT = ROOT / "app" / "prompts" / "thought_agent.txt"


def test_essence_analysis_skill_module_exists() -> None:
    source = thought_agent_module.essence_analysis_skill

    assert hasattr(source, "build_local_essence_analysis")
    assert hasattr(source, "sanitize_essence_analysis")


def test_thought_agent_prompt_defines_dimension_score_scale() -> None:
    source = THOUGHT_AGENT_PROMPT.read_text()

    assert "五维判断评分语义" in source
    assert "高相关" in source
    assert "0.86-0.95" in source
    assert "中高相关" in source
    assert "0.72-0.85" in source
    assert "中等相关" in source
    assert "0.50-0.71" in source
    assert "低相关" in source
    assert "0.10-0.49" in source


def test_sanitize_five_dimension_judgment_calibrates_overconfident_scores_from_text_labels() -> None:
    raw = {
        "career": {
            "score": 1.0,
            "judgment_zh": "高相关性。",
            "reason_zh": "模型认为相关。",
            "evidence_anchor": "source anchor",
        },
        "learning": {
            "score": 1.0,
            "judgment_zh": "中高相关性。",
            "reason_zh": "模型认为相关。",
            "evidence_anchor": "source anchor",
        },
        "product": {
            "score": 1.0,
            "judgment_zh": "中等相关性。",
            "reason_zh": "模型认为相关。",
            "evidence_anchor": "source anchor",
        },
        "technical": {
            "score": 1.0,
            "judgment_zh": "低相关性。",
            "reason_zh": "模型认为相关。",
            "evidence_anchor": "source anchor",
        },
        "startup": {
            "score": 1.0,
            "judgment_zh": "观察价值。",
            "reason_zh": "模型认为相关。",
            "evidence_anchor": "source anchor",
        },
    }

    result = thought_agent_module.sanitize_five_dimension_judgment(raw)

    assert set(result) == {"career", "learning", "product", "technical", "startup"}
    assert result["career"]["score"] == 0.9
    assert result["learning"]["score"] == 0.78
    assert result["product"]["score"] == 0.62
    assert result["technical"]["score"] == 0.35
    assert result["startup"]["score"] == 0.55


def make_thought_input(
    *,
    title: str = "OpenAI agents change product engineering workflows",
    viewpoint: str = "AI agents can change product engineering workflows.",
    evidence_excerpt: str = (
        "OpenAI described AI agents that help teams review code, coordinate workflow, "
        "and turn repeated product engineering work into reusable automation patterns."
    ),
    raw_text: str = (
        "OpenAI described AI agents that help product engineering teams review code, "
        "coordinate workflow, and turn repeated work into reusable automation patterns. "
        "The source connects AI tools with product delivery, developer workflow, and team learning."
    ),
) -> ThoughtInput:
    return ThoughtInput(
        person_name="Sam Altman",
        organization="OpenAI",
        role_title="CEO",
        title=title,
        source_url="https://example.com/openai-agents",
        viewpoint=viewpoint,
        summary_zh="来源内容提到 AI agent 对产品工程工作流的影响。",
        career_implication_zh="职业侧应关注团队职责如何从执行转向 AI 协作和质量把关。",
        growth_implication_zh="成长侧应练习 agent workflow、结果核验和复盘。",
        evidence_excerpt=evidence_excerpt,
        raw_text=raw_text,
        quote_type="media_summary",
        confidence_score=0.84,
    )


def test_local_thought_agent_generates_source_grounded_ai_ros_fields() -> None:
    result = LocalThoughtAgent().analyze(make_thought_input())

    assert result.resonance_reason_zh
    assert set(result.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}
    for dimension in result.five_dimension_judgment.values():
        assert {"score", "judgment_zh", "reason_zh", "evidence_anchor"}.issubset(dimension)
    assert result.next_actions
    assert result.essence_analysis["timeless_conclusion_zh"]
    assert result.essence_analysis["human_nature_zh"]
    assert result.essence_analysis["underlying_mechanism_zh"]
    assert result.essence_analysis["stability_reason_zh"]
    assert result.essence_analysis["reuse_scenarios_zh"]
    assert result.next_actions[0]["action_type"] in {
        "verify_source",
        "track_person",
        "learning",
        "product_experiment",
        "technical_experiment",
        "startup_watch",
        "archive",
    }
    assert result.knowledge_deposit_value["value_level"] in {"none", "low", "medium", "high"}
    assert result.knowledge_deposit_value["suggested_library"] in {
        "none",
        "reading_inbox",
        "pattern_library",
        "decision_library",
        "product_library",
        "technical_library",
        "startup_library",
    }
    assert "OpenAI" in result.product_implication_zh
    assert "agent" in result.technical_implication_zh.lower() or "工作流" in result.technical_implication_zh
    assert "市场" in result.startup_implication_zh or "创业" in result.startup_implication_zh
    assert "workflow_pattern" in result.pattern_tags
    assert result.decision_notes
    assert result.reusable_principle
    assert result.needs_review is False
    assert "AI-ROS 待" not in result.product_implication_zh


def test_local_thought_agent_does_not_generate_for_thin_evidence() -> None:
    result = LocalThoughtAgent().analyze(
        make_thought_input(
            title="AI update",
            evidence_excerpt="AI update.",
            raw_text="AI update.",
        )
    )

    assert result.product_implication_zh == ""
    assert result.technical_implication_zh == ""
    assert result.startup_implication_zh == ""
    assert result.resonance_reason_zh == ""
    assert result.five_dimension_judgment == {}
    assert result.next_actions == []
    assert result.essence_analysis == {}
    assert result.knowledge_deposit_value == {}
    assert result.pattern_tags == []
    assert result.decision_notes == ""
    assert result.reusable_principle == ""
    assert result.needs_review is True
    assert "证据" in result.confidence_reason


def test_local_thought_agent_generates_resonance_for_career_signal_without_pattern_tags() -> None:
    result = LocalThoughtAgent().analyze(
        make_thought_input(
            title="Elon Musk says universal income may be needed as AI affects jobs",
            viewpoint="Universal income may become a response if AI changes jobs.",
            evidence_excerpt=(
                "Elon Musk said government-issued universal income could become a response "
                "if AI replaces many jobs and changes how workers participate in the economy."
            ),
            raw_text=(
                "Elon Musk said universal income could become necessary if AI replaces many jobs. "
                "The source connects artificial intelligence with work, workers, job loss, and economic adaptation."
            ),
        )
    )

    assert result.needs_review is False
    assert result.resonance_reason_zh
    assert set(result.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}
    assert result.knowledge_deposit_value["suggested_library"] == "reading_inbox"


def test_ollama_thought_agent_uses_local_model_response(monkeypatch) -> None:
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
                                "resonance_reason_zh": "这条信号和个人 AI-ROS 有共鸣，因为它把 agent 设计和真实团队工作流连接起来。",
                                "five_dimension_judgment": {
                                    "career": {
                                        "score": 0.78,
                                        "judgment_zh": "职业侧有中高价值。",
                                        "reason_zh": "它提示团队职责会转向复核和流程设计。",
                                        "evidence_anchor": "agent 设计成可复核的工作台",
                                    },
                                    "learning": {
                                        "score": 0.8,
                                        "judgment_zh": "学习侧有中高价值。",
                                        "reason_zh": "可以转化为 agent workflow 练习。",
                                        "evidence_anchor": "workflow_pattern 和 review loop",
                                    },
                                    "product": {
                                        "score": 0.86,
                                        "judgment_zh": "产品侧有高价值。",
                                        "reason_zh": "它说明 agent 产品应支持复核。",
                                        "evidence_anchor": "不是黑盒按钮",
                                    },
                                    "technical": {
                                        "score": 0.84,
                                        "judgment_zh": "技术侧有高价值。",
                                        "reason_zh": "它提示需要 review loop 和 workflow pattern。",
                                        "evidence_anchor": "workflow_pattern 和 review loop",
                                    },
                                    "startup": {
                                        "score": 0.72,
                                        "judgment_zh": "创业侧有中等价值。",
                                        "reason_zh": "重复复核流程可能有垂直工具机会。",
                                        "evidence_anchor": "重复复核流程",
                                    },
                                },
                                "next_actions": [
                                    {
                                        "action_type": "verify_source",
                                        "priority": "high",
                                        "action_zh": "先核对原始来源和证据摘录。",
                                    }
                                ],
                                "knowledge_deposit_value": {
                                    "value_level": "high",
                                    "value_reason_zh": "可以沉淀为 agent 产品设计原则。",
                                    "reusable_principle_zh": "先让 agent 进入可复核流程，再扩展到高风险判断。",
                                    "suggested_library": "pattern_library",
                                    "pattern_tags": ["agent_pattern", "workflow_pattern"],
                                },
                                "essence_analysis": {
                                    "timeless_conclusion_zh": "人会更信任可复核的自动化，而不是无法解释的黑盒替代。",
                                    "human_nature_zh": "人在高风险协作里需要控制感、责任边界和可追溯证据。",
                                    "underlying_mechanism_zh": "信任来自可验证过程，而不只来自输出结果。",
                                    "stability_reason_zh": "无论模型能力如何变化，人对责任、风险和证据的需求都会长期存在。",
                                    "reuse_scenarios_zh": ["agent 产品设计", "审核工作流", "AI-ROS 决策库"],
                                },
                                "product_implication_zh": "产品侧应把 agent 设计成可复核的工作台，而不是黑盒按钮。",
                                "technical_implication_zh": "技术侧应沉淀 workflow_pattern 和 review loop。",
                                "startup_implication_zh": "创业侧可寻找垂直团队中重复复核流程的自动化机会。",
                                "pattern_tags": ["agent_pattern", "workflow_pattern"],
                                "decision_notes": "证据来自来源文本，可进入人工复核后再导出。",
                                "reusable_principle": "先让 agent 处理可核验的重复工作，再扩展到高风险决策。",
                                "confidence_reason": "来源包含 agent、workflow、product engineering 和复核上下文。",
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

    monkeypatch.setattr(thought_agent_module.request, "urlopen", fake_urlopen)

    result = thought_agent_module.OllamaThoughtAgent(
        base_url="http://127.0.0.1:11434",
        model="qwen2.5:7b",
    ).analyze(make_thought_input())

    assert result.resonance_reason_zh.startswith("这条信号")
    assert result.five_dimension_judgment["product"]["score"] == 0.86
    assert result.next_actions[0]["action_type"] == "verify_source"
    assert result.essence_analysis["timeless_conclusion_zh"].startswith("人会更信任")
    assert result.knowledge_deposit_value["suggested_library"] == "pattern_library"
    assert result.product_implication_zh.startswith("产品侧应")
    assert result.pattern_tags == ["agent_pattern", "workflow_pattern"]
    assert result.needs_review is False
    assert requests[0]["full_url"] == "http://127.0.0.1:11434/api/chat"
    payload = requests[0]["payload"]
    assert payload["model"] == "qwen2.5:7b"
    assert payload["stream"] is False
    assert "AI-ROS" in payload["messages"][0]["content"]
    assert "Sam Altman" in payload["messages"][1]["content"]


def test_ollama_thought_agent_returns_not_generated_when_unavailable(monkeypatch) -> None:
    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(thought_agent_module.request, "urlopen", fake_urlopen)

    class EmptyFallbackThoughtAgent:
        def analyze(self, thought_input: ThoughtInput):
            return thought_agent_module.not_generated_result("fallback has no usable thought content")

    result = thought_agent_module.OllamaThoughtAgent(
        base_url="http://127.0.0.1:11434",
        model="qwen2.5:7b",
        fallback_agent=EmptyFallbackThoughtAgent(),
    ).analyze(make_thought_input())

    assert result.product_implication_zh == ""
    assert result.technical_implication_zh == ""
    assert result.startup_implication_zh == ""
    assert result.resonance_reason_zh == ""
    assert result.five_dimension_judgment == {}
    assert result.next_actions == []
    assert result.essence_analysis == {}
    assert result.knowledge_deposit_value == {}
    assert result.pattern_tags == []


def test_ollama_thought_agent_falls_back_to_reviewable_local_draft_when_unavailable(monkeypatch) -> None:
    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(thought_agent_module.request, "urlopen", fake_urlopen)

    result = thought_agent_module.OllamaThoughtAgent(
        base_url="http://127.0.0.1:11434",
        model="gpt-oss:120b-cloud",
    ).analyze(make_thought_input())

    assert result.needs_review is True
    assert "已使用本地规则生成待复核 AI-ROS 草稿" in result.confidence_reason
    assert result.resonance_reason_zh
    assert set(result.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}
    assert result.next_actions
    assert result.knowledge_deposit_value


def test_ollama_thought_agent_accepts_valid_content_without_confidence_reason(monkeypatch) -> None:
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
                                "resonance_reason_zh": "这条信号值得关注，因为它连接了 AI、产品判断和学习行动。",
                                "five_dimension_judgment": {
                                    "career": {
                                        "score": 0.7,
                                        "judgment_zh": "职业侧有参考价值。",
                                        "reason_zh": "信号涉及工作方式变化。",
                                        "evidence_anchor": "AI work signal",
                                    }
                                },
                                "next_actions": [
                                    {
                                        "action_type": "verify_source",
                                        "priority": "high",
                                        "action_zh": "核对来源后再沉淀。",
                                    }
                                ],
                                "knowledge_deposit_value": {
                                    "value_level": "medium",
                                    "value_reason_zh": "可作为阅读收件箱条目。",
                                    "reusable_principle_zh": "先验证来源，再沉淀判断。",
                                    "suggested_library": "reading_inbox",
                                    "pattern_tags": [],
                                },
                                "product_implication_zh": "产品侧可先进入复核流程。",
                                "technical_implication_zh": "技术侧暂无强判断。",
                                "startup_implication_zh": "创业侧暂无强判断。",
                                "pattern_tags": [],
                                "decision_notes": "人工复核后再导出。",
                                "reusable_principle": "先验证来源，再沉淀判断。",
                                "needs_review": False,
                            },
                            ensure_ascii=False,
                        )
                    }
                },
                ensure_ascii=False,
            ).encode("utf-8")

    def fake_urlopen(request, timeout):
        return FakeResponse()

    monkeypatch.setattr(thought_agent_module.request, "urlopen", fake_urlopen)

    result = thought_agent_module.OllamaThoughtAgent(
        base_url="http://127.0.0.1:11434",
        model="gpt-oss:120b-cloud",
    ).analyze(make_thought_input())

    assert result.needs_review is False
    assert result.resonance_reason_zh
    assert result.confidence_reason == "Thought Agent returned valid structured content."


def test_build_thought_card_fields_preserves_reviewable_thought_draft() -> None:
    raw_item = RawItem(
        person_id=1,
        source_id=1,
        title="OpenAI agents change product engineering workflows",
        source_url="https://example.com/openai-agents",
        raw_text=make_thought_input().raw_text,
        status="processing",
    )
    extraction = ExtractionResult(
        is_relevant=True,
        quote_type="media_summary",
        viewpoint="AI agents can change product engineering workflows.",
        summary_zh="来源内容提到 AI agent 对产品工程工作流的影响。",
        career_implication_zh="职业影响。",
        growth_implication_zh="成长影响。",
        career_relevance_score=0.82,
        growth_relevance_score=0.84,
        confidence_score=0.86,
        evidence_excerpt=make_thought_input().evidence_excerpt,
    )

    class ReviewableDraftThoughtAgent:
        def analyze(self, thought_input: ThoughtInput):
            draft = LocalThoughtAgent().analyze(thought_input)
            return thought_agent_module.ThoughtResult(
                resonance_reason_zh=draft.resonance_reason_zh,
                five_dimension_judgment=draft.five_dimension_judgment,
                next_actions=draft.next_actions,
                essence_analysis=draft.essence_analysis,
                knowledge_deposit_value=draft.knowledge_deposit_value,
                product_implication_zh=draft.product_implication_zh,
                technical_implication_zh=draft.technical_implication_zh,
                startup_implication_zh=draft.startup_implication_zh,
                pattern_tags=draft.pattern_tags,
                decision_notes=draft.decision_notes,
                reusable_principle=draft.reusable_principle,
                confidence_reason="本地草稿，需要复核。",
                needs_review=True,
            )

    fields = build_thought_card_fields(
        raw_item,
        extraction,
        person_name="Sam Altman",
        organization="OpenAI",
        role_title="CEO",
        career_implication_zh="职业侧应关注团队职责如何变化。",
        growth_implication_zh="成长侧应练习 agent workflow。",
        thought_agent=ReviewableDraftThoughtAgent(),
    )

    assert fields.resonance_reason_zh
    assert set(fields.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}
    assert fields.next_actions
    assert fields.essence_analysis["timeless_conclusion_zh"]
    assert fields.knowledge_export_status == "needs_review"


def test_build_thought_card_fields_maps_generated_result() -> None:
    raw_item = RawItem(
        person_id=1,
        source_id=1,
        title="OpenAI agents change product engineering workflows",
        source_url="https://example.com/openai-agents",
        raw_text=make_thought_input().raw_text,
        status="processing",
    )
    extraction = ExtractionResult(
        is_relevant=True,
        quote_type="media_summary",
        viewpoint="AI agents can change product engineering workflows.",
        summary_zh="来源内容提到 AI agent 对产品工程工作流的影响。",
        career_implication_zh="职业影响。",
        growth_implication_zh="成长影响。",
        career_relevance_score=0.82,
        growth_relevance_score=0.84,
        confidence_score=0.86,
        evidence_excerpt=make_thought_input().evidence_excerpt,
    )

    fields = build_thought_card_fields(
        raw_item,
        extraction,
        person_name="Sam Altman",
        organization="OpenAI",
        role_title="CEO",
        career_implication_zh="职业侧应关注团队职责如何变化。",
        growth_implication_zh="成长侧应练习 agent workflow。",
        thought_agent=LocalThoughtAgent(),
    )

    assert fields.product_implication_zh
    assert fields.technical_implication_zh
    assert fields.resonance_reason_zh
    assert set(fields.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}
    assert fields.next_actions
    assert fields.essence_analysis["timeless_conclusion_zh"]
    assert fields.knowledge_deposit_value["value_level"] in {"medium", "high"}
    assert fields.pattern_tags
    assert fields.knowledge_export_status == "needs_review"
