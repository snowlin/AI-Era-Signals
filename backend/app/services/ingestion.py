from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import RawItem, ViewpointCard
from app.services.extraction import ExtractionResult, MockExtractionService, create_extraction_service
from app.services.insight_agent import InsightAgent, InsightInput, InsightResult, get_insight_agent
from app.services.quality_filter import assess_item_quality
from app.services.signal_kind import signal_kind_for_source_type
from app.services.thought_agent import ThoughtAgent, get_thought_agent
from app.services.thought_card_service import ThoughtCardFields, build_thought_card_fields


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


def ingest_manual_raw_item(
    db: Session,
    item: ManualRawItemInput,
    extraction_service: MockExtractionService | None = None,
    insight_agent: InsightAgent | None = None,
    thought_agent: ThoughtAgent | None = None,
) -> tuple[RawItem, ViewpointCard | None]:
    existing_raw_item = find_existing_raw_item_by_source_url(db, item.source_url)
    if existing_raw_item is not None:
        existing_card = db.scalar(
            select(ViewpointCard)
            .where(ViewpointCard.raw_item_id == existing_raw_item.id)
            .order_by(ViewpointCard.created_at.asc())
        )
        return existing_raw_item, existing_card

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

    extractor = extraction_service or create_extraction_service()
    result = extractor.extract(item.raw_text)

    card = apply_extraction_result(db, raw_item, result, insight_agent=insight_agent, thought_agent=thought_agent)
    db.commit()
    db.refresh(raw_item)
    if card is not None:
        db.refresh(card)
    return raw_item, card


def find_existing_raw_item_by_source_url(db: Session, source_url: str) -> RawItem | None:
    normalized_source_url = source_url.strip()
    if not normalized_source_url:
        return None

    return db.scalar(
        select(RawItem)
        .where(RawItem.source_url == normalized_source_url)
        .order_by(RawItem.created_at.asc())
    )


