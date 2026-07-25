from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import RawItem, ViewpointCard


def list_pending_review_cards(db: Session) -> list[ViewpointCard]:
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(
                joinedload(ViewpointCard.person),
                joinedload(ViewpointCard.raw_item).joinedload(RawItem.source),
            )
            .where(ViewpointCard.review_status == "pending")
            .order_by(ViewpointCard.created_at.desc())
        )
    )
    return dedupe_cards_by_source_url(cards)


def dedupe_cards_by_source_url(cards: list[ViewpointCard]) -> list[ViewpointCard]:
    selected: dict[str, ViewpointCard] = {}
    for card in cards:
        key = _source_url_key(card.source_url) or f"card:{card.id}"
        current = selected.get(key)
        if current is None or _review_card_rank(card) > _review_card_rank(current):
            selected[key] = card

    return sorted(selected.values(), key=lambda card: card.created_at, reverse=True)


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
