from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models import User
from app.services.user_service import (
    authenticate_user,
    create_session_token,
    decode_session_token,
    get_user_quota_status,
    register_pending_user,
    record_usage_event,
    register_user,
    request_password_reset,
    reset_password_with_token,
    seed_default_plans,
    verify_email_token,
)

from sqlalchemy.pool import StaticPool

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            seed_default_plans(db)
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_user_registration_and_authentication() -> None:
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        user, token = register_user(db, "reg_auth@example.com", "secret123", "Test User")

        assert user.email == "reg_auth@example.com"
        assert user.plan == "free"
        assert token is not None

        # Test duplicate registration
        with pytest.raises(ValueError, match="该邮箱已被注册"):
            register_user(db, "reg_auth@example.com", "anotherpass")

        # Test authentication success
        auth_user, auth_token = authenticate_user(db, "reg_auth@example.com", "secret123")
        assert auth_user.id == user.id
        assert auth_token is not None

        # Test authentication failure
        with pytest.raises(ValueError, match="邮箱或密码错误"):
            authenticate_user(db, "reg_auth@example.com", "wrongpass")
    finally:
        db.close()


def test_email_verification_required_before_pending_user_can_login() -> None:
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        user, verification_token = register_pending_user(db, "pending@example.com", "secret123", "Pending User")

        assert user.email_verified is False
        assert user.account_status == "pending_verification"
        assert verification_token

        with pytest.raises(ValueError, match="请先验证邮箱"):
            authenticate_user(db, "pending@example.com", "secret123")

        verified_user = verify_email_token(db, verification_token)
        assert verified_user.email_verified is True
        assert verified_user.account_status == "active"

        auth_user, auth_token = authenticate_user(db, "pending@example.com", "secret123")
        assert auth_user.id == user.id
        assert auth_token is not None
    finally:
        db.close()


def test_password_reset_uses_one_time_token_for_verified_user() -> None:
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        user, _ = register_user(db, "reset@example.com", "oldpass123", "Reset User")
        assert user.email_verified is True

        reset_token = request_password_reset(db, "reset@example.com")
        assert reset_token is not None

        reset_user = reset_password_with_token(db, reset_token, "newpass123")
        assert reset_user.id == user.id

        with pytest.raises(ValueError, match="重置链接无效或已过期"):
            reset_password_with_token(db, reset_token, "anotherpass123")

        with pytest.raises(ValueError, match="邮箱或密码错误"):
            authenticate_user(db, "reset@example.com", "oldpass123")

        auth_user, auth_token = authenticate_user(db, "reset@example.com", "newpass123")
        assert auth_user.id == user.id
        assert auth_token is not None
    finally:
        db.close()


def test_admin_email_registration_and_login_activity(monkeypatch) -> None:
    monkeypatch.setattr(settings, "admin_emails", "admin@example.com, owner@example.com")
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        admin_user, token = register_user(db, "ADMIN@example.com", "secret123", "Admin User")
        regular_user, _ = register_user(db, "regular@example.com", "secret123", "Regular User")

        assert admin_user.is_admin is True
        assert regular_user.is_admin is False
        assert admin_user.last_login_at is None
        assert token is not None

        auth_user, auth_token = authenticate_user(db, "admin@example.com", "secret123")

        assert auth_user.id == admin_user.id
        assert auth_user.is_admin is True
        assert auth_user.last_login_at is not None
        assert auth_token is not None
    finally:
        db.close()


def test_session_token_decoding() -> None:
    token = create_session_token(42, "user@domain.com", "pro")
    decoded = decode_session_token(token)

    assert decoded is not None
    assert decoded["user_id"] == 42
    assert decoded["email"] == "user@domain.com"
    assert decoded["plan"] == "pro"

    # Invalid token returns None
    assert decode_session_token("invalid.token.str") is None


