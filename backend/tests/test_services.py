from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.services.extraction import ExtractionResult, MockExtractionService
from app.services.ingestion import ManualRawItemInput, ingest_manual_raw_item, process_pending_raw_items
from app.services.ingestion import refresh_existing_card_insights
from app.services.ingestion import refresh_existing_thought_card_fields
from app.services.ingestion import screen_existing_raw_items
from app.services.insight_agent import InsightInput, InsightResult
from app.services.review import list_pending_review_cards, review_viewpoint_card
from app.services.thought_agent import ThoughtInput, ThoughtResult
from app.services.thought_card_service import build_default_thought_card_fields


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
    assert card.review_status == "approved"
    assert card.evidence_excerpt.startswith("AI will change")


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
    assert card.generation_meta["thought"]["provider"] == "local"
    assert card.generation_meta["score"]["fallback_used"] is False
    assert card.generation_meta["insight"]["fallback_used"] is False
    assert card.generation_meta["thought"]["fallback_used"] is False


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


def test_refresh_existing_thought_card_fields_preserves_existing_insights_and_generates_thoughts() -> None:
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
    assert "Sam Altman" in card.product_implication_zh
    assert card.technical_implication_zh
    assert card.startup_implication_zh
    assert "tool_calling_pattern" in card.pattern_tags or "product_pattern" in card.pattern_tags
    assert card.decision_notes
    assert card.reusable_principle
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
    assert summary.updated_cards == 1
    assert old_card.resonance_reason_zh
    assert set(old_card.five_dimension_judgment) == {"career", "learning", "product", "technical", "startup"}
    assert old_card.next_actions
    assert old_card.knowledge_deposit_value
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
