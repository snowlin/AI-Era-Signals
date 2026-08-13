from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.config import settings
from app.models import ReviewAction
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


def register_and_verify(
    client: TestClient,
    *,
    email: str,
    password: str = "password123",
    display_name: str = "Test User",
) -> dict[str, object]:
    register_response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "display_name": display_name},
    )
    assert register_response.status_code == 200
    verification_token = register_response.json()["dev_verification_token"]
    verify_response = client.post("/auth/verify-email", json={"token": verification_token})
    assert verify_response.status_code == 200
    return verify_response.json()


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
    assert people[0]["primary_track"] == "ai_product_strategy"
    assert "product_judgment" in people[0]["learning_tags"]
    assert people[0]["region"] == "global"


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
    assert viewpoints[0]["product_implication_zh"] == ""
    assert viewpoints[0]["technical_implication_zh"] == ""
    assert viewpoints[0]["startup_implication_zh"] == ""
    assert viewpoints[0]["resonance_reason_zh"] == ""
    assert viewpoints[0]["five_dimension_judgment"] == {}
    assert viewpoints[0]["next_actions"] == []
    assert viewpoints[0]["knowledge_deposit_value"] == {}
    assert viewpoints[0]["essence_analysis"] == {}
    assert viewpoints[0]["pattern_tags"] == []
    assert viewpoints[0]["decision_notes"] == ""
    assert viewpoints[0]["reusable_principle"] == ""
    assert viewpoints[0]["generation_meta"]["thought"]["provider"] == "none"
    assert viewpoints[0]["knowledge_export_status"] == "needs_review"

    review_response = client.get("/review-queue")
    assert review_response.status_code == 401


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


def test_review_queue_requires_login_and_returns_candidate_cards_for_user(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "review-reader@example.com")
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]
    token = register_and_verify(client, email="review-reader@example.com", display_name="Review Reader")["access_token"]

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
    # Mark card as approved by admin so it enters user candidate inbox
    client.post(
        f"/viewpoints/{card['id']}/review",
        params={"token": token},
        json={"review_status": "approved", "review_note": "Admin approved"},
    )

    guest_response = client.get("/review-queue")
    user_response = client.get("/review-queue", params={"token": token})

    assert guest_response.status_code == 401
    assert user_response.status_code == 200
    assert [item["id"] for item in user_response.json()] == [card["id"]]


def test_review_action_requires_login_and_does_not_allow_global_delete() -> None:
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]
    token = register_and_verify(client, email="delete-denied@example.com", display_name="Delete Denied")["access_token"]

    ingest_response = client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI uncertain work summary",
            "source_url": "https://example.com/delete-denied",
            "raw_text": "AI work learn growth",
        },
    )
    card_id = ingest_response.json()["viewpoint_card"]["id"]

    guest_response = client.post(
        f"/viewpoints/{card_id}/review",
        json={"review_status": "approved", "review_note": "Should not work without login."},
    )
    approve_response = client.post(
        f"/viewpoints/{card_id}/review",
        params={"token": token},
        json={"review_status": "approved", "review_note": "Ordinary users cannot approve global cards."},
    )
    delete_response = client.post(
        f"/viewpoints/{card_id}/review",
        params={"token": token},
        json={"review_status": "deleted", "review_note": "Ordinary users cannot delete global cards."},
    )

    assert guest_response.status_code == 401
    assert approve_response.status_code == 403
    assert delete_response.status_code == 403


def test_admin_review_queue_and_review_action_require_admin(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "admin-review@example.com")
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]
    user_token = register_and_verify(client, email="ordinary-review@example.com", display_name="Ordinary")["access_token"]
    admin_body = register_and_verify(client, email="admin-review@example.com", display_name="Admin")
    admin_token = admin_body["access_token"]

    ingest_response = client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI uncertain admin review",
            "source_url": "https://example.com/admin-review",
            "raw_text": "AI work learn growth",
        },
    )
    card_id = ingest_response.json()["viewpoint_card"]["id"]

    guest_queue = client.get("/admin/review-queue")
    user_queue = client.get("/admin/review-queue", params={"token": user_token})
    admin_queue = client.get("/admin/review-queue", params={"token": admin_token, "review_status": "pending"})
    ordinary_approve = client.post(
        f"/viewpoints/{card_id}/review",
        params={"token": user_token},
        json={"review_status": "approved", "review_note": "ordinary users cannot publish"},
    )
    admin_approve = client.post(
        f"/viewpoints/{card_id}/review",
        params={"token": admin_token},
        json={"review_status": "approved", "review_note": "source checked"},
    )
    approved_viewpoints = client.get("/viewpoints")

    assert admin_body["user"]["is_admin"] is True
    assert guest_queue.status_code == 401
    assert user_queue.status_code == 403
    assert admin_queue.status_code == 200
    assert [card["id"] for card in admin_queue.json()] == [card_id]
    assert ordinary_approve.status_code == 403
    assert admin_approve.status_code == 200
    assert admin_approve.json()["viewpoint_card"]["review_status"] == "approved"
    assert approved_viewpoints.status_code == 200
    assert [card["id"] for card in approved_viewpoints.json()] == [card_id]


