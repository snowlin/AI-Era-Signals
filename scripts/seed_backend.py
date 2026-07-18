from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.database import SessionLocal, create_db
from app.seed_data import seed_database


def main() -> None:
    create_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    print("Seeded AI Era Signals backend data.")


if __name__ == "__main__":
    main()
