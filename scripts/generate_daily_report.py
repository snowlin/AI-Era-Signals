import argparse
from datetime import UTC, datetime
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
DEFAULT_REPORTS_DIR = PROJECT_ROOT / "reports"
sys.path.insert(0, str(BACKEND_ROOT))

from app.database import SessionLocal, create_db
from app.seed_data import seed_database
from app.services.reports import build_daily_markdown_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a Markdown daily report from approved cards.")
    parser.add_argument("--date", default=None, help="Report date in YYYY-MM-DD format. Defaults to today.")
    parser.add_argument("--output", default=None, help="Output path. Defaults to reports/YYYY-MM-DD-daily.md.")
    parser.add_argument("--limit", type=int, default=10, help="Maximum number of cards to include.")
    return parser.parse_args()


def parse_report_date(value: str | None) -> datetime:
    if value is None:
        return datetime.now(UTC)
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


def main() -> None:
    args = parse_args()
    report_date = parse_report_date(args.date)
    output_path = Path(args.output) if args.output else DEFAULT_REPORTS_DIR / f"{report_date.date().isoformat()}-daily.md"

    create_db()
    db = SessionLocal()
    try:
        seed_database(db)
        report = build_daily_markdown_report(db, report_date=report_date, limit=args.limit)
    finally:
        db.close()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"Daily report written to {output_path}")


if __name__ == "__main__":
    main()