def test_admin_overview_and_users_require_admin_and_hide_sensitive_fields(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "admin-users@example.com")
    client = make_test_client()
    user_body = register_and_verify(client, email="regular-users@example.com", display_name="Regular")
    admin_body = register_and_verify(client, email="admin-users@example.com", display_name="Admin")
    user_token = user_body["access_token"]
    admin_token = admin_body["access_token"]

    denied_response = client.get("/admin/users", params={"token": user_token})
    overview_response = client.get("/admin/overview", params={"token": admin_token})
    users_response = client.get("/admin/users", params={"token": admin_token})
    detail_response = client.get(f"/admin/users/{user_body['user']['id']}", params={"token": admin_token})

    assert denied_response.status_code == 403
    assert overview_response.status_code == 200
    assert overview_response.json()["total_users"] == 2
    assert "pending_review_cards" in overview_response.json()
    assert users_response.status_code == 200
    assert len(users_response.json()) == 2
    assert "password_hash" not in users_response.text
    assert "custom_api_key_set" in users_response.text
    assert "sk-" not in users_response.text
    assert detail_response.status_code == 200
    assert detail_response.json()["email"] == "regular-users@example.com"
    assert detail_response.json()["email_verified"] is True
    assert detail_response.json()["account_status"] == "active"
    assert "password_hash" not in detail_response.text


def test_admin_account_assistance_sends_verification_and_reset_emails(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "admin-assist@example.com")
    client = make_test_client()
    ordinary_body = register_and_verify(client, email="ordinary-assist@example.com", display_name="Ordinary")
    admin_body = register_and_verify(client, email="admin-assist@example.com", display_name="Admin")
    ordinary_token = ordinary_body["access_token"]
    admin_token = admin_body["access_token"]

    pending_response = client.post(
        "/auth/register",
        json={
            "email": "pending-assist@example.com",
            "password": "password123",
            "display_name": "Pending Assist",
        },
    )
    assert pending_response.status_code == 200
    pending_user = next(
        item
        for item in client.get("/admin/users", params={"token": admin_token}).json()
        if item["email"] == "pending-assist@example.com"
    )
    assert pending_user["email_verified"] is False
    assert pending_user["account_status"] == "pending_verification"

    denied_response = client.post(
        f"/admin/users/{pending_user['id']}/resend-verification-email",
        params={"token": ordinary_token},
    )
    resend_response = client.post(
        f"/admin/users/{pending_user['id']}/resend-verification-email",
        params={"token": admin_token},
    )

    assert denied_response.status_code == 403
    assert resend_response.status_code == 200
    assert resend_response.json()["email"] == "pending-assist@example.com"
    assert resend_response.json()["dev_verification_token"]
    verify_response = client.post(
        "/auth/verify-email",
        json={"token": resend_response.json()["dev_verification_token"]},
    )
    assert verify_response.status_code == 200

    reset_response = client.post(
        f"/admin/users/{ordinary_body['user']['id']}/password-reset-email",
        params={"token": admin_token},
    )
    assert reset_response.status_code == 200
    assert reset_response.json()["email"] == "ordinary-assist@example.com"
    assert reset_response.json()["dev_reset_token"]
    confirm_response = client.post(
        "/auth/password-reset/confirm",
        json={"token": reset_response.json()["dev_reset_token"], "new_password": "newpass123"},
    )
    login_response = client.post(
        "/auth/login",
        json={"email": "ordinary-assist@example.com", "password": "newpass123"},
    )

    assert confirm_response.status_code == 200
    assert login_response.status_code == 200


