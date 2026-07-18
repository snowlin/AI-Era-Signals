from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def create_db() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()


def ensure_sqlite_schema() -> None:
    if not settings.database_url.startswith("sqlite"):
        return
    inspector = inspect(engine)
    if "viewpoint_cards" not in inspector.get_table_names():
        return
    existing_columns = {column["name"] for column in inspector.get_columns("viewpoint_cards")}
    migrations = {
        "product_implication_zh": "ALTER TABLE viewpoint_cards ADD COLUMN product_implication_zh TEXT NOT NULL DEFAULT ''",
        "technical_implication_zh": "ALTER TABLE viewpoint_cards ADD COLUMN technical_implication_zh TEXT NOT NULL DEFAULT ''",
        "startup_implication_zh": "ALTER TABLE viewpoint_cards ADD COLUMN startup_implication_zh TEXT NOT NULL DEFAULT ''",
        "pattern_tags": "ALTER TABLE viewpoint_cards ADD COLUMN pattern_tags JSON NOT NULL DEFAULT '[]'",
        "decision_notes": "ALTER TABLE viewpoint_cards ADD COLUMN decision_notes TEXT NOT NULL DEFAULT ''",
        "reusable_principle": "ALTER TABLE viewpoint_cards ADD COLUMN reusable_principle TEXT NOT NULL DEFAULT ''",
        "knowledge_export_status": (
            "ALTER TABLE viewpoint_cards ADD COLUMN knowledge_export_status "
            "VARCHAR(40) NOT NULL DEFAULT 'not_exported'"
        ),
    }
    with engine.begin() as connection:
        for column_name, statement in migrations.items():
            if column_name not in existing_columns:
                connection.execute(text(statement))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
