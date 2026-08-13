from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.services.extraction import ExtractionResult, MockExtractionService
from app.services.ingestion import (
    ManualRawItemInput,
    ingest_manual_raw_item,
    process_pending_raw_items,
    refresh_existing_card_insights,
    refresh_existing_thought_card_fields,
    regenerate_viewpoint_card_ai_fields,
    screen_existing_raw_items,
)
from app.services.insight_agent import InsightInput, InsightResult
from app.services.review import batch_auto_review_cards, list_pending_review_cards, review_viewpoint_card
from app.services.thought_agent import ThoughtInput, ThoughtResult
from app.services.thought_card_service import build_default_thought_card_fields


class GeneratedThoughtAgent:
    def analyze(self, thought_input: ThoughtInput, force: bool = False) -> ThoughtResult:
        return ThoughtResult(
            resonance_reason_zh="模型生成的共鸣原因，绑定来源证据。",
            five_dimension_judgment={
                "career": {
                    "score": 0.78,
                    "judgment_zh": "职业侧有中高参考价值。",
                    "reason_zh": "来源明确提到工作方式变化。",
                    "evidence_anchor": "change how workers learn",
                },
                "learning": {
                    "score": 0.8,
                    "judgment_zh": "学习侧有中高参考价值。",
                    "reason_zh": "来源明确提到学习变化。",
                    "evidence_anchor": "workers learn",
                },
                "product": {
                    "score": 0.84,
                    "judgment_zh": "产品侧有中高参考价值。",
                    "reason_zh": "来源涉及产品构建方式变化。",
                    "evidence_anchor": "build products",
                },
                "technical": {
                    "score": 0.82,
                    "judgment_zh": "技术侧有中高参考价值。",
                    "reason_zh": "来源涉及工具和工作流。",
                    "evidence_anchor": "AI tools",
                },
                "startup": {
                    "score": 0.62,
                    "judgment_zh": "创业侧有中等参考价值。",
                    "reason_zh": "来源间接提示垂直工具机会。",
                    "evidence_anchor": "plan career growth",
                },
            },
            next_actions=[{"action_type": "verify_source", "priority": "high", "action_zh": "核对原始来源。"}],
            essence_analysis={"timeless_conclusion_zh": "可复核的工作流更容易沉淀为长期判断。"},
            knowledge_deposit_value={
                "value_level": "high",
                "value_reason_zh": "可沉淀为个人知识库里的 AI 工作流判断。",
                "reusable_principle_zh": "先核验证据，再沉淀判断。",
                "suggested_library": "pattern_library",
                "pattern_tags": ["workflow_pattern"],
            },
            product_implication_zh=f"产品启发：{thought_input.person_name} 的信号可用于产品判断。",
            technical_implication_zh="技术启发：关注可观测工作流和失败状态。",
            startup_implication_zh="创业启发：观察重复复核流程的工具机会。",
            pattern_tags=["workflow_pattern"],
            decision_notes="模型生成结果，保存前人工复核。",
            reusable_principle="先核验证据，再沉淀判断。",
            confidence_reason="模型返回有效结构化内容。",
            needs_review=False,
            generation_meta={"provider": "ollama", "model": "qwen2.5:7b", "fallback_used": False},
        )


def make_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def seed_person_and_source(db: Session) -> tuple[Person, Source]:
    person = Person(
        name="Sam Altman",
        slug="sam-altman",
        organization="OpenAI",
        role_title="CEO",
        role_source_url="https://openai.com/",
        last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
        tracking_keywords=["Sam Altman", "OpenAI career"],
        tier="tier_1",
    )
    source = Source(
        name="Manual submission",
        source_type="manual",
        url="manual://local",
        reliability_note="Local manual source for tests.",
    )
    db.add_all([person, source])
    db.commit()
    db.refresh(person)
    db.refresh(source)
    return person, source


