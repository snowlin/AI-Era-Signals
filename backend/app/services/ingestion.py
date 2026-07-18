from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import RawItem, ViewpointCard
from app.services.extraction import ExtractionResult, MockExtractionService
from app.services.insight_agent import InsightAgent, InsightInput, get_insight_agent
from app.services.quality_filter import assess_item_quality


DEFAULT_KNOWLEDGE_EXPORT_STATUS = "not_exported"


@dataclass(frozen=True)
class ManualRawItemInput:
    person_id: int
    source_id: int
    title: str
    source_url: str
    raw_text: str
    published_at: datetime | None = None


@dataclass(frozen=True)
class ProcessingSummary:
    processed: int = 0
    created_cards: int = 0
    updated_cards: int = 0
    not_relevant: int = 0
    needs_review: int = 0
    skipped_existing_cards: int = 0
    screened_items: int = 0
    filtered_items: int = 0


@dataclass(frozen=True)
class ThoughtCardFields:
    product_implication_zh: str
    technical_implication_zh: str
    startup_implication_zh: str
    pattern_tags: list[str]
    decision_notes: str
    reusable_principle: str
    knowledge_export_status: str = DEFAULT_KNOWLEDGE_EXPORT_STATUS


def build_default_thought_card_fields(raw_item: RawItem, result: ExtractionResult) -> ThoughtCardFields:
    source_anchor = raw_item.title.strip() or result.viewpoint.strip() or "this source item"
    return ThoughtCardFields(
        product_implication_zh=f"AI-ROS 待深化：基于「{source_anchor}」评估其对产品定位、用户需求或功能设计的启发。",
        technical_implication_zh=f"AI-ROS 待深化：基于「{source_anchor}」评估其对架构、Agent、Workflow 或工具调用的启发。",
        startup_implication_zh=f"AI-ROS 待深化：基于「{source_anchor}」评估其对市场机会、壁垒、分发或商业判断的启发。",
        pattern_tags=[],
        decision_notes=f"AI-ROS 待判断：人工复核来源证据后，再决定该信号是否进入 Pattern Library 或 Decision Library。",
        reusable_principle=f"AI-ROS 待提炼：从「{source_anchor}」提炼可复用原则前，必须先确认来源可靠且证据充分。",
    )


def ingest_manual_raw_item(
    db: Session,
    item: ManualRawItemInput,
    extraction_service: MockExtractionService | None = None,
    insight_agent: InsightAgent | None = None,
) -> tuple[RawItem, ViewpointCard | None]:
    raw_item = RawItem(
        source_id=item.source_id,
        person_id=item.person_id,
        title=item.title,
        source_url=item.source_url,
        published_at=item.published_at,
        raw_text=item.raw_text,
        status="processing",
    )
    db.add(raw_item)
    db.flush()

    extractor = extraction_service or MockExtractionService()
    result = extractor.extract(item.raw_text)

    card = apply_extraction_result(db, raw_item, result, insight_agent=insight_agent)
    db.commit()
    db.refresh(raw_item)
    if card is not None:
        db.refresh(card)
    return raw_item, card


def apply_extraction_result(
    db: Session,
    raw_item: RawItem,
    result: ExtractionResult,
    insight_agent: InsightAgent | None = None,
) -> ViewpointCard | None:
    existing_card = db.scalar(select(ViewpointCard).where(ViewpointCard.raw_item_id == raw_item.id))
    if existing_card is not None:
        raw_item.status = "needs_review" if existing_card.review_status == "pending" else "processed"
        return existing_card

    if not result.is_relevant:
        raw_item.status = "not_relevant"
        return None

    agent = insight_agent or get_insight_agent()
    insight = agent.analyze(
        InsightInput(
            person_name=raw_item.person.name,
            organization=raw_item.person.organization,
            role_title=raw_item.person.role_title,
            title=raw_item.title,
            source_url=raw_item.source_url,
            viewpoint=result.viewpoint,
            evidence_excerpt=result.evidence_excerpt,
            raw_text=raw_item.raw_text,
            quote_type=result.quote_type,
        )
    )
    needs_review = (
        result.quote_type == "uncertain"
        or result.confidence_score < settings.review_confidence_threshold
        or insight.needs_review
    )
    thought_fields = build_default_thought_card_fields(raw_item, result)
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=raw_item.person_id,
        quote_type=result.quote_type,
        viewpoint=result.viewpoint,
        summary_zh=result.summary_zh,
        career_implication_zh=insight.career_implication_zh,
        growth_implication_zh=insight.growth_implication_zh,
        product_implication_zh=thought_fields.product_implication_zh,
        technical_implication_zh=thought_fields.technical_implication_zh,
        startup_implication_zh=thought_fields.startup_implication_zh,
        pattern_tags=thought_fields.pattern_tags,
        decision_notes=thought_fields.decision_notes,
        reusable_principle=thought_fields.reusable_principle,
        knowledge_export_status=thought_fields.knowledge_export_status,
        career_relevance_score=result.career_relevance_score,
        growth_relevance_score=result.growth_relevance_score,
        confidence_score=result.confidence_score,
        evidence_excerpt=result.evidence_excerpt,
        source_url=raw_item.source_url,
        review_status="pending" if needs_review else "approved",
        human_reviewed=False,
    )
    raw_item.status = "needs_review" if needs_review else "processed"
    db.add(card)
    return card


