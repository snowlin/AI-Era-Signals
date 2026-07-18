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


def test_refresh_existing_thought_card_fields_preserves_existing_insights() -> None:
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
    assert card.product_implication_zh.startswith("AI-ROS")
    assert card.technical_implication_zh.startswith("AI-ROS")
    assert card.startup_implication_zh.startswith("AI-ROS")
    assert card.pattern_tags == []
    assert card.knowledge_export_status == "not_exported"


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