def test_batch_auto_review_endpoint_requires_admin_and_processes_pending_cards(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "admin-batch@example.com")
    client = make_test_client()
    user_body = register_and_verify(client, email="regular-batch@example.com", display_name="Regular")
    admin_body = register_and_verify(client, email="admin-batch@example.com", display_name="Admin")
    user_token = user_body["access_token"]
    admin_token = admin_body["access_token"]

    denied_response = client.post("/admin/batch-auto-review", params={"token": user_token})
    assert denied_response.status_code == 403

    allowed_response = client.post("/admin/batch-auto-review", params={"token": admin_token}, json={"limit": 50})
    assert allowed_response.status_code == 200
    res_data = allowed_response.json()
    assert "processed" in res_data
    assert "auto_approved" in res_data
    assert "auto_rejected" in res_data
    assert "requires_human" in res_data
    assert "message" in res_data


def test_user_can_save_candidate_card_to_personal_knowledge_library(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "library-owner@example.com")
    client = make_test_client()
    person_id = client.get("/people").json()[0]["id"]
    first_user = register_and_verify(client, email="library-owner@example.com", display_name="Library Owner")
    second_user = register_and_verify(client, email="other-reader@example.com", display_name="Other Reader")

    ingest_response = client.post(
        "/raw-items/manual",
        json={
            "person_id": person_id,
            "source_id": 1,
            "title": "AI product strategy signal",
            "source_url": "https://example.com/personal-library",
            "raw_text": "AI work learn growth",
        },
    )
    card_id = ingest_response.json()["viewpoint_card"]["id"]
    client.post(
        f"/viewpoints/{card_id}/review",
        params={"token": first_user["access_token"]},
        json={"review_status": "approved", "review_note": "Approved for user candidate test"},
    )
    first_inbox_before = client.get("/review-queue", params={"token": first_user["access_token"]})

    save_response = client.post(
        "/user/saved-cards",
        params={"token": first_user["access_token"]},
        json={
            "viewpoint_card_id": card_id,
            "library_category": "product_hypothesis",
            "personal_tags": ["agent_workflow", "career_growth"],
            "resonance_reason_zh": "这条信号适合作为我自己的产品判断素材。",
            "user_note": "先放进产品假设库，后续结合自己的项目复盘。",
        },
    )
    first_inbox_after = client.get("/review-queue", params={"token": first_user["access_token"]})
    second_inbox_after = client.get("/review-queue", params={"token": second_user["access_token"]})
    first_library = client.get("/user/saved-cards", params={"token": first_user["access_token"]})
    second_library = client.get("/user/saved-cards", params={"token": second_user["access_token"]})

    assert first_inbox_before.status_code == 200
    assert [item["id"] for item in first_inbox_before.json()] == [card_id]
    assert save_response.status_code == 200
    saved = save_response.json()["saved_card"]
    assert saved["viewpoint_card_id"] == card_id
    assert saved["library_category"] == "product_hypothesis"
    assert saved["personal_tags"] == ["agent_workflow", "career_growth"]
    assert saved["resonance_reason_zh"] == "这条信号适合作为我自己的产品判断素材。"
    assert first_library.status_code == 200
    assert [item["id"] for item in first_library.json()] == [card_id]
    assert second_library.status_code == 200
    assert second_library.json() == []
    assert first_inbox_after.status_code == 200
    assert first_inbox_after.json() == []
    assert second_inbox_after.status_code == 200
    assert [item["id"] for item in second_inbox_after.json()] == [card_id]


def test_idea_review_endpoint_matches_approved_signal_cards() -> None:
    client = make_test_client()
    token = register_and_verify(
        client,
        email="idea_user@example.com",
        password="secret123",
        display_name="Idea User",
    )["access_token"]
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
        params={"token": token},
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


def test_idea_review_endpoint_requires_login_token() -> None:
    client = make_test_client()

    response = client.post(
        "/ideas/review",
        json={"idea": "AI coding agents can help developers learn faster."},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "未认证或登录过期"


def test_idea_review_endpoint_requires_non_empty_idea() -> None:
    client = make_test_client()
    token = register_and_verify(
        client,
        email="empty_idea_user@example.com",
        password="secret123",
        display_name="Idea User",
    )["access_token"]

    response = client.post("/ideas/review", params={"token": token}, json={"idea": ""})

    assert response.status_code == 422
