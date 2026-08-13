from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import RawItem, User, UserSavedCard, ViewpointCard
from app.services.extraction import MockExtractionService
from app.services.ingestion import regenerate_viewpoint_card_ai_fields
from app.services.insight_agent import InsightAgent
from app.services.thought_agent import ThoughtAgent


def list_pending_review_cards(db: Session) -> list[ViewpointCard]:
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(
                joinedload(ViewpointCard.person),
                joinedload(ViewpointCard.raw_item).joinedload(RawItem.source),
            )
            .where(ViewpointCard.review_status == "pending")
            .order_by(ViewpointCard.updated_at.desc())
        )
    )
    return dedupe_cards_by_source_url(cards)


def list_approved_review_cards(db: Session) -> list[ViewpointCard]:
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(
                joinedload(ViewpointCard.person),
                joinedload(ViewpointCard.raw_item).joinedload(RawItem.source),
            )
            .where(ViewpointCard.review_status == "approved")
            .order_by(ViewpointCard.updated_at.desc())
        )
    )
    return dedupe_cards_by_source_url(cards)


def list_user_candidate_cards(db: Session, user: User) -> list[ViewpointCard]:
    saved_card_ids = set(
        db.scalars(
            select(UserSavedCard.viewpoint_card_id).where(UserSavedCard.user_id == user.id)
        )
    )
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(
                joinedload(ViewpointCard.person),
                joinedload(ViewpointCard.raw_item).joinedload(RawItem.source),
            )
            .where(ViewpointCard.review_status == "approved")
            .order_by(ViewpointCard.updated_at.desc())
        )
    )
    return [card for card in dedupe_cards_by_source_url(cards) if card.id not in saved_card_ids]


def dedupe_cards_by_source_url(cards: list[ViewpointCard]) -> list[ViewpointCard]:
    selected: dict[str, ViewpointCard] = {}
    for card in cards:
        key = _source_url_key(card.source_url) or f"card:{card.id}"
        current = selected.get(key)
        if current is None or _review_card_rank(card) > _review_card_rank(current):
            selected[key] = card

    return sorted(selected.values(), key=lambda card: (card.updated_at or card.created_at), reverse=True)


def _source_url_key(source_url: str) -> str:
    return source_url.strip().lower()


def _review_card_rank(card: ViewpointCard) -> tuple[int, float, object]:
    return (
        _card_person_match_score(card),
        card.confidence_score,
        card.created_at,
    )


def _card_person_match_score(card: ViewpointCard) -> int:
    if not card.person:
        return 0

    person_name = card.person.name
    return (
        4 * int(_contains_person_name(card.source_title, person_name))
        + 2 * int(_contains_person_name(card.viewpoint, person_name))
        + int(_contains_person_name(card.evidence_excerpt, person_name))
        + int(_contains_person_name(card.raw_item.raw_text if card.raw_item else "", person_name))
    )


def _contains_person_name(text: str, person_name: str) -> bool:
    normalized_text = text.lower()
    normalized_name = person_name.lower().strip()
    if not normalized_text or not normalized_name:
        return False
    if normalized_name in normalized_text:
        return True

    name_parts = [part for part in normalized_name.split() if part]
    return bool(name_parts) and all(part in normalized_text for part in name_parts)


def review_viewpoint_card(
    db: Session,
    viewpoint_id: int,
    review_status: str,
    review_note: str = "",
) -> ViewpointCard | None:
    if review_status not in {"approved", "pending", "rejected", "deleted"}:
        raise ValueError("review_status must be approved, pending, rejected, or deleted")

    card = db.get(ViewpointCard, viewpoint_id)
    if card is None:
        raise ValueError(f"Viewpoint card {viewpoint_id} was not found")

    if review_status in {"rejected", "deleted"}:
        db.delete(card)
        db.commit()
        return None

    card.review_status = review_status
    card.review_note = review_note.strip()
    card.human_reviewed = review_status != "pending"
    db.commit()
    db.refresh(card)
    return card


def batch_auto_review_cards(
    db: Session,
    limit: int = 50,
    min_confidence: float = 0.7,
    insight_agent: InsightAgent | None = None,
    thought_agent: ThoughtAgent | None = None,
    extraction_service: MockExtractionService | None = None,
) -> dict[str, int | str]:
    pending_cards = list(
        db.scalars(
            select(ViewpointCard)
            .where(ViewpointCard.review_status == "pending")
            .order_by(ViewpointCard.updated_at.desc())
            .limit(limit)
        )
    )

    auto_approved = 0
    auto_rejected = 0
    requires_human = 0

    for card in pending_cards:
        card = regenerate_viewpoint_card_ai_fields(
            db,
            card.id,
            insight_agent=insight_agent,
            thought_agent=thought_agent,
            extraction_service=extraction_service,
        )
        has_implications = bool(
            (card.career_implication_zh and card.career_implication_zh.strip())
            or (card.growth_implication_zh and card.growth_implication_zh.strip())
            or (card.product_implication_zh and card.product_implication_zh.strip())
            or (card.technical_implication_zh and card.technical_implication_zh.strip())
            or (card.startup_implication_zh and card.startup_implication_zh.strip())
        )
        has_meaningful_summary = bool(card.summary_zh and len(card.summary_zh.strip()) > 10)
        is_empty_fallback = (
            card.summary_zh.startswith("来源内容提到：") if card.summary_zh else True
        ) and not has_implications and len(card.evidence_excerpt or "") < 20
        has_model_judgment = _has_model_generated_judgment(card)

        if not has_model_judgment:
            card.review_note = "AI重新分析未形成有效结构化判断，留待人工复核"
            requires_human += 1
        elif card.confidence_score < 0.4 or is_empty_fallback:
            card.review_status = "rejected"
            card.review_note = "AI重新分析后判断：置信度过低或缺乏实质有效证据，自动下架"
            card.human_reviewed = False
            auto_rejected += 1
        elif card.confidence_score >= min_confidence and (has_implications or has_meaningful_summary):
            card.review_status = "approved"
            card.review_note = f"AI重新分析后判断：置信度{int(card.confidence_score * 100)}%且解读完整，自动通过"
            card.human_reviewed = False
            auto_approved += 1
        else:
            card.review_note = "AI重新分析后判断：需人工复核解读或校对匹配度"
            requires_human += 1

    db.commit()

    message = f"成功批量重新分析 {len(pending_cards)} 条待审核卡片：自动通过 {auto_approved} 条，自动下架 {auto_rejected} 条，留存 {requires_human} 条待人工复核。"
    return {
        "processed": len(pending_cards),
        "auto_approved": auto_approved,
        "auto_rejected": auto_rejected,
        "requires_human": requires_human,
        "message": message,
    }


def _has_model_generated_judgment(card: ViewpointCard) -> bool:
    generation_meta = card.generation_meta if isinstance(card.generation_meta, dict) else {}
    thought_meta = generation_meta.get("thought") if isinstance(generation_meta.get("thought"), dict) else {}
    provider = str(thought_meta.get("provider") or "").lower().strip()
    fallback_used = bool(thought_meta.get("fallback_used", False))
    has_thought_content = bool(
        card.resonance_reason_zh
        or card.five_dimension_judgment
        or card.next_actions
        or card.essence_analysis
        or card.knowledge_deposit_value
        or card.pattern_tags
        or card.decision_notes
        or card.reusable_principle
        or card.product_implication_zh
        or card.technical_implication_zh
        or card.startup_implication_zh
    )
    return provider in {"ollama", "openai"} and not fallback_used and has_thought_content