def apply_extraction_result(
    db: Session,
    raw_item: RawItem,
    result: ExtractionResult,
    insight_agent: InsightAgent | None = None,
    thought_agent: ThoughtAgent | None = None,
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
    thought_fields = build_thought_card_fields(
        raw_item,
        result,
        person_name=raw_item.person.name,
        organization=raw_item.person.organization,
        role_title=raw_item.person.role_title,
        career_implication_zh=insight.career_implication_zh,
        growth_implication_zh=insight.growth_implication_zh,
        thought_agent=thought_agent,
    )
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=raw_item.person_id,
        signal_kind=signal_kind_for_source_type(raw_item.source.source_type if raw_item.source else ""),
        quote_type=result.quote_type,
        viewpoint=result.viewpoint,
        summary_zh=result.summary_zh,
        career_implication_zh=insight.career_implication_zh,
        growth_implication_zh=insight.growth_implication_zh,
        product_implication_zh=thought_fields.product_implication_zh,
        technical_implication_zh=thought_fields.technical_implication_zh,
        startup_implication_zh=thought_fields.startup_implication_zh,
        resonance_reason_zh=thought_fields.resonance_reason_zh,
        five_dimension_judgment=thought_fields.five_dimension_judgment,
        next_actions=thought_fields.next_actions,
        essence_analysis=thought_fields.essence_analysis,
        knowledge_deposit_value=thought_fields.knowledge_deposit_value,
        pattern_tags=thought_fields.pattern_tags,
        decision_notes=thought_fields.decision_notes,
        reusable_principle=thought_fields.reusable_principle,
        knowledge_export_status=thought_fields.knowledge_export_status,
        generation_meta=build_generation_meta(
            result=result,
            insight=insight,
            thought_fields=thought_fields,
        ),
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
    thought_agent: ThoughtAgent | None = None,
    limit: int = 50,
    statuses: list[str] | None = None,
) -> ProcessingSummary:
    extractor = extraction_service or create_extraction_service()
    agent = insight_agent or get_insight_agent()
    ai_ros_agent = thought_agent or get_thought_agent()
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
                card = apply_extraction_result(db, raw_item, result, insight_agent=agent, thought_agent=ai_ros_agent)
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
    thought_agent: ThoughtAgent | None = None,
    extraction_service: MockExtractionService | None = None,
    limit: int = 50,
) -> ProcessingSummary:
    agent = insight_agent or get_insight_agent()
    ai_ros_agent = thought_agent or get_thought_agent()
    extractor = extraction_service or create_extraction_service()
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
        thought_fields = build_thought_card_fields(
            raw_item,
            result,
            person_name=card.person.name,
            organization=card.person.organization,
            role_title=card.person.role_title,
            career_implication_zh=insight.career_implication_zh,
            growth_implication_zh=insight.growth_implication_zh,
            thought_agent=ai_ros_agent,
        )
        card.product_implication_zh = thought_fields.product_implication_zh
        card.technical_implication_zh = thought_fields.technical_implication_zh
        card.startup_implication_zh = thought_fields.startup_implication_zh
        card.signal_kind = signal_kind_for_source_type(raw_item.source.source_type if raw_item.source else "")
        card.resonance_reason_zh = thought_fields.resonance_reason_zh
        card.five_dimension_judgment = thought_fields.five_dimension_judgment
        card.next_actions = thought_fields.next_actions
        card.essence_analysis = thought_fields.essence_analysis
        card.knowledge_deposit_value = thought_fields.knowledge_deposit_value
        card.pattern_tags = thought_fields.pattern_tags
        card.decision_notes = thought_fields.decision_notes
        card.reusable_principle = thought_fields.reusable_principle
        card.knowledge_export_status = thought_fields.knowledge_export_status
        card.generation_meta = build_generation_meta(
            result=result,
            insight=insight,
            thought_fields=thought_fields,
        )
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
    thought_agent: ThoughtAgent | None = None,
    limit: int = 100,
    missing_only: bool = False,
) -> ProcessingSummary:
    ai_ros_agent = thought_agent or get_thought_agent()
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .order_by(ViewpointCard.updated_at.asc())
        )
    )
    if missing_only:
        cards = [card for card in cards if _needs_thought_field_backfill(card)]
    cards = cards[:limit]
    summary = ProcessingSummary()

    for card in cards:
        thought_fields = build_thought_card_fields(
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
            person_name=card.person.name,
            organization=card.person.organization,
            role_title=card.person.role_title,
            career_implication_zh=card.career_implication_zh,
            growth_implication_zh=card.growth_implication_zh,
            thought_agent=ai_ros_agent,
        )
        if missing_only and not _thought_fields_have_generated_content(thought_fields):
            continue
        card.product_implication_zh = thought_fields.product_implication_zh
        card.technical_implication_zh = thought_fields.technical_implication_zh
        card.startup_implication_zh = thought_fields.startup_implication_zh
        card.signal_kind = signal_kind_for_source_type(card.raw_item.source.source_type if card.raw_item.source else "")
        card.resonance_reason_zh = thought_fields.resonance_reason_zh
        card.five_dimension_judgment = thought_fields.five_dimension_judgment
        card.next_actions = thought_fields.next_actions
        card.essence_analysis = thought_fields.essence_analysis
        card.knowledge_deposit_value = thought_fields.knowledge_deposit_value
        card.pattern_tags = thought_fields.pattern_tags
        card.decision_notes = thought_fields.decision_notes
        card.reusable_principle = thought_fields.reusable_principle
        card.knowledge_export_status = thought_fields.knowledge_export_status
        card.generation_meta = merge_generation_meta(
            card.generation_meta,
            thought=thought_fields.generation_meta,
        )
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


def regenerate_viewpoint_card_ai_fields(
    db: Session,
    viewpoint_id: int,
    insight_agent: InsightAgent | None = None,
    thought_agent: ThoughtAgent | None = None,
    extraction_service: MockExtractionService | None = None,
    analysis_prompt: str = "",
) -> ViewpointCard:
    card = db.scalar(select(ViewpointCard).where(ViewpointCard.id == viewpoint_id))
    if card is None:
        raise ValueError(f"ViewpointCard with id {viewpoint_id} not found.")

    agent = insight_agent or get_insight_agent()
    ai_ros_agent = thought_agent or get_thought_agent()
    extractor = extraction_service or create_extraction_service()

    raw_item = card.raw_item
    result = extractor.extract(raw_item.raw_text)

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

    thought_fields = build_thought_card_fields(
        raw_item,
        result,
        person_name=card.person.name,
        organization=card.person.organization,
        role_title=card.person.role_title,
        career_implication_zh=insight.career_implication_zh,
        growth_implication_zh=insight.growth_implication_zh,
        thought_agent=ai_ros_agent,
        force=True,
        user_analysis_prompt=analysis_prompt,
    )
    card.product_implication_zh = thought_fields.product_implication_zh
    card.technical_implication_zh = thought_fields.technical_implication_zh
    card.startup_implication_zh = thought_fields.startup_implication_zh
    card.resonance_reason_zh = thought_fields.resonance_reason_zh
    card.five_dimension_judgment = thought_fields.five_dimension_judgment
    card.next_actions = thought_fields.next_actions
    card.essence_analysis = thought_fields.essence_analysis
    card.knowledge_deposit_value = thought_fields.knowledge_deposit_value
    card.pattern_tags = thought_fields.pattern_tags
    card.decision_notes = thought_fields.decision_notes
    card.reusable_principle = thought_fields.reusable_principle
    card.knowledge_export_status = thought_fields.knowledge_export_status
    card.generation_meta = build_generation_meta(
        result=result,
        insight=insight,
        thought_fields=thought_fields,
    )

    db.commit()
    db.refresh(card)
    return card