def test_relevant_manual_item_creates_viewpoint_card() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)

    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="AI and career growth",
            source_url="https://example.com/ai-career",
            raw_text="AI will change how people work, learn, and plan career growth.",
        ),
    )

    assert raw_item.status == "processed"
    assert card is not None
    assert card.quote_type == "media_summary"
    assert card.signal_kind == "person_viewpoint"
    assert card.review_status == "approved"
    assert card.evidence_excerpt.startswith("AI will change")


def test_research_validation_source_creates_research_signal_kind() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    source.source_type = "research_validation"
    db.commit()

    _, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="Study validates AI automation effects",
            source_url="https://onlinelibrary.wiley.com/rss/journal/30673941",
            raw_text="A study about AI will change how people work, learn, and plan career growth.",
        ),
    )

    assert card is not None
    assert card.signal_kind == "research_validation"


def test_relevant_manual_item_records_generation_meta() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)

    _, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="AI and career growth",
            source_url="https://example.com/ai-career",
            raw_text="AI will change how people work, learn, and plan career growth.",
        ),
    )

    assert card is not None
    assert set(card.generation_meta) == {"score", "insight", "thought"}
    assert card.generation_meta["score"]["provider"] == "local"
    assert card.generation_meta["insight"]["provider"] == "local"
    assert card.generation_meta["thought"]["provider"] == "none"
    assert card.generation_meta["score"]["fallback_used"] is False
    assert card.generation_meta["insight"]["fallback_used"] is False
    assert card.generation_meta["thought"]["fallback_used"] is False


def test_manual_ingest_reuses_existing_source_url_across_people() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    other_person = Person(
        name="Elon Musk",
        slug="elon-musk",
        organization="xAI",
        role_title="Founder",
        role_source_url="https://x.ai/",
        last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
        tracking_keywords=["Elon Musk", "xAI"],
        tier="tier_1",
    )
    db.add(other_person)
    db.commit()
    db.refresh(other_person)

    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="Shared AI career source",
            source_url="https://example.com/shared-ai-source",
            raw_text="AI will change how people work, learn, and plan career growth.",
        ),
    )
    duplicate_raw_item, duplicate_card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=other_person.id,
            source_id=source.id,
            title="Shared AI career source",
            source_url="https://example.com/shared-ai-source",
            raw_text="AI will change how people work, learn, and plan career growth.",
        ),
    )

    assert card is not None
    assert duplicate_card is not None
    assert duplicate_raw_item.id == raw_item.id
    assert duplicate_card.id == card.id
    assert db.query(RawItem).filter_by(source_url="https://example.com/shared-ai-source").count() == 1
    assert db.query(ViewpointCard).filter_by(source_url="https://example.com/shared-ai-source").count() == 1


