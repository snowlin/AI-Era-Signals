from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.seed_data import seed_database


def make_test_client() -> TestClient:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            seed_database(db)
            yield db
        finally:
            db.close()

    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_health_endpoint() -> None:
    client = make_test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ai-era-signals-backend"}


def test_people_endpoint_returns_seeded_people() -> None:
    client = make_test_client()

    response = client.get("/people")

    assert response.status_code == 200
    people = response.json()
    assert len(people) >= 20
    assert people[0]["slug"] == "sam-altman"


def test_manual_ingestion_viewpoint_listing_and_review() -> None:
    client = make_test_client()
    people = client.get("/people").json()
    person_id = people[0]["id"]

    ingest_response = client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI changes work",
            "source_url": "https://example.com/work",
            "raw_text": "AI will change how people work, learn, and plan career growth.",
            "published_at": "2026-07-18T09:30:00Z",
        },
    )
    assert ingest_response.status_code == 200
    body = ingest_response.json()
    assert body["raw_item"]["status"] == "processed"
    assert body["viewpoint_card"]["review_status"] == "approved"

    viewpoints_response = client.get("/viewpoints")
    assert viewpoints_response.status_code == 200
    viewpoints = viewpoints_response.json()
    assert len(viewpoints) == 1
    assert any(v["source_url"] == "https://example.com/work" for v in viewpoints)
    assert "created_at" in viewpoints[0]
    assert viewpoints[0]["source_title"] == "AI changes work"
    assert viewpoints[0]["source_type"] == "manual"
    assert viewpoints[0]["signal_kind"] == "person_viewpoint"
    assert viewpoints[0]["source_published_at"].startswith("2026-07-18T09:30:00")
    assert viewpoints[0]["product_implication_zh"].startswith("产品启发：")
    assert viewpoints[0]["technical_implication_zh"].startswith("技术启发：")
    assert viewpoints[0]["startup_implication_zh"].startswith("创业启发：")
    assert viewpoints[0]["resonance_reason_zh"].startswith("这条信号与个人 AI-ROS 有共鸣")
    assert "career" in viewpoints[0]["five_dimension_judgment"]
    assert len(viewpoints[0]["next_actions"]) == 2
    assert "suggested_library" in viewpoints[0]["knowledge_deposit_value"]
    assert viewpoints[0]["essence_analysis"]["timeless_conclusion_zh"]
    assert viewpoints[0]["essence_analysis"]["human_nature_zh"]
    assert viewpoints[0]["essence_analysis"]["reuse_scenarios_zh"]
    assert isinstance(viewpoints[0]["pattern_tags"], list)
    assert viewpoints[0]["decision_notes"].startswith("进入长期知识库前")
    assert viewpoints[0]["reusable_principle"].startswith("先把 AI 用在")
    assert viewpoints[0]["knowledge_export_status"] == "needs_review"

    review_response = client.get("/review-queue")
    assert review_response.status_code == 200
    assert review_response.json() == []


def test_viewpoints_endpoint_filters_by_created_time_range() -> None:
    client = make_test_client()
    people = client.get("/people").json()
    person_id = people[0]["id"]

    client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI changes work",
            "source_url": "https://example.com/work",
            "raw_text": "AI will change how people work, learn, and plan career growth.",
        },
    )

    future_response = client.get(
        "/viewpoints",
        params={
            "created_from": "2099-01-01T00:00:00Z",
            "created_to": "2099-01-02T00:00:00Z",
        },
    )
    assert future_response.status_code == 200
    assert future_response.json() == []

    broad_response = client.get(
        "/viewpoints",
        params={
            "created_from": "2000-01-01T00:00:00Z",
            "created_to": "2099-01-02T00:00:00Z",
        },
    )
    assert broad_response.status_code == 200
    assert len(broad_response.json()) == 1


