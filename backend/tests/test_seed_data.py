from datetime import UTC, datetime
import csv
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.seed_data import seed_database


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_MANIFEST = PROJECT_ROOT / "docs" / "source-account-manifest.csv"

YAO_CLASS_SLUGS_FROM_REQUESTED_IMAGE = {
    "andrew-chi-chih-yao",
    "shunyu-yao",
    "lijie-chen",
    "dingli-yu",
    "zuofan-wu",
    "zhizhou-ren",
    "huiwen-chang",
    "peilin-zhong",
    "yuqing-ai",
    "tiancheng-lou",
    "yin-qi",
    "wenbin-tang",
    "yang-mu",
    "danqi-chen",
    "rong-ge",
    "tengyu-ma",
    "yuanming-hu",
}

CHINA_LEARNING_MATRIX_SLUGS = {
    "liang-wenfeng",
    "lu-qi",
    "wang-xiaochuan",
    "yang-zhilin",
    "yan-junjie",
    "wang-xingxing",
    "zhang-bo",
    "zhang-linfeng",
    "wang-haifeng",
    "xu-li",
    "zhu-xiaohu",
}

ALLOWED_PRIMARY_TRACKS = {
    "foundation_theory",
    "frontier_model",
    "ai_product_strategy",
    "ai_engineering_agent",
    "ai_for_science",
    "robotics_embodied_ai",
    "startup_investment",
    "community_signal",
}


def make_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def test_seed_database_uses_real_role_source_urls() -> None:
    db = make_session()

    seed_database(db)

    people = db.query(Person).order_by(Person.id).all()
    assert len(people) >= 20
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
            primary_track="foundation_theory",
            learning_tags=["career_growth"],
            region="global",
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


def test_seed_database_includes_yao_class_figures_from_requested_image() -> None:
    db = make_session()

    seed_database(db)

    people_by_slug = {person.slug: person for person in db.query(Person).all()}
    assert YAO_CLASS_SLUGS_FROM_REQUESTED_IMAGE <= set(people_by_slug)
    for slug in YAO_CLASS_SLUGS_FROM_REQUESTED_IMAGE:
        person = people_by_slug[slug]
        assert person.tier == "yao_class"
        assert person.role_source_url.startswith("https://")
        assert person.name in person.tracking_keywords


def test_seed_database_assigns_learning_tracks_to_global_yao_and_china_people() -> None:
    db = make_session()

    seed_database(db)

    people_by_slug = {person.slug: person for person in db.query(Person).all()}
    expected_slugs = {
        "sam-altman",
        "andrej-karpathy",
        "andrew-chi-chih-yao",
        "shunyu-yao",
        "yuanming-hu",
        *CHINA_LEARNING_MATRIX_SLUGS,
    }
    assert expected_slugs <= set(people_by_slug)
    for slug in expected_slugs:
        person = people_by_slug[slug]
        assert person.primary_track in ALLOWED_PRIMARY_TRACKS
        assert person.learning_tags
        assert person.region in {"global", "china", "chinese_origin_global", "community"}

    assert people_by_slug["liang-wenfeng"].primary_track == "frontier_model"
    assert "technical_judgment" in people_by_slug["liang-wenfeng"].learning_tags
    assert people_by_slug["lu-qi"].primary_track == "startup_investment"
    assert "career_growth" in people_by_slug["lu-qi"].learning_tags
    assert people_by_slug["wang-xingxing"].primary_track == "robotics_embodied_ai"
    assert people_by_slug["andrew-chi-chih-yao"].primary_track == "foundation_theory"


def test_source_manifest_contains_public_sources_for_yao_class_figures() -> None:
    with SOURCE_MANIFEST.open(newline="", encoding="utf-8") as manifest_file:
        rows = {row["person_slug"]: row for row in csv.DictReader(manifest_file)}

    assert YAO_CLASS_SLUGS_FROM_REQUESTED_IMAGE <= set(rows)
    for slug in YAO_CLASS_SLUGS_FROM_REQUESTED_IMAGE:
        row = rows[slug]
        source_fields = [
            row["official_site_url"],
            row["official_blog_feed_url"],
            row["github_owner"],
            row["arxiv_author_query"],
            row["semantic_scholar_author_id"],
        ]
        assert any(value.strip() for value in source_fields)
        assert row["manual_review_required"] == "true"


def test_source_manifest_contains_sources_for_china_learning_matrix() -> None:
    with SOURCE_MANIFEST.open(newline="", encoding="utf-8") as manifest_file:
        rows = {row["person_slug"]: row for row in csv.DictReader(manifest_file)}

    assert CHINA_LEARNING_MATRIX_SLUGS <= set(rows)
    for slug in CHINA_LEARNING_MATRIX_SLUGS:
        row = rows[slug]
        source_fields = [
            row["official_site_url"],
            row["official_blog_feed_url"],
            row["github_owner"],
            row["arxiv_author_query"],
            row["semantic_scholar_author_id"],
        ]
        assert any(value.strip() for value in source_fields)
        assert "primary_track=" in row["source_notes"]
        assert "learning_tags=" in row["source_notes"]
        assert row["manual_review_required"] == "true"