def test_pending_review_queue_dedupes_same_source_url_and_prefers_title_person_match() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    matched_person = Person(
        name="Reid Hoffman",
        slug="reid-hoffman",
        organization="LinkedIn and Inflection AI",
        role_title="Founder",
        role_source_url="https://www.reidhoffman.org/",
        last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
        tracking_keywords=["Reid Hoffman", "Inflection AI"],
        tier="tier_1",
    )
    db.add(matched_person)
    db.commit()
    db.refresh(matched_person)

    shared_url = "https://www.reddit.com/r/example/comments/shared/reid_hoffman_analysis/"
    mismatched_raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="Reid Hoffman is discussed in an AI network analysis",
        source_url=shared_url,
        raw_text="The post discusses Reid Hoffman and AI networks.",
        status="needs_review",
    )
    matched_raw_item = RawItem(
        person_id=matched_person.id,
        source_id=source.id,
        title="Reid Hoffman is discussed in an AI network analysis",
        source_url=shared_url,
        raw_text="The post discusses Reid Hoffman and AI networks.",
        status="needs_review",
    )
    db.add_all([mismatched_raw_item, matched_raw_item])
    db.flush()
    mismatched_card = ViewpointCard(
        raw_item_id=mismatched_raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="The post discusses Reid Hoffman and AI networks.",
        summary_zh="来源内容提到 Reid Hoffman。",
        career_implication_zh="需要人工核对人物关联。",
        growth_implication_zh="需要人工核对人物关联。",
        career_relevance_score=0.62,
        growth_relevance_score=0.58,
        confidence_score=0.55,
        evidence_excerpt="The post discusses Reid Hoffman and AI networks.",
        source_url=shared_url,
        review_status="pending",
        human_reviewed=False,
    )
    matched_card = ViewpointCard(
        raw_item_id=matched_raw_item.id,
        person_id=matched_person.id,
        quote_type="media_summary",
        viewpoint="Reid Hoffman is discussed in an AI network analysis.",
        summary_zh="来源内容提到 Reid Hoffman。",
        career_implication_zh="需要人工核对来源。",
        growth_implication_zh="需要人工核对来源。",
        career_relevance_score=0.64,
        growth_relevance_score=0.6,
        confidence_score=0.57,
        evidence_excerpt="The post discusses Reid Hoffman and AI networks.",
        source_url=shared_url,
        review_status="pending",
        human_reviewed=False,
    )
    db.add_all([mismatched_card, matched_card])
    db.commit()

    cards = list_pending_review_cards(db)

    assert [card.source_url for card in cards] == [shared_url]
    assert cards[0].person.name == "Reid Hoffman"


def test_review_viewpoint_card_records_human_review_note() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    _, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="AI work source needs judgment",
            source_url="https://example.com/review-note",
            raw_text="AI will change how people work and learn.",
        ),
    )

    assert card is not None
    reviewed = review_viewpoint_card(
        db,
        card.id,
        "approved",
        "  Save because it connects to my product decision library.  ",
    )

    assert reviewed.review_status == "approved"
    assert reviewed.review_note == "Save because it connects to my product decision library."
    assert reviewed.human_reviewed is True


def test_relevant_manual_item_uses_insight_agent_for_implications() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)

    class RecordingInsightAgent:
        seen_input: InsightInput | None = None

        def analyze(self, insight_input: InsightInput) -> InsightResult:
            self.seen_input = insight_input
            return InsightResult(
                career_implication_zh="Sam Altman 的这条信号指向 OpenAI 管理层对岗位重组的公开叙事。",
                growth_implication_zh="成长侧应关注 AI 工具实践、判断训练与跨职能协作能力。",
                confidence_reason="证据包含人物、组织和工作/学习相关上下文。",
                needs_review=False,
            )

    insight_agent = RecordingInsightAgent()
    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="OpenAI CEO on AI work shifts",
            source_url="https://example.com/openai-work",
            raw_text="AI will change how people work, learn, and plan career growth.",
        ),
        insight_agent=insight_agent,
    )

    assert raw_item.status == "processed"
    assert card is not None
    assert card.career_implication_zh.startswith("Sam Altman 的这条信号")
    assert card.growth_implication_zh.startswith("成长侧应关注 AI 工具实践")
    assert insight_agent.seen_input is not None
    assert insight_agent.seen_input.person_name == "Sam Altman"
    assert insight_agent.seen_input.organization == "OpenAI"
    assert insight_agent.seen_input.title == "OpenAI CEO on AI work shifts"


def test_thought_card_service_marks_default_fields_as_not_generated() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="AI agent workflow lessons",
        source_url="https://example.com/agent-workflow",
        raw_text="AI agents are changing how teams review work and reuse patterns.",
        status="processing",
    )
    result = ExtractionResult(
        is_relevant=True,
        quote_type="media_summary",
        viewpoint="AI agents are changing team workflow reviews.",
        summary_zh="来源内容提到 AI agent 对团队工作流的影响。",
        career_implication_zh="职业影响。",
        growth_implication_zh="成长影响。",
        career_relevance_score=0.8,
        growth_relevance_score=0.82,
        confidence_score=0.84,
        evidence_excerpt="AI agents are changing how teams review work and reuse patterns.",
    )

    fields = build_default_thought_card_fields(raw_item, result)

    assert fields.product_implication_zh == ""
    assert fields.technical_implication_zh == ""
    assert fields.startup_implication_zh == ""
    assert fields.essence_analysis == {}
    assert fields.pattern_tags == []
    assert fields.decision_notes == ""
    assert fields.reusable_principle == ""
    assert fields.knowledge_export_status == "needs_review"