def process_pending_raw_items(
    db: Session,
    extraction_service: MockExtractionService | None = None,
    insight_agent: InsightAgent | None = None,
    limit: int = 50,
    statuses: list[str] | None = None,
) -> ProcessingSummary:
    extractor = extraction_service or MockExtractionService()
    agent = insight_agent or get_insight_agent()
    statuses = statuses or ["new", "failed"]
    raw_items = list(
        db.scalars(
            select(RawItem)
            .where(RawItem.status.in_(statuses))
            .order_by(RawItem.created_at.asc())
            .limit(limit)
        )
    )
    summary = ProcessingSummary()

    for raw_item in raw_items:
        try:
            with db.begin_nested():
                existing_card = db.scalar(select(ViewpointCard).where(ViewpointCard.raw_item_id == raw_item.id))
                if existing_card is not None:
                    raw_item.status = "needs_review" if existing_card.review_status == "pending" else "processed"
                    summary = ProcessingSummary(
                        processed=summary.processed,
                        created_cards=summary.created_cards,
                        updated_cards=summary.updated_cards,
                        not_relevant=summary.not_relevant,
                        needs_review=summary.needs_review,
                        skipped_existing_cards=summary.skipped_existing_cards + 1,
                        screened_items=summary.screened_items,
                        filtered_items=summary.filtered_items,
                    )
                    continue

                raw_item.status = "processing"
                result = extractor.extract(raw_item.raw_text)
                card = apply_extraction_result(db, raw_item, result, insight_agent=agent)
                summary = ProcessingSummary(
                    processed=summary.processed + 1,
                    created_cards=summary.created_cards + (1 if card is not None else 0),
                    updated_cards=summary.updated_cards,
                    not_relevant=summary.not_relevant + (1 if not result.is_relevant else 0),
                    needs_review=summary.needs_review + (1 if card is not None and card.review_status == "pending" else 0),
                    skipped_existing_cards=summary.skipped_existing_cards,
                    screened_items=summary.screened_items,
                    filtered_items=summary.filtered_items,
                )
            db.commit()
        except Exception as exc:
            print(f"Error processing raw item {raw_item.id}: {exc}")
            try:
                raw_item.status = "failed"
                db.commit()
            except Exception as commit_exc:
                db.rollback()
                print(f"Critical error marking raw item {raw_item.id} as failed: {commit_exc}")

    return summary


def refresh_existing_card_insights(
    db: Session,
    insight_agent: InsightAgent | None = None,
    extraction_service: MockExtractionService | None = None,
    limit: int = 50,
) -> ProcessingSummary:
    agent = insight_agent or get_insight_agent()
    extractor = extraction_service or MockExtractionService()
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .order_by(ViewpointCard.updated_at.asc())
            .limit(limit)
        )
    )
    summary = ProcessingSummary()

    for card in cards:
        raw_item = card.raw_item
        result = extractor.extract(raw_item.raw_text)
        if result.is_relevant:
            card.quote_type = result.quote_type
            card.viewpoint = result.viewpoint
            card.summary_zh = result.summary_zh
            card.career_relevance_score = result.career_relevance_score
            card.growth_relevance_score = result.growth_relevance_score
            card.confidence_score = result.confidence_score
            card.evidence_excerpt = result.evidence_excerpt
        insight = agent.analyze(
            InsightInput(
                person_name=card.person.name,
                organization=card.person.organization,
                role_title=card.person.role_title,
                title=raw_item.title,
                source_url=card.source_url,
                viewpoint=card.viewpoint,
                evidence_excerpt=card.evidence_excerpt,
                raw_text=raw_item.raw_text,
                quote_type=card.quote_type,
            )
        )
        card.career_implication_zh = insight.career_implication_zh
        card.growth_implication_zh = insight.growth_implication_zh
        thought_fields = build_default_thought_card_fields(raw_item, result)
        card.product_implication_zh = thought_fields.product_implication_zh
        card.technical_implication_zh = thought_fields.technical_implication_zh
        card.startup_implication_zh = thought_fields.startup_implication_zh
        card.pattern_tags = thought_fields.pattern_tags
        card.decision_notes = thought_fields.decision_notes
        card.reusable_principle = thought_fields.reusable_principle
        card.knowledge_export_status = thought_fields.knowledge_export_status
        if insight.needs_review and not card.human_reviewed:
            card.review_status = "pending"
        summary = ProcessingSummary(
            processed=summary.processed,
            created_cards=summary.created_cards,
            updated_cards=summary.updated_cards + 1,
            not_relevant=summary.not_relevant,
            needs_review=summary.needs_review + (1 if insight.needs_review else 0),
            skipped_existing_cards=summary.skipped_existing_cards,
            screened_items=summary.screened_items,
            filtered_items=summary.filtered_items,
        )

    db.commit()
    return summary


