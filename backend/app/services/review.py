from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import ViewpointCard


def list_pending_review_cards(db: Session) -> list[ViewpointCard]:
    return list(
        db.scalars(
            select(ViewpointCard)
            .options(joinedload(ViewpointCard.person), joinedload(ViewpointCard.raw_item))
            .where(ViewpointCard.review_status == "pending")
            .order_by(ViewpointCard.created_at.desc())
        )
    )


def review_viewpoint_card(
    db: Session,
    viewpoint_id: int,
    review_status: str,
    review_note: str = "",
) -> ViewpointCard:
    if review_status not in {"approved", "pending", "rejected"}:
        raise ValueError("review_status must be approved, pending, or rejected")

    card = db.get(ViewpointCard, viewpoint_id)
    if card is None:
        raise ValueError(f"Viewpoint card {viewpoint_id} was not found")

    card.review_status = review_status
    card.review_note = review_note.strip()
    card.human_reviewed = review_status != "pending"
    db.commit()
    db.refresh(card)
    return card