def test_irrelevant_manual_item_is_marked_not_relevant() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)

    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="Unrelated update",
            source_url="https://example.com/weather",
            raw_text="A sunny weather update for the weekend.",
        ),
    )

    assert raw_item.status == "not_relevant"
    assert card is None


def test_uncertain_or_low_confidence_card_enters_review_queue() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)

    class LowConfidenceExtractionService(MockExtractionService):
        def extract(self, raw_text: str) -> ExtractionResult:
            return ExtractionResult(
                is_relevant=True,
                quote_type="uncertain",
                viewpoint="AI may affect career planning, but attribution is unclear.",
                summary_zh="该内容可能有关 AI 与职业规划，但归因不清晰。",
                career_implication_zh="需要人工确认后再用于职业判断。",
                growth_implication_zh="需要人工确认后再用于学习建议。",
                career_relevance_score=0.64,
                growth_relevance_score=0.61,
                confidence_score=0.41,
                evidence_excerpt=raw_text[:240],
            )

    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="Uncertain AI claim",
            source_url="https://example.com/uncertain",
            raw_text="AI could change work and learning, according to an unclear summary.",
        ),
        extraction_service=LowConfidenceExtractionService(),
    )

    assert raw_item.status == "needs_review"
    assert card is not None
    assert card.review_status == "pending"
    assert list_pending_review_cards(db) == [card]

    reviewed = review_viewpoint_card(db, card.id, "approved")
    assert reviewed.review_status == "approved"
    assert reviewed.human_reviewed is True


def test_process_pending_raw_items_creates_cards_for_queued_items() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="Queued AI career item",
        source_url="https://example.com/queued-ai-career",
        raw_text="AI will change how people work, learn, and plan career growth.",
        status="new",
    )
    db.add(raw_item)
    db.commit()

    result = process_pending_raw_items(db)

    assert result.processed == 1
    assert result.created_cards == 1
    assert result.not_relevant == 0
    db.refresh(raw_item)
    assert raw_item.status == "processed"
    assert db.query(ViewpointCard).filter_by(raw_item_id=raw_item.id).count() == 1


def test_process_pending_raw_items_skips_items_that_already_have_cards() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="Already processed AI item",
            source_url="https://example.com/already-processed",
            raw_text="AI will change how people work, learn, and plan career growth.",
        ),
    )
    assert card is not None
    raw_item.status = "new"
    db.commit()

    result = process_pending_raw_items(db)

    assert result.processed == 0
    assert result.skipped_existing_cards == 1
    db.refresh(raw_item)
    assert raw_item.status == "processed"
    assert db.query(ViewpointCard).filter_by(raw_item_id=raw_item.id).count() == 1


