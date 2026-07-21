from datetime import UTC, datetime
import json
from urllib.error import URLError

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.services import idea_review as idea_review_module
from app.services.idea_review import IdeaReviewInput, review_idea


def make_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def seed_viewpoint(
    db: Session,
    *,
    title: str = "AI changes developer work",
    viewpoint: str = "AI coding agents will change how developers learn and ship software.",
    review_status: str = "approved",
) -> ViewpointCard:
    person = Person(
        name="Andrej Karpathy",
        slug="andrej-karpathy",
        organization="Independent",
        role_title="AI researcher",
        role_source_url="https://example.com/karpathy",
        last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
        tracking_keywords=["Andrej Karpathy", "AI coding"],
        tier="tier_1",
    )
    source = Source(
        name="Manual source",
        source_type="manual",
        url="manual://test",
        reliability_note="Test source.",
    )
    db.add_all([person, source])
    db.commit()
    db.refresh(person)
    db.refresh(source)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title=title,
        source_url="https://example.com/ai-coding-agents",
        raw_text="AI coding agents will change developer workflows, learning loops, and shipping speed.",
        status="processed",
    )
    db.add(raw_item)
    db.commit()
    db.refresh(raw_item)
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint=viewpoint,
        summary_zh="AI 编程智能体会改变开发者工作、学习和交付方式。",
        career_implication_zh="开发者需要从单纯写代码转向需求拆解、审查和系统设计。",
        growth_implication_zh="成长侧需要练习 AI 编程工作流、代码审查和判断力。",
        career_relevance_score=0.84,
        growth_relevance_score=0.88,
        confidence_score=0.82,
        evidence_excerpt="AI coding agents will change developer workflows and learning loops.",
        source_url="https://example.com/ai-coding-agents",
        review_status=review_status,
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


def test_review_idea_matches_existing_approved_cards() -> None:
    db = make_session()
    card = seed_viewpoint(db)

    result = review_idea(db, IdeaReviewInput(idea="AI coding agents can help developers learn faster."))

    assert result.preliminary_judgment in {"partially_supported", "worth_tracking"}
    assert result.matched_signals[0].viewpoint_card_id == card.id
    assert result.matched_signals[0].person_name == "Andrej Karpathy"
    assert "证据" in result.summary_zh
    assert "AI-ROS" in result.knowledge_deposit_value_zh
    assert "career" in result.five_dimension_judgment
    assert result.generation_meta["provider"] == "local_rules"
    assert result.generation_meta["persisted"] is False


def test_review_idea_returns_insufficient_evidence_without_matches() -> None:
    db = make_session()
    seed_viewpoint(db, review_status="pending")

    result = review_idea(db, IdeaReviewInput(idea="AI will replace all lawyers tomorrow."))

    assert result.preliminary_judgment == "insufficient_evidence"
    assert result.summary_en.startswith("Evidence insufficient.")
    assert result.summary_zh.startswith("证据不足。")
    assert result.matched_signals == []
    assert "需要补充" in result.next_actions_zh[0]


def test_review_idea_skips_ollama_when_no_approved_signal_matches(monkeypatch) -> None:
    db = make_session()
    seed_viewpoint(db)

    def fake_urlopen(request, timeout):
        raise AssertionError("Ollama should not be called without matched evidence")

    monkeypatch.setattr(idea_review_module.settings, "insight_agent_provider", "ollama")
    monkeypatch.setattr(idea_review_module.request, "urlopen", fake_urlopen)

    result = review_idea(db, IdeaReviewInput(idea="是否有读论文的模型"))

    assert result.preliminary_judgment == "insufficient_evidence"
    assert result.matched_signals == []
    assert result.generation_meta["provider"] == "local_rules"
    assert result.generation_meta["fallback_used"] is False
    assert result.generation_meta["skip_reason"] == "no_matched_signals"
    assert "attempted_provider" not in result.generation_meta


def test_review_idea_uses_ollama_thought_agent_when_configured(monkeypatch) -> None:
    db = make_session()
    seed_viewpoint(db)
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
                                "preliminary_judgment": "partially_supported",
                                "summary_en": "Existing signal cards partly support the idea.",
                                "summary_zh": "已有信号部分支持这个想法，但仍需要继续核对来源。",
                                "resonance_reason_zh": "这个想法与开发者学习路径和 AI 编程工作流高度相关。",
                                "five_dimension_judgment": {
                                    "career": {"score": 82, "judgment_zh": "对开发者岗位判断有参考价值。"},
                                    "learning": {"score": 90, "judgment_zh": "适合沉淀为学习实验。"},
                                    "product": {"score": 66, "judgment_zh": "可能启发 AI 编程产品设计。"},
                                    "technical": {"score": 74, "judgment_zh": "可转化为 agent workflow 验证。"},
                                    "startup": {"score": 58, "judgment_zh": "商业价值还需要更多市场证据。"},
                                },
                                "evidence_gaps_zh": ["缺少反方证据。"],
                                "next_actions_zh": ["核对原文并补充 2 条来源。"],
                                "knowledge_deposit_value_zh": "适合沉淀为 AI 编程学习路径的观察卡。",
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

    monkeypatch.setattr(idea_review_module.settings, "insight_agent_provider", "ollama")
    monkeypatch.setattr(idea_review_module.settings, "ollama_base_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(idea_review_module.settings, "ollama_model", "qwen2.5:7b")
    monkeypatch.setattr(idea_review_module.request, "urlopen", fake_urlopen)

    result = review_idea(db, IdeaReviewInput(idea="AI coding agents can help developers learn faster."))

    assert result.preliminary_judgment == "partially_supported"
    assert result.resonance_reason_zh.startswith("这个想法")
    assert result.five_dimension_judgment["learning"].score == 90
    assert result.knowledge_deposit_value_zh.startswith("适合沉淀")
    assert result.generation_meta["provider"] == "ollama"
    assert result.generation_meta["model"] == "qwen2.5:7b"
    assert result.generation_meta["fallback_used"] is False
    assert requests[0]["full_url"] == "http://127.0.0.1:11434/api/chat"
    payload = requests[0]["payload"]
    assert payload["model"] == "qwen2.5:7b"
    assert "AI coding agents can help developers learn faster." in payload["messages"][1]["content"]
    assert "https://example.com/ai-coding-agents" in payload["messages"][1]["content"]


def test_review_idea_marks_local_fallback_when_ollama_is_unavailable(monkeypatch) -> None:
    db = make_session()
    seed_viewpoint(db)

    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(idea_review_module.settings, "insight_agent_provider", "ollama")
    monkeypatch.setattr(idea_review_module.request, "urlopen", fake_urlopen)

    result = review_idea(db, IdeaReviewInput(idea="AI coding agents can help developers learn faster."))

    assert result.generation_meta["provider"] == "local_rules"
    assert result.generation_meta["attempted_provider"] == "ollama"
    assert result.generation_meta["fallback_used"] is True
    assert "connection refused" in str(result.generation_meta["error"])