def test_usage_event_and_quota_tracking() -> None:
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        user, _ = register_user(db, "usage_quota@example.com", "password123")

        status_initial = get_user_quota_status(db, user)
        assert status_initial.plan_name == "free"
        assert status_initial.monthly_ai_quota == 10
        assert status_initial.used_ai_quota == 0
        assert status_initial.is_exceeded is False

        # Record 10 usage events
        for _ in range(10):
            record_usage_event(db, user_id=user.id, feature="ai_regenerate")

        status_after = get_user_quota_status(db, user)
        assert status_after.used_ai_quota == 10
        assert status_after.remaining_ai_quota == 0
        assert status_after.is_exceeded is True
    finally:
        db.close()


def test_ai_quota_counts_idea_review_and_regenerate_together() -> None:
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        user, _ = register_user(db, "shared_quota@example.com", "password123")

        for _ in range(6):
            record_usage_event(db, user_id=user.id, feature="idea_review")
        for _ in range(4):
            record_usage_event(db, user_id=user.id, feature="ai_regenerate")

        status = get_user_quota_status(db, user)
        assert status.used_ai_quota == 10
        assert status.remaining_ai_quota == 0
        assert status.is_exceeded is True
    finally:
        db.close()


def test_user_http_endpoints() -> None:
    # Test Registration Endpoint
    reg_resp = client.post(
        "/auth/register",
        json={"email": "api_endpoint@example.com", "password": "mypassword123", "display_name": "API User"},
    )
    assert reg_resp.status_code == 200
    data = reg_resp.json()
    assert data["email"] == "api_endpoint@example.com"
    assert data["dev_verification_token"]

    early_login_resp = client.post(
        "/auth/login",
        json={"email": "api_endpoint@example.com", "password": "mypassword123"},
    )
    assert early_login_resp.status_code == 401

    verify_resp = client.post(
        "/auth/verify-email",
        json={"token": data["dev_verification_token"]},
    )
    assert verify_resp.status_code == 200
    token = verify_resp.json()["access_token"]
    assert verify_resp.json()["user"]["email"] == "api_endpoint@example.com"
    assert verify_resp.json()["user"]["email_verified"] is True
    assert verify_resp.json()["user"]["account_status"] == "active"

    # Test Get Me Endpoint
    me_resp = client.get(f"/user/me?token={token}")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "api_endpoint@example.com"

    # Test Get Quota Endpoint
    quota_resp = client.get(f"/user/quota?token={token}")
    assert quota_resp.status_code == 200
    quota_data = quota_resp.json()
    assert quota_data["plan_name"] == "free"
    assert quota_data["monthly_ai_quota"] == 10
    assert quota_data["is_exceeded"] is False

    reset_req_resp = client.post(
        "/auth/password-reset/request",
        json={"email": "api_endpoint@example.com"},
    )
    assert reset_req_resp.status_code == 200
    reset_token = reset_req_resp.json()["dev_reset_token"]
    assert reset_token

    reset_confirm_resp = client.post(
        "/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "newpassword123"},
    )
    assert reset_confirm_resp.status_code == 200

    new_login_resp = client.post(
        "/auth/login",
        json={"email": "api_endpoint@example.com", "password": "newpassword123"},
    )
    assert new_login_resp.status_code == 200
    assert "access_token" in new_login_resp.json()

    # Test Update Custom Key Endpoint
    key_resp = client.put(f"/user/custom-key?token={token}", json={"custom_api_key": "sk-my-deepseek-key"})
    assert key_resp.status_code == 200
    assert key_resp.json()["custom_api_key_set"] is True


def test_quota_exceeded_and_byok_exemption() -> None:
    db = TestingSessionLocal()
    try:
        seed_default_plans(db)
        user, token = register_user(db, "overquota_byok@example.com", "pass12345")

        for _ in range(10):
            record_usage_event(db, user_id=user.id, feature="ai_regenerate")
        db.commit()

        status = get_user_quota_status(db, user)
        assert status.is_exceeded is True

        user.custom_api_key = "sk-custom-byok-key"
        db.commit()

        byok_status = get_user_quota_status(db, user)
        assert byok_status.plan_name == "free"
        assert byok_status.can_use_byok is True
        assert byok_status.is_exceeded is False
    finally:
        db.close()