def test_refresh_existing_card_insights_updates_existing_generic_implications() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="OpenAI CEO discusses AI tools and worker learning",
        source_url="https://example.com/existing",
        raw_text="Sam Altman said AI tools will change how workers learn and supervise outputs.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="Sam Altman said AI tools will change how workers learn and supervise outputs.",
        summary_zh="来源内容提到：Sam Altman said AI tools will change how workers learn.",
        career_implication_zh="该信号来自原始来源文本，适合先进入人工复核后再用于职业判断。",
        growth_implication_zh="可结合原文判断其对学习主题、工具使用或技能变化的启发。",
        career_relevance_score=0.74,
        growth_relevance_score=0.72,
        confidence_score=0.74,
        evidence_excerpt="Sam Altman said AI tools will change how workers learn and supervise outputs.",
        source_url=raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
    )
    db.add(card)
    db.commit()

    class FixedInsightAgent:
        def analyze(self, insight_input: InsightInput) -> InsightResult:
            return InsightResult(
                career_implication_zh="Sam Altman 的信号指向工人岗位中的 AI 监督职责。",
                growth_implication_zh="成长侧应练习 AI 工具使用、输出监督和学习复盘。",
                confidence_reason="证据足够。",
                needs_review=False,
            )

    summary = refresh_existing_card_insights(db, insight_agent=FixedInsightAgent(), limit=10)

    db.refresh(card)
    assert summary.updated_cards == 1
    assert card.career_implication_zh == "Sam Altman 的信号指向工人岗位中的 AI 监督职责。"
    assert card.growth_implication_zh == "成长侧应练习 AI 工具使用、输出监督和学习复盘。"
    assert card.review_status == "approved"


def test_refresh_existing_card_insights_recomputes_fixed_scores() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="Geoffrey Hinton says AI could replace many jobs",
        source_url="https://example.com/jobs",
        raw_text="Geoffrey Hinton said AI could replace many jobs and change how workers plan careers.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="Geoffrey Hinton said AI could replace many jobs.",
        summary_zh="来源内容提到岗位变化。",
        career_implication_zh="旧内容",
        growth_implication_zh="旧内容",
        career_relevance_score=0.74,
        growth_relevance_score=0.72,
        confidence_score=0.74,
        evidence_excerpt="Geoffrey Hinton said AI could replace many jobs.",
        source_url=raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
    )
    db.add(card)
    db.commit()

    summary = refresh_existing_card_insights(db, limit=10)

    db.refresh(card)
    assert summary.updated_cards == 1
    assert (card.career_relevance_score, card.growth_relevance_score, card.confidence_score) != (0.74, 0.72, 0.74)
    assert card.career_relevance_score > card.growth_relevance_score


def test_refresh_existing_thought_card_fields_preserves_existing_insights_without_local_template() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="AI thinker signal for product engineering",
        source_url="https://example.com/thought",
        raw_text="Sam Altman said AI tools will change how workers learn and build products.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="Sam Altman said AI tools will change how workers learn and build products.",
        summary_zh="来源内容提到 AI 工具会影响学习和产品构建。",
        career_implication_zh="保留原职业影响。",
        growth_implication_zh="保留原成长影响。",
        career_relevance_score=0.74,
        growth_relevance_score=0.72,
        confidence_score=0.74,
        evidence_excerpt="Sam Altman said AI tools will change how workers learn and build products.",
        source_url=raw_item.source_url,
        review_status="pending",
        human_reviewed=False,
    )
    db.add(card)
    db.commit()

    summary = refresh_existing_thought_card_fields(db, limit=10)

    db.refresh(card)
    assert summary.updated_cards == 1
    assert card.career_implication_zh == "保留原职业影响。"
    assert card.growth_implication_zh == "保留原成长影响。"
    assert card.product_implication_zh == ""
    assert card.technical_implication_zh == ""
    assert card.startup_implication_zh == ""
    assert card.pattern_tags == []
    assert card.decision_notes == ""
    assert card.reusable_principle == ""
    assert card.knowledge_export_status == "needs_review"


