from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.services.reports import build_daily_markdown_report


def make_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def seed_report_card(db: Session) -> None:
    person = Person(
        name="Sam Altman",
        slug="sam-altman",
        organization="OpenAI",
        role_title="CEO",
        role_source_url="https://openai.com/",
        last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
        tracking_keywords=["Sam Altman", "OpenAI career"],
        tier="tier_1",
    )
    source = Source(
        name="Manual submission",
        source_type="manual",
        url="manual://local",
        reliability_note="Local manual source for tests.",
    )
    db.add_all([person, source])
    db.flush()
    raw_item = RawItem(
        source_id=source.id,
        person_id=person.id,
        title="AI and career growth",
        source_url="https://example.com/ai-career",
        raw_text="AI will change how people work, learn, and plan career growth.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    db.add(
        ViewpointCard(
            raw_item_id=raw_item.id,
            person_id=person.id,
            quote_type="paraphrase",
            viewpoint="AI will reshape career planning around faster learning loops.",
            summary_zh="AI 会重塑职业规划，让学习反馈更快。",
            career_implication_zh="职业选择需要更频繁地校准技能方向。",
            growth_implication_zh="个人成长要重视持续学习和复盘。",
            career_relevance_score=0.93,
            growth_relevance_score=0.88,
            confidence_score=0.91,
            evidence_excerpt="AI will change how people work, learn, and plan career growth.",
            source_url="https://example.com/ai-career",
            review_status="approved",
            human_reviewed=False,
        )
    )
    db.commit()


def test_daily_markdown_report_includes_approved_cards_and_trust_fields() -> None:
    db = make_session()
    seed_report_card(db)

    report = build_daily_markdown_report(db, report_date=datetime(2026, 6, 24, tzinfo=UTC))

    assert "# AI Era Signals Daily Report - 2026-06-24" in report
    assert "Sam Altman" in report
    assert "AI will reshape career planning" in report
    assert "quote_type: paraphrase" in report
    assert "confidence_score: 0.91" in report
    assert "https://example.com/ai-career" in report


def test_daily_markdown_report_excludes_pending_cards() -> None:
    db = make_session()
    seed_report_card(db)
    card = db.query(ViewpointCard).one()
    card.review_status = "pending"
    db.commit()

    report = build_daily_markdown_report(db, report_date=datetime(2026, 6, 24, tzinfo=UTC))

    assert "No approved viewpoint cards" in report
    assert "AI will reshape career planning" not in report
