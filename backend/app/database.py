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
    table_names = inspector.get_table_names()
    viewpoint_migrations = {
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
    people_migrations = {
        "primary_track": (
            "ALTER TABLE people ADD COLUMN primary_track "
            "VARCHAR(80) NOT NULL DEFAULT 'ai_product_strategy'"
        ),
        "learning_tags": "ALTER TABLE people ADD COLUMN learning_tags JSON NOT NULL DEFAULT '[]'",
        "region": "ALTER TABLE people ADD COLUMN region VARCHAR(40) NOT NULL DEFAULT 'global'",
    }
    saved_card_migrations = {
        "library_category": (
            "ALTER TABLE user_saved_cards ADD COLUMN library_category "
            "VARCHAR(80) NOT NULL DEFAULT 'reading_inbox'"
        ),
        "personal_tags": "ALTER TABLE user_saved_cards ADD COLUMN personal_tags JSON NOT NULL DEFAULT '[]'",
        "resonance_reason_zh": "ALTER TABLE user_saved_cards ADD COLUMN resonance_reason_zh TEXT NOT NULL DEFAULT ''",
    }
    user_migrations = {
        "is_admin": "ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT 0",
        "email_verified": "ALTER TABLE users ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT 1",
        "account_status": "ALTER TABLE users ADD COLUMN account_status VARCHAR(40) NOT NULL DEFAULT 'active'",
        "last_login_at": "ALTER TABLE users ADD COLUMN last_login_at DATETIME",
    }
    with engine.begin() as connection:
        if "viewpoint_cards" in table_names:
            existing_columns = {column["name"] for column in inspector.get_columns("viewpoint_cards")}
            for column_name, statement in viewpoint_migrations.items():
                if column_name not in existing_columns:
                    connection.execute(text(statement))
        if "people" in table_names:
            existing_people_columns = {column["name"] for column in inspector.get_columns("people")}
            for column_name, statement in people_migrations.items():
                if column_name not in existing_people_columns:
                    connection.execute(text(statement))
        if "user_saved_cards" in table_names:
            existing_saved_card_columns = {column["name"] for column in inspector.get_columns("user_saved_cards")}
            for column_name, statement in saved_card_migrations.items():
                if column_name not in existing_saved_card_columns:
                    connection.execute(text(statement))
        if "users" in table_names:
            existing_user_columns = {column["name"] for column in inspector.get_columns("users")}
            for column_name, statement in user_migrations.items():
                if column_name not in existing_user_columns:
                    connection.execute(text(statement))
        if "email_auth_tokens" not in table_names:
            connection.execute(
                text(
                    "CREATE TABLE email_auth_tokens ("
                    "id INTEGER NOT NULL, "
                    "user_id INTEGER NOT NULL, "
                    "purpose VARCHAR(40) NOT NULL, "
                    "token_hash VARCHAR(128) NOT NULL, "
                    "expires_at DATETIME NOT NULL, "
                    "used_at DATETIME, "
                    "created_at DATETIME, "
                    "updated_at DATETIME, "
                    "PRIMARY KEY (id), "
                    "FOREIGN KEY(user_id) REFERENCES users (id)"
                    ")"
                )
            )
            connection.execute(text("CREATE INDEX ix_email_auth_tokens_id ON email_auth_tokens (id)"))
            connection.execute(text("CREATE INDEX ix_email_auth_tokens_user_id ON email_auth_tokens (user_id)"))
            connection.execute(text("CREATE INDEX ix_email_auth_tokens_purpose ON email_auth_tokens (purpose)"))
            connection.execute(text("CREATE UNIQUE INDEX ix_email_auth_tokens_token_hash ON email_auth_tokens (token_hash)"))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