def test_refresh_existing_thought_card_fields_can_target_missing_ai_ros_v2_fields() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="AI thinker signal for agent product work",
        source_url="https://example.com/old-thought",
        raw_text="Sam Altman said AI agents will change how people learn, work, and build products.",
        status="processed",
    )
    complete_raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="Already processed AI-ROS card",
        source_url="https://example.com/new-thought",
        raw_text="Sam Altman said teams should build useful AI systems with reliable source evidence.",
        status="processed",
    )
    db.add_all([raw_item, complete_raw_item])
    db.flush()
    old_card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="AI agents will change how people learn, work, and build products.",
        summary_zh="来源内容提到 AI Agent 会影响学习、工作和产品构建。",
        career_implication_zh="保留旧职业影响。",
        growth_implication_zh="保留旧成长影响。",
        career_relevance_score=0.78,
        growth_relevance_score=0.76,
        confidence_score=0.8,
        evidence_excerpt="Sam Altman said AI agents will change how people learn, work, and build products.",
        source_url=raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
        knowledge_export_status="not_exported",
    )
    complete_card = ViewpointCard(
        raw_item_id=complete_raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="Teams should build useful AI systems with reliable source evidence.",
        summary_zh="来源内容提到可靠证据。",
        career_implication_zh="已有职业影响。",
        growth_implication_zh="已有成长影响。",
        resonance_reason_zh="已有共鸣原因，不应被旧数据回填覆盖。",
        five_dimension_judgment={"career": {"score": 0.7, "judgment_zh": "已有判断", "reason_zh": "已有原因"}},
        next_actions=[{"action_type": "archive", "priority": "low", "action_zh": "保留现有行动"}],
        knowledge_deposit_value={"value_level": "medium"},
        career_relevance_score=0.7,
        growth_relevance_score=0.7,
        confidence_score=0.75,
        evidence_excerpt="Teams should build useful AI systems with reliable source evidence.",
        source_url=complete_raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
        knowledge_export_status="needs_review",
    )
    db.add_all([old_card, complete_card])
    db.commit()

    summary = refresh_existing_thought_card_fields(db, limit=10, missing_only=True)

    db.refresh(old_card)
    db.refresh(complete_card)
    assert summary.updated_cards == 0
    assert old_card.resonance_reason_zh == ""
    assert old_card.five_dimension_judgment == {}
    assert old_card.next_actions == []
    assert old_card.knowledge_deposit_value == {}
    assert old_card.essence_analysis == {}
    assert complete_card.resonance_reason_zh == "已有共鸣原因，不应被旧数据回填覆盖。"
    assert complete_card.next_actions == [{"action_type": "archive", "priority": "low", "action_zh": "保留现有行动"}]


def test_missing_thought_backfill_does_not_overwrite_when_agent_generates_no_content() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="AI signal that needs thought backfill",
        source_url="https://example.com/unavailable-agent",
        raw_text="Sam Altman said AI agents will change how teams work.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="AI agents will change how teams work.",
        summary_zh="来源内容提到 AI Agent 会影响团队工作。",
        career_implication_zh="旧职业影响。",
        growth_implication_zh="旧成长影响。",
        career_relevance_score=0.75,
        growth_relevance_score=0.74,
        confidence_score=0.78,
        evidence_excerpt="Sam Altman said AI agents will change how teams work.",
        source_url=raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
        knowledge_export_status="not_exported",
    )
    db.add(card)
    db.commit()

    class EmptyThoughtAgent:
        def analyze(self, thought_input: ThoughtInput) -> ThoughtResult:
            return ThoughtResult(
                resonance_reason_zh="",
                five_dimension_judgment={},
                next_actions=[],
                essence_analysis={},
                knowledge_deposit_value={},
                product_implication_zh="",
                technical_implication_zh="",
                startup_implication_zh="",
                pattern_tags=[],
                decision_notes="",
                reusable_principle="",
                confidence_reason="agent unavailable",
                needs_review=True,
            )

    summary = refresh_existing_thought_card_fields(db, thought_agent=EmptyThoughtAgent(), limit=10, missing_only=True)

    db.refresh(card)
    assert summary.updated_cards == 0
    assert card.knowledge_export_status == "not_exported"
    assert card.five_dimension_judgment == {}
    assert card.next_actions == []