def _needs_thought_field_backfill(card: ViewpointCard) -> bool:
    if card.knowledge_export_status == "exported":
        return False
    has_v2_content = bool(
        card.resonance_reason_zh
        or card.five_dimension_judgment
        or card.next_actions
        or card.essence_analysis
        or card.knowledge_deposit_value
    )
    return (
        card.knowledge_export_status == "not_exported"
        or not has_v2_content
        or card.resonance_reason_zh is None
        or card.five_dimension_judgment is None
        or card.next_actions is None
        or card.essence_analysis is None
        or card.knowledge_deposit_value is None
        or card.pattern_tags is None
        or card.decision_notes is None
        or card.reusable_principle is None
    )


def _thought_fields_have_generated_content(fields: ThoughtCardFields) -> bool:
    return bool(
        fields.resonance_reason_zh
        or fields.five_dimension_judgment
        or fields.next_actions
        or fields.essence_analysis
        or fields.knowledge_deposit_value
        or fields.product_implication_zh
        or fields.technical_implication_zh
        or fields.startup_implication_zh
        or fields.pattern_tags
        or fields.decision_notes
        or fields.reusable_principle
    )


def build_generation_meta(
    *,
    result: ExtractionResult,
    insight: InsightResult,
    thought_fields: ThoughtCardFields,
) -> dict[str, object]:
    return {
        "score": normalize_generation_step_meta(
            result.score_generation_meta,
            default_provider=settings.score_agent_provider,
            default_reason="score generation source was not reported",
        ),
        "insight": normalize_generation_step_meta(
            insight.generation_meta,
            default_provider=settings.insight_agent_provider,
            default_reason="insight generation source was not reported",
        ),
        "thought": normalize_generation_step_meta(
            thought_fields.generation_meta,
            default_provider=settings.thought_agent_provider,
            default_reason="thought generation source was not reported",
        ),
    }


def merge_generation_meta(existing: object, **updates: dict[str, object]) -> dict[str, object]:
    merged = existing.copy() if isinstance(existing, dict) else {}
    for key, value in updates.items():
        merged[key] = normalize_generation_step_meta(
            value,
            default_provider=settings.thought_agent_provider if key == "thought" else "unknown",
            default_reason=f"{key} generation source was not reported",
        )
    return merged


def normalize_generation_step_meta(
    value: object,
    *,
    default_provider: str,
    default_reason: str,
) -> dict[str, object]:
    raw_meta = value if isinstance(value, dict) else {}
    provider = str(raw_meta.get("provider") or default_provider or "unknown").lower().strip()
    model = str(raw_meta.get("model") or "")
    if not model and provider in {"ollama", "openai"}:
        model = settings.ollama_model if provider == "ollama" else settings.openai_model

    meta: dict[str, object] = {
        "provider": provider,
        "model": model,
        "fallback_used": bool(raw_meta.get("fallback_used", False)),
        "reason": str(raw_meta.get("reason") or default_reason),
    }
    requested_provider = raw_meta.get("requested_provider")
    requested_model = raw_meta.get("requested_model")
    if requested_provider:
        meta["requested_provider"] = str(requested_provider)
    if requested_model:
        meta["requested_model"] = str(requested_model)
    if settings.run_id:
        meta["run_id"] = settings.run_id
    return meta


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
