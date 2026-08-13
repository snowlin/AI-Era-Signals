from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import RawItem, User, UserSavedCard, ViewpointCard


def list_user_saved_viewpoint_cards(db: Session, user: User) -> list[ViewpointCard]:
    saved_cards = list(
        db.scalars(
            select(UserSavedCard)
            .options(
                joinedload(UserSavedCard.viewpoint_card).joinedload(ViewpointCard.person),
                joinedload(UserSavedCard.viewpoint_card)
                .joinedload(ViewpointCard.raw_item)
                .joinedload(RawItem.source),
            )
            .where(UserSavedCard.user_id == user.id)
            .order_by(UserSavedCard.updated_at.desc())
        )
    )
    return [saved_card.viewpoint_card for saved_card in saved_cards if saved_card.viewpoint_card is not None]


def save_viewpoint_card_for_user(
    db: Session,
    user: User,
    *,
    viewpoint_card_id: int,
    user_note: str = "",
    library_category: str = "reading_inbox",
    personal_tags: list[str] | None = None,
    resonance_reason_zh: str = "",
) -> UserSavedCard:
    card = db.get(ViewpointCard, viewpoint_card_id)
    if card is None:
        raise ValueError(f"Viewpoint card {viewpoint_card_id} was not found")

    saved_card = db.scalar(
        select(UserSavedCard).where(
            UserSavedCard.user_id == user.id,
            UserSavedCard.viewpoint_card_id == viewpoint_card_id,
        )
    )
    if saved_card is None:
        saved_card = UserSavedCard(user_id=user.id, viewpoint_card_id=viewpoint_card_id)
        db.add(saved_card)

    saved_card.user_note = user_note.strip()
    saved_card.library_category = library_category.strip() or "reading_inbox"
    saved_card.personal_tags = [tag.strip() for tag in personal_tags or [] if tag.strip()]
    saved_card.resonance_reason_zh = resonance_reason_zh.strip()
    db.commit()
    db.refresh(saved_card)
    return saved_card