def test_viewpoints_endpoint_filters_by_query_person_and_quote_type() -> None:
    client = make_test_client()
    people = client.get("/people").json()
    sam_id = people[0]["id"]
    dario_id = people[1]["id"]

    client.post(
        "/raw-items/manual",
        json={
            "person_id": sam_id,
            "source_id": 1,
            "title": "AI career planning",
            "source_url": "https://example.com/career-planning",
            "raw_text": "AI will change how people work, learn, and plan career growth.",
        },
    )
    client.post(
        "/raw-items/manual",
        json={
            "person_id": dario_id,
            "source_id": 1,
            "title": "AI learning systems",
            "source_url": "https://example.com/learning-systems",
            "raw_text": "AI will change how people work, learn, and plan career growth.",
        },
    )

    response = client.get(
        "/viewpoints",
        params={"q": "career planning", "person_id": sam_id, "quote_type": "media_summary"},
    )

    assert response.status_code == 200
    cards = response.json()
    assert [card["source_url"] for card in cards] == ["https://example.com/career-planning"]


def test_viewpoints_endpoint_filters_by_signal_kind() -> None:
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]

    client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI career planning",
            "source_url": "https://example.com/career-planning",
            "raw_text": "AI will change how people work, learn, and plan career growth.",
        },
    )

    matching_response = client.get("/viewpoints", params={"signal_kind": "person_viewpoint"})
    empty_response = client.get("/viewpoints", params={"signal_kind": "research_validation"})

    assert matching_response.status_code == 200
    assert [card["signal_kind"] for card in matching_response.json()] == ["person_viewpoint"]
    assert empty_response.status_code == 200
    assert empty_response.json() == []


def test_viewpoints_endpoint_rejects_unknown_quote_type_filter() -> None:
    client = make_test_client()

    response = client.get("/viewpoints", params={"quote_type": "invented"})

    assert response.status_code == 422


def test_viewpoints_endpoint_rejects_unknown_signal_kind_filter() -> None:
    client = make_test_client()

    response = client.get("/viewpoints", params={"signal_kind": "invented"})

    assert response.status_code == 422


def test_review_queue_and_approval() -> None:
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]

    ingest_response = client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI uncertain work summary",
            "source_url": "https://example.com/uncertain",
            "raw_text": "AI work learn growth",
        },
    )
    card = ingest_response.json()["viewpoint_card"]

    review_response = client.post(
        f"/viewpoints/{card['id']}/review",
        json={"review_status": "approved", "review_note": "Useful enough for my AI-ROS product notes."},
    )

    assert review_response.status_code == 200
    reviewed = review_response.json()["viewpoint_card"]
    assert reviewed["review_status"] == "approved"
    assert reviewed["review_note"] == "Useful enough for my AI-ROS product notes."
    assert reviewed["human_reviewed"] is True


def test_idea_review_endpoint_matches_approved_signal_cards() -> None:
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]
    client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI coding agents and learning",
            "source_url": "https://example.com/ai-coding-agents",
            "raw_text": "AI coding agents will change how developers work, learn, and review software.",
        },
    )

    response = client.post(
        "/ideas/review",
        json={"idea": "AI coding agents can help developers learn faster."},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["idea"] == "AI coding agents can help developers learn faster."
    assert body["preliminary_judgment"] in {"partially_supported", "worth_tracking"}
    assert body["matched_signals"]
    assert body["matched_signals"][0]["source_url"] == "https://example.com/ai-coding-agents"
    assert "resonance_reason_zh" in body
    assert "five_dimension_judgment" in body
    assert "career" in body["five_dimension_judgment"]
    assert "knowledge_deposit_value_zh" in body
    assert body["generation_meta"]["provider"] == "local_rules"
    assert body["generation_meta"]["persisted"] is False


def test_idea_review_endpoint_requires_non_empty_idea() -> None:
    client = make_test_client()

    response = client.post("/ideas/review", json={"idea": ""})

    assert response.status_code == 422
