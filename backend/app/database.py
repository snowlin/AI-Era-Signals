from collections.abc import Generator
from sqlalchemy import event, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False, "timeout": 30.0}
    if settings.database_url.startswith("sqlite")
    else {},
)

if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA busy_timeout=30000;")
        except Exception:
            pass
        try:
            cursor.execute("PRAGMA journal_mode=WAL;")
        except Exception:
            pass
        cursor.close()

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
        "resonance_reason_zh": "ALTER TABLE viewpoint_cards ADD COLUMN resonance_reason_zh TEXT NOT NULL DEFAULT ''",
        "five_dimension_judgment": (
            "ALTER TABLE viewpoint_cards ADD COLUMN five_dimension_judgment JSON NOT NULL DEFAULT '{}'"
        ),
        "next_actions": "ALTER TABLE viewpoint_cards ADD COLUMN next_actions JSON NOT NULL DEFAULT '[]'",
        "knowledge_deposit_value": (
            "ALTER TABLE viewpoint_cards ADD COLUMN knowledge_deposit_value JSON NOT NULL DEFAULT '{}'"
        ),
        "essence_analysis": "ALTER TABLE viewpoint_cards ADD COLUMN essence_analysis JSON NOT NULL DEFAULT '{}'",
        "signal_kind": (
            "ALTER TABLE viewpoint_cards ADD COLUMN signal_kind "
            "VARCHAR(60) NOT NULL DEFAULT 'person_viewpoint'"
        ),
        "pattern_tags": "ALTER TABLE viewpoint_cards ADD COLUMN pattern_tags JSON NOT NULL DEFAULT '[]'",
        "decision_notes": "ALTER TABLE viewpoint_cards ADD COLUMN decision_notes TEXT NOT NULL DEFAULT ''",
        "reusable_principle": "ALTER TABLE viewpoint_cards ADD COLUMN reusable_principle TEXT NOT NULL DEFAULT ''",
        "knowledge_export_status": (
            "ALTER TABLE viewpoint_cards ADD COLUMN knowledge_export_status "
            "VARCHAR(40) NOT NULL DEFAULT 'not_exported'"
        ),
        "generation_meta": "ALTER TABLE viewpoint_cards ADD COLUMN generation_meta JSON NOT NULL DEFAULT '{}'",
        "review_note": "ALTER TABLE viewpoint_cards ADD COLUMN review_note TEXT NOT NULL DEFAULT ''",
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