def refresh_existing_thought_card_fields(
    db: Session,
    limit: int = 100,
) -> ProcessingSummary:
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .order_by(ViewpointCard.updated_at.asc())
            .limit(limit)
        )
    )
    summary = ProcessingSummary()

    for card in cards:
        thought_fields = build_default_thought_card_fields(
            card.raw_item,
            ExtractionResult(
                is_relevant=True,
                quote_type=card.quote_type,
                viewpoint=card.viewpoint,
                summary_zh=card.summary_zh,
                career_implication_zh=card.career_implication_zh,
                growth_implication_zh=card.growth_implication_zh,
                career_relevance_score=card.career_relevance_score,
                growth_relevance_score=card.growth_relevance_score,
                confidence_score=card.confidence_score,
                evidence_excerpt=card.evidence_excerpt,
            ),
        )
        card.product_implication_zh = thought_fields.product_implication_zh
        card.technical_implication_zh = thought_fields.technical_implication_zh
        card.startup_implication_zh = thought_fields.startup_implication_zh
        card.pattern_tags = thought_fields.pattern_tags
        card.decision_notes = thought_fields.decision_notes
        card.reusable_principle = thought_fields.reusable_principle
        card.knowledge_export_status = thought_fields.knowledge_export_status
        summary = ProcessingSummary(
            processed=summary.processed,
            created_cards=summary.created_cards,
            updated_cards=summary.updated_cards + 1,
            not_relevant=summary.not_relevant,
            needs_review=summary.needs_review,
            skipped_existing_cards=summary.skipped_existing_cards,
            screened_items=summary.screened_items,
            filtered_items=summary.filtered_items,
        )

    db.commit()
    return summary


def screen_existing_raw_items(
    db: Session,
    limit: int = 100,
) -> ProcessingSummary:
    raw_items = list(
        db.scalars(
            select(RawItem)
            .where(RawItem.status.in_(["processed", "needs_review", "not_relevant"]))
            .order_by(RawItem.updated_at.asc())
            .limit(limit)
        )
    )
    summary = ProcessingSummary()

    for raw_item in raw_items:
        if any(card.human_reviewed for card in raw_item.viewpoint_cards):
            summary = ProcessingSummary(
                processed=summary.processed,
                created_cards=summary.created_cards,
                updated_cards=summary.updated_cards,
                not_relevant=summary.not_relevant,
                needs_review=summary.needs_review,
                skipped_existing_cards=summary.skipped_existing_cards + 1,
                screened_items=summary.screened_items + 1,
                filtered_items=summary.filtered_items,
            )
            continue

        decision = assess_item_quality(
            person=raw_item.person,
            title=raw_item.title,
            source_url=raw_item.source_url,
            raw_text=raw_item.raw_text,
        )
        filtered = not decision.is_useful
        if filtered:
            raw_item.status = "not_relevant"
            for card in raw_item.viewpoint_cards:
                card.review_status = "rejected"
        elif decision.needs_review:
            raw_item.status = "needs_review"
            for card in raw_item.viewpoint_cards:
                card.review_status = "pending"

        summary = ProcessingSummary(
            processed=summary.processed,
            created_cards=summary.created_cards,
            updated_cards=summary.updated_cards,
            not_relevant=summary.not_relevant + (1 if filtered else 0),
            needs_review=summary.needs_review + (1 if decision.needs_review else 0),
            skipped_existing_cards=summary.skipped_existing_cards,
            screened_items=summary.screened_items + 1,
            filtered_items=summary.filtered_items + (1 if filtered else 0),
        )

    db.commit()
    return summary
