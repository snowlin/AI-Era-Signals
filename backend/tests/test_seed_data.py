from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.seed_data import seed_database


def make_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def test_seed_database_uses_real_role_source_urls() -> None:
    db = make_session()

    seed_database(db)

    people = db.query(Person).order_by(Person.id).all()
    assert len(people) == 20
    assert all(person.role_source_url != "https://example.com/role-verification" for person in people)
    sam = next(person for person in people if person.slug == "sam-altman")
    assert sam.role_source_url.startswith("https://openai.com/")


def test_seed_database_refreshes_existing_role_metadata() -> None:
    db = make_session()
    db.add(
        Person(
            name="Sam Altman",
            slug="sam-altman",
            organization="OpenAI",
            role_title="CEO",
            role_source_url="https://example.com/role-verification",
            last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
            tracking_keywords=["Sam Altman", "OpenAI", "Sam Altman AI career"],
            tier="tier_1",
        )
    )
    db.commit()

    seed_database(db)

    sam = db.query(Person).filter_by(slug="sam-altman").one()
    assert sam.role_source_url.startswith("https://openai.com/")
    assert sam.role_source_url != "https://example.com/role-verification"


def test_seed_database_does_not_create_placeholder_viewpoints() -> None:
    db = make_session()

    seed_database(db)

    assert db.query(RawItem).count() == 0
    assert db.query(ViewpointCard).count() == 0


def test_seed_database_removes_existing_placeholder_viewpoints() -> None:
    db = make_session()
    seed_database(db)
    sam = db.query(Person).filter_by(slug="sam-altman").one()
    source = db.query(Source).filter_by(source_type="manual").one()
    raw = RawItem(
        source_id=source.id,
        person_id=sam.id,
        title="AI changes work and career",
        source_url="https://example.com/ai-career",
        raw_text="AI will change how people work, learn, and plan career growth.",
        status="processed",
    )
    db.add(raw)
    db.flush()
    db.add(
        ViewpointCard(
            raw_item_id=raw.id,
            person_id=sam.id,
            quote_type="paraphrase",
            viewpoint="AI is changing how people work, learn, and plan career growth.",
            summary_zh="该观点强调 AI 正在改变工作方式、学习路径与职业成长判断。",
            career_implication_zh="持续观察岗位任务如何被 AI 重组，并调整技能组合。",
            growth_implication_zh="把 AI 工具使用能力纳入日常学习和复盘。",
            career_relevance_score=0.82,
            growth_relevance_score=0.78,
            confidence_score=0.76,
            evidence_excerpt="AI will change how people work, learn, and plan career growth.",
            source_url="https://example.com/ai-career",
            review_status="approved",
            human_reviewed=False,
        )
    )
    db.commit()

    seed_database(db)

    assert db.query(ViewpointCard).count() == 0
    assert db.query(RawItem).count() == 0
