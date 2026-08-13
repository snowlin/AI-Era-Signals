from sqlalchemy import create_engine, inspect

from app.database import Base
import app.models  # noqa: F401


def test_models_create_expected_tables() -> None:
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(bind=engine)

    table_names = set(inspect(engine).get_table_names())
    assert table_names == {
        "people",
        "sources",
        "raw_items",
        "viewpoint_cards",
        "plans",
        "users",
        "usage_events",
        "user_saved_cards",
        "review_actions",
        "email_auth_tokens",
    }

    viewpoint_columns = {column["name"] for column in inspect(engine).get_columns("viewpoint_cards")}
    assert {
        "product_implication_zh",
        "technical_implication_zh",
        "startup_implication_zh",
        "resonance_reason_zh",
        "five_dimension_judgment",
        "next_actions",
        "knowledge_deposit_value",
        "essence_analysis",
        "pattern_tags",
        "decision_notes",
        "reusable_principle",
        "knowledge_export_status",
        "generation_meta",
        "signal_kind",
    }.issubset(viewpoint_columns)

    people_columns = {column["name"] for column in inspect(engine).get_columns("people")}
    assert {"primary_track", "learning_tags", "region"}.issubset(people_columns)

    saved_card_columns = {column["name"] for column in inspect(engine).get_columns("user_saved_cards")}
    assert {"library_category", "personal_tags", "resonance_reason_zh"}.issubset(saved_card_columns)
