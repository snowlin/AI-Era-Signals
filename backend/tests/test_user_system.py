from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import User
from app.services.user_service import (
    authenticate_user,
    create_session_token,
    decode_session_token,
    get_user_quota_status,
    record_usage_event,
    register_user,
    seed_default_plans,
)


@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=engine)
    yield


client = TestClient(app)


def test_user_registration_and_authentication() -> None:
    db = SessionLocal()
    try:
        seed_default_plans(db)
        user, token = register_user(db, "test@example.com", "secret123", "Test User")

        assert user.email == "test@example.com"
        assert user.plan == "free"
        assert token is not None

        # Test duplicate registration
        with pytest.raises(ValueError, match="该邮箱已被注册"):
            register_user(db, "test@example.com", "anotherpass")

        # Test authentication success
        auth_user, auth_token = authenticate_user(db, "test@example.com", "secret123")
        assert auth_user.id == user.id
        assert auth_token is not None

        # Test authentication failure
        with pytest.raises(ValueError, match="邮箱或密码错误"):
            authenticate_user(db, "test@example.com", "wrongpass")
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
    db = SessionLocal()
    try:
        seed_default_plans(db)
        user, _ = register_user(db, "quota@example.com", "password123")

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


def test_user_http_endpoints() -> None:
    # Test Registration Endpoint
    reg_resp = client.post(
        "/auth/register",
        json={"email": "api_user@example.com", "password": "mypassword123", "display_name": "API User"},
    )
    assert reg_resp.status_code == 200
    data = reg_resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "api_user@example.com"
    assert data["user"]["plan"] == "free"

    token = data["access_token"]

    # Test Login Endpoint
    login_resp = client.post(
        "/auth/login",
        json={"email": "api_user@example.com", "password": "mypassword123"},
    )
    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()

    # Test Get Me Endpoint
    me_resp = client.get(f"/user/me?token={token}")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "api_user@example.com"

    # Test Get Quota Endpoint
    quota_resp = client.get(f"/user/quota?token={token}")
    assert quota_resp.status_code == 200
    quota_data = quota_resp.json()
    assert quota_data["plan_name"] == "free"
    assert quota_data["monthly_ai_quota"] == 10

    # Test Update Custom Key Endpoint
    key_resp = client.put(f"/user/custom-key?token={token}", json={"custom_api_key": "sk-my-deepseek-key"})
    assert key_resp.status_code == 200
    assert key_resp.json()["custom_api_key_set"] is True
