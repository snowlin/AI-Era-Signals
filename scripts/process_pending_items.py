import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.database import SessionLocal, create_db
from app.seed_data import seed_database
from app.services.ingestion import process_pending_raw_items, refresh_existing_card_insights, screen_existing_raw_items
from app.services.ingestion import refresh_existing_thought_card_fields


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Process queued raw items into viewpoint cards.")
    parser.add_argument("--limit", type=int, default=50, help="Maximum queued raw items to process.")
    parser.add_argument(
        "--include-not-relevant",
        action="store_true",
        help="Reprocess raw items previously marked not_relevant after extraction logic changes.",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Seed people and default sources before processing.",
    )
    parser.add_argument(
        "--refresh-existing-cards",
        action="store_true",
        help="Regenerate insight fields for existing viewpoint cards instead of processing queued raw items.",
    )
    parser.add_argument(
        "--refresh-thought-fields",
        action="store_true",
        help="Backfill AI-ROS thought fields without regenerating career or growth implications.",
    )
    parser.add_argument(
        "--backfill-missing-thought-fields",
        action="store_true",
        help="Only backfill existing cards that still have the pre-AI-ROS thought field defaults.",
    )
    parser.add_argument(
        "--screen-existing-raw-items",
        action="store_true",
        help="Run quality screening on existing raw items and reject low-value cards.",
    )
    return parser.parse_args()


def statuses_to_process(args: argparse.Namespace) -> list[str]:
    statuses = ["new", "failed"]
    if args.include_not_relevant:
        statuses.append("not_relevant")
    return statuses


def main() -> None:
    args = parse_args()
    create_db()
    db = SessionLocal()
    try:
        if args.seed:
            seed_database(db)
        if args.refresh_existing_cards:
            summary = refresh_existing_card_insights(db, limit=args.limit)
        elif args.backfill_missing_thought_fields:
            summary = refresh_existing_thought_card_fields(db, limit=args.limit, missing_only=True)
        elif args.refresh_thought_fields:
            summary = refresh_existing_thought_card_fields(db, limit=args.limit)
        elif args.screen_existing_raw_items:
            summary = screen_existing_raw_items(db, limit=args.limit)
        else:
            summary = process_pending_raw_items(db, limit=args.limit, statuses=statuses_to_process(args))
    finally:
        db.close()

    print(
        "Processed {processed} raw items; created {created_cards} cards; "
        "updated {updated_cards} cards; "
        "sent {needs_review} to review; marked {not_relevant} not relevant; "
        "screened {screened_items} raw items; filtered {filtered_items} low-quality items; "
        "skipped {skipped_existing_cards} existing cards.".format(
            processed=summary.processed,
            created_cards=summary.created_cards,
            updated_cards=summary.updated_cards,
            needs_review=summary.needs_review,
            not_relevant=summary.not_relevant,
            screened_items=summary.screened_items,
            filtered_items=summary.filtered_items,
            skipped_existing_cards=summary.skipped_existing_cards,
        )
    )


if __name__ == "__main__":
    main()
