import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import shutil
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import SessionLocal, create_db
from app.models import RawItem, ViewpointCard


@dataclass(frozen=True)
class DuplicateCleanupPlan:
    source_url: str
    keep_raw_item_id: int
    keep_viewpoint_card_id: int | None
    delete_raw_item_ids: list[int]
    delete_viewpoint_card_ids: list[int]
    reason: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean duplicate raw items and viewpoint cards by exact source URL.")
    parser.add_argument("--apply", action="store_true", help="Actually delete duplicate rows. Default is dry-run.")
    parser.add_argument("--limit", type=int, default=0, help="Limit duplicate source groups. 0 means no limit.")
    return parser.parse_args()


def duplicate_source_urls(db: Session, limit: int = 0) -> list[str]:
    statement = (
        select(RawItem.source_url)
        .where(RawItem.source_url != "")
        .group_by(RawItem.source_url)
        .having(func.count(RawItem.id) > 1)
        .order_by(func.count(RawItem.id).desc(), RawItem.source_url.asc())
    )
    if limit > 0:
        statement = statement.limit(limit)
    return list(db.scalars(statement))


def build_cleanup_plan(db: Session, source_url: str) -> DuplicateCleanupPlan:
    raw_items = list(
        db.scalars(
            select(RawItem)
            .options(joinedload(RawItem.person))
            .where(RawItem.source_url == source_url)
            .order_by(RawItem.created_at.asc(), RawItem.id.asc())
        )
    )
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(joinedload(ViewpointCard.person), joinedload(ViewpointCard.raw_item))
            .where(ViewpointCard.source_url == source_url)
            .order_by(ViewpointCard.created_at.asc(), ViewpointCard.id.asc())
        )
    )
    keep_card = max(cards, key=_card_rank) if cards else None
    keep_raw_item = keep_card.raw_item if keep_card else raw_items[0]
    reason = _keep_reason(keep_card, keep_raw_item)

    return DuplicateCleanupPlan(
        source_url=source_url,
        keep_raw_item_id=keep_raw_item.id,
        keep_viewpoint_card_id=keep_card.id if keep_card else None,
        delete_raw_item_ids=[raw_item.id for raw_item in raw_items if raw_item.id != keep_raw_item.id],
        delete_viewpoint_card_ids=[card.id for card in cards if keep_card is None or card.id != keep_card.id],
        reason=reason,
    )


def _card_rank(card: ViewpointCard) -> tuple[int, float, datetime, int]:
    return (
        _person_match_score(card),
        card.confidence_score,
        card.created_at,
        card.id,
    )


def _person_match_score(card: ViewpointCard) -> int:
    if not card.person:
        return 0

    person_name = card.person.name
    raw_text = card.raw_item.raw_text if card.raw_item else ""
    return (
        4 * int(_contains_person_name(card.source_title, person_name))
        + 2 * int(_contains_person_name(card.viewpoint, person_name))
        + int(_contains_person_name(card.evidence_excerpt, person_name))
        + int(_contains_person_name(raw_text, person_name))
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


def _keep_reason(card: ViewpointCard | None, raw_item: RawItem) -> str:
    if card is None:
        return f"kept earliest raw item {raw_item.id}; no viewpoint card exists"
    if _person_match_score(card) > 0:
        return f"kept card {card.id} because source text best matches {card.person.name}"
    return f"kept card {card.id} by confidence/date tie-breaker"


def apply_cleanup_plan(db: Session, plan: DuplicateCleanupPlan) -> None:
    if plan.delete_viewpoint_card_ids:
        db.execute(delete(ViewpointCard).where(ViewpointCard.id.in_(plan.delete_viewpoint_card_ids)))
    if plan.delete_raw_item_ids:
        db.execute(delete(RawItem).where(RawItem.id.in_(plan.delete_raw_item_ids)))


def backup_database() -> Path:
    database_url = settings.database_url
    sqlite_prefix = "sqlite:///"
    if not database_url.startswith(sqlite_prefix) or database_url == "sqlite:///:memory:":
        raise SystemExit("Backup is only supported for file-based SQLite databases.")

    database_path = Path(database_url.removeprefix(sqlite_prefix))
    if not database_path.exists():
        raise SystemExit(f"Database file was not found: {database_path}")

    backup_dir = BACKEND_ROOT / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    backup_path = backup_dir / f"{database_path.stem}.before_duplicate_cleanup.{timestamp}{database_path.suffix}"
    shutil.copy2(database_path, backup_path)
    return backup_path


def main() -> None:
    args = parse_args()
    create_db()
    db = SessionLocal()
    try:
        urls = duplicate_source_urls(db, args.limit)
        plans = [build_cleanup_plan(db, source_url) for source_url in urls]
        total_raw_items = sum(len(plan.delete_raw_item_ids) for plan in plans)
        total_cards = sum(len(plan.delete_viewpoint_card_ids) for plan in plans)

        mode = "APPLY" if args.apply else "DRY-RUN"
        print(f"{mode}: duplicate source groups={len(plans)} raw_items_to_delete={total_raw_items} cards_to_delete={total_cards}")
        for plan in plans:
            print(
                f"- keep raw_item={plan.keep_raw_item_id} card={plan.keep_viewpoint_card_id} "
                f"delete_raw_items={plan.delete_raw_item_ids} delete_cards={plan.delete_viewpoint_card_ids} "
                f"url={plan.source_url} reason={plan.reason}"
            )

        if not args.apply:
            print("No rows were deleted. Re-run with --apply to delete after reviewing the plan.")
            return

        backup_path = backup_database()
        for plan in plans:
            apply_cleanup_plan(db, plan)
        db.commit()
        print(f"Deleted duplicate rows. Backup saved to {backup_path}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
