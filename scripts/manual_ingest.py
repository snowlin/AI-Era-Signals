import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select

from app.database import SessionLocal, create_db
from app.models import Person, Source
from app.seed_data import seed_database
from app.services.ingestion import ManualRawItemInput, ingest_manual_raw_item


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manually ingest one raw source item.")
    parser.add_argument("--person-slug", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--text", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    create_db()
    db = SessionLocal()
    try:
        seed_database(db)
        person = db.scalar(select(Person).where(Person.slug == args.person_slug))
        source = db.scalar(select(Source).where(Source.source_type == "manual"))
        if person is None:
            raise SystemExit(f"Unknown person slug: {args.person_slug}")
        if source is None:
            raise SystemExit("Manual source was not seeded.")

        raw_item, card = ingest_manual_raw_item(
            db,
            ManualRawItemInput(
                person_id=person.id,
                source_id=source.id,
                title=args.title,
                source_url=args.source_url,
                raw_text=args.text,
            ),
        )
    finally:
        db.close()

    card_status = card.review_status if card else "no_card"
    print(f"Raw item {raw_item.id} status={raw_item.status} card_status={card_status}")


if __name__ == "__main__":
    main()