def test_screen_existing_raw_items_rejects_low_quality_cards() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item = RawItem(
        person_id=person.id,
        source_id=source.id,
        title="Sam Altman as a Mean Girls character",
        source_url="https://example.com/meme",
        raw_text="Sam Altman appears in a meme about movie characters.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="Sam Altman appears in a meme about movie characters.",
        summary_zh="来源内容提到娱乐化内容。",
        career_implication_zh="无。",
        growth_implication_zh="无。",
        career_relevance_score=0.74,
        growth_relevance_score=0.72,
        confidence_score=0.74,
        evidence_excerpt="Sam Altman appears in a meme about movie characters.",
        source_url=raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
    )
    db.add(card)
    db.commit()

    summary = screen_existing_raw_items(db, limit=10)

    db.refresh(raw_item)
    db.refresh(card)
    assert summary.screened_items == 1
    assert summary.filtered_items == 1
    assert raw_item.status == "not_relevant"
    assert card.review_status == "rejected"


def test_regenerate_viewpoint_card_ai_fields_recomputes_card_judgments() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="AI workflow and career growth",
            source_url="https://example.com/ai-regenerate",
            raw_text="AI agents will reshape software engineering, career learning, and startup strategies.",
        ),
    )
    assert card is not None

    class CustomRegenInsightAgent:
        def analyze(self, insight_input: InsightInput) -> InsightResult:
            return InsightResult(
                career_implication_zh="重新生成的职业判定：研发岗位逐步转向系统编排与规范设计。",
                growth_implication_zh="重新生成的成长判定：强化深度思考与规范定义能力。",
                confidence_reason="重新生成测试证据充足",
                needs_review=False,
            )

    updated_card = regenerate_viewpoint_card_ai_fields(
        db,
        card.id,
        insight_agent=CustomRegenInsightAgent(),
        thought_agent=GeneratedThoughtAgent(),
    )

    assert updated_card.id == card.id
    assert updated_card.career_implication_zh.startswith("重新生成的职业判定")
    assert updated_card.growth_implication_zh.startswith("重新生成的成长判定")
    assert updated_card.resonance_reason_zh != ""
    assert set(updated_card.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}


def test_regenerate_viewpoint_card_ai_fields_passes_user_analysis_prompt() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="AI learning workflow",
            source_url="https://example.com/ai-learning-workflow",
            raw_text="AI agents will change learning workflows and product decisions.",
        ),
    )
    assert card is not None

    class PromptAwareThoughtAgent(GeneratedThoughtAgent):
        captured_prompt = ""

        def analyze(self, thought_input: ThoughtInput, force: bool = False) -> ThoughtResult:
            self.captured_prompt = thought_input.user_analysis_prompt
            return super().analyze(thought_input, force=force)

    thought_agent = PromptAwareThoughtAgent()
    regenerate_viewpoint_card_ai_fields(
        db,
        card.id,
        thought_agent=thought_agent,
        analysis_prompt="请重点分析这条信号对我的学习计划有什么影响。",
    )

    assert thought_agent.captured_prompt == "请重点分析这条信号对我的学习计划有什么影响。"


def test_batch_auto_review_runs_ai_regeneration_before_review_decision() -> None:
    db = make_session()
    person, source = seed_person_and_source(db)
    _, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title="AI workflow and career growth for batch review",
            source_url="https://example.com/ai-batch-review",
            raw_text="AI agents will reshape software engineering workflows, career learning, and startup strategy decisions.",
        ),
    )
    assert card is not None
    card.review_status = "pending"
    card.confidence_score = 0.92
    db.commit()

    result = batch_auto_review_cards(
        db,
        limit=10,
        min_confidence=0.7,
        thought_agent=GeneratedThoughtAgent(),
    )

    db.refresh(card)
    assert result["processed"] == 1
    assert result["auto_approved"] == 1
    assert card.review_status == "approved"
    assert card.generation_meta["thought"]["provider"] == "ollama"
    assert "AI重新分析" in card.review_note
