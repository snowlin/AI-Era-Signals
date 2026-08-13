import base64
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
import secrets
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import EmailAuthToken, Plan, UsageEvent, User


SECRET_KEY = os.getenv("BACKEND_SECRET_KEY", "ai-era-signals-secret-key-2026")
SALT = b"ai_era_signals_salt_2026"
AI_QUOTA_FEATURES = ("ai_regenerate", "idea_review")
EMAIL_VERIFICATION_PURPOSE = "email_verification"
PASSWORD_RESET_PURPOSE = "password_reset"


def hash_password(password: str) -> str:
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), SALT, 100000)
    return key.hex()


def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed


def hash_auth_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _configured_admin_emails() -> set[str]:
    return {
        email.strip().lower()
        for email in settings.admin_emails.split(",")
        if email.strip()
    }


def _sync_admin_flag(user: User) -> None:
    if user.email.lower().strip() in _configured_admin_emails():
        user.is_admin = True


def create_session_token(user_id: int, email: str, plan: str, expires_in_days: int = 7) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "plan": plan,
        "exp": (datetime.now(UTC) + timedelta(days=expires_in_days)).timestamp(),
    }
    payload_json = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(payload_json).decode("utf-8")
    signature = hashlib.sha256(f"{encoded_payload}.{SECRET_KEY}".encode("utf-8")).hexdigest()
    return f"{encoded_payload}.{signature}"


def decode_session_token(token: str) -> dict[str, Any] | None:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        encoded_payload, signature = parts
        expected_sig = hashlib.sha256(f"{encoded_payload}.{SECRET_KEY}".encode("utf-8")).hexdigest()
        if signature != expected_sig:
            return None
        payload_bytes = base64.urlsafe_b64decode(encoded_payload.encode("utf-8"))
        payload = json.loads(payload_bytes.decode("utf-8"))
        if payload.get("exp", 0) < datetime.now(UTC).timestamp():
            return None
        return payload
    except Exception:
        return None


@dataclass(frozen=True)
class QuotaStatus:
    plan_name: str
    monthly_ai_quota: int
    used_ai_quota: int
    remaining_ai_quota: int
    can_use_byok: bool
    is_exceeded: bool


def seed_default_plans(db: Session) -> None:
    existing_free = db.scalar(select(Plan).where(Plan.name == "free"))
    if existing_free is None:
        db.add(
            Plan(
                name="free",
                display_name="免费体验版",
                monthly_ai_quota=10,
                monthly_idea_review_quota=5,
                max_saved_cards=10,
                can_use_byok=False,
                can_export_report=False,
            )
        )
    existing_pro = db.scalar(select(Plan).where(Plan.name == "pro"))
    if existing_pro is None:
        db.add(
            Plan(
                name="pro",
                display_name="早鸟 Pro",
                monthly_ai_quota=100,
                monthly_idea_review_quota=50,
                max_saved_cards=500,
                can_use_byok=True,
                can_export_report=True,
            )
        )
    db.commit()


def register_user(db: Session, email: str, password: str, display_name: str = "") -> tuple[User, str]:
    normalized_email = email.lower().strip()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ValueError("该邮箱已被注册")

    free_plan = db.scalar(select(Plan).where(Plan.name == "free"))
    if free_plan is None:
        seed_default_plans(db)
        free_plan = db.scalar(select(Plan).where(Plan.name == "free"))

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        display_name=display_name or normalized_email.split("@")[0],
        plan="free",
        plan_id=free_plan.id if free_plan else None,
        is_admin=normalized_email in _configured_admin_emails(),
        email_verified=True,
        account_status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_session_token(user.id, user.email, user.plan)
    return user, token


def register_pending_user(db: Session, email: str, password: str, display_name: str = "") -> tuple[User, str]:
    normalized_email = email.lower().strip()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ValueError("该邮箱已被注册")

    free_plan = db.scalar(select(Plan).where(Plan.name == "free"))
    if free_plan is None:
        seed_default_plans(db)
        free_plan = db.scalar(select(Plan).where(Plan.name == "free"))

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        display_name=display_name or normalized_email.split("@")[0],
        plan="free",
        plan_id=free_plan.id if free_plan else None,
        is_admin=normalized_email in _configured_admin_emails(),
        email_verified=False,
        account_status="pending_verification",
    )
    db.add(user)
    db.flush()
    verification_token = create_email_auth_token(db, user, EMAIL_VERIFICATION_PURPOSE, expires_in_minutes=60 * 24)
    db.commit()
    db.refresh(user)
    return user, verification_token


def authenticate_user(db: Session, email: str, password: str) -> tuple[User, str]:
    normalized_email = email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(password, user.password_hash):
        raise ValueError("邮箱或密码错误")
    if not user.email_verified or user.account_status != "active":
        raise ValueError("请先验证邮箱后再登录")

    _sync_admin_flag(user)
    user.last_login_at = datetime.now(UTC)
    db.commit()
    db.refresh(user)

    token = create_session_token(user.id, user.email, user.plan)
    return user, token


def create_email_auth_token(
    db: Session,
    user: User,
    purpose: str,
    *,
    expires_in_minutes: int,
) -> str:
    now = datetime.now(UTC)
    existing_tokens = db.scalars(
        select(EmailAuthToken).where(
            EmailAuthToken.user_id == user.id,
            EmailAuthToken.purpose == purpose,
            EmailAuthToken.used_at.is_(None),
        )
    ).all()
    for existing in existing_tokens:
        existing.used_at = now

    token = secrets.token_urlsafe(32)
    db.add(
        EmailAuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_auth_token(token),
            expires_at=now + timedelta(minutes=expires_in_minutes),
        )
    )
    return token


def verify_email_token(db: Session, token: str) -> User:
    auth_token = _get_valid_email_auth_token(db, token, EMAIL_VERIFICATION_PURPOSE)
    user = auth_token.user
    user.email_verified = True
    user.account_status = "active"
    auth_token.used_at = datetime.now(UTC)
    _sync_admin_flag(user)
    db.commit()
    db.refresh(user)
    return user


def request_password_reset(db: Session, email: str) -> str | None:
    normalized_email = email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not user.email_verified or user.account_status != "active":
        return None
    token = create_email_auth_token(db, user, PASSWORD_RESET_PURPOSE, expires_in_minutes=30)
    db.commit()
    return token


def request_email_verification_resend(db: Session, user: User) -> str | None:
    if user.email_verified and user.account_status == "active":
        return None
    token = create_email_auth_token(db, user, EMAIL_VERIFICATION_PURPOSE, expires_in_minutes=60 * 24)
    db.commit()
    return token


def reset_password_with_token(db: Session, token: str, new_password: str) -> User:
    if len(new_password) < 6:
        raise ValueError("密码长度不能少于 6 位")
    auth_token = _get_valid_email_auth_token(db, token, PASSWORD_RESET_PURPOSE)
    user = auth_token.user
    user.password_hash = hash_password(new_password)
    auth_token.used_at = datetime.now(UTC)
    db.commit()
    db.refresh(user)
    return user


def _get_valid_email_auth_token(db: Session, token: str, purpose: str) -> EmailAuthToken:
    auth_token = db.scalar(
        select(EmailAuthToken).where(
            EmailAuthToken.token_hash == hash_auth_token(token),
            EmailAuthToken.purpose == purpose,
            EmailAuthToken.used_at.is_(None),
        )
    )
    if auth_token is None or _is_expired(auth_token.expires_at):
        raise ValueError("重置链接无效或已过期" if purpose == PASSWORD_RESET_PURPOSE else "验证链接无效或已过期")
    return auth_token


def _is_expired(expires_at: datetime) -> bool:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at < datetime.now(UTC)


def record_usage_event(
    db: Session,
    *,
    user_id: int | None = None,
    client_ip: str = "127.0.0.1",
    feature: str = "ai_regenerate",
    model_provider: str = "ollama",
    estimated_cost: float = 0.0,
) -> UsageEvent:
    event = UsageEvent(
        user_id=user_id,
        client_ip=client_ip,
        feature=feature,
        model_provider=model_provider,
        estimated_cost=estimated_cost,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_user_quota_status(db: Session, user: User) -> QuotaStatus:
    _sync_admin_flag(user)

    now = datetime.now(UTC)
    period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    all_user_events = db.scalars(
        select(UsageEvent).where(
            UsageEvent.user_id == user.id,
            UsageEvent.feature.in_(AI_QUOTA_FEATURES),
            UsageEvent.created_at >= period_start,
        )
    ).all()
    used_count = len(all_user_events)

    if user.is_admin:
        return QuotaStatus(
            plan_name="admin",
            monthly_ai_quota=999999,
            used_ai_quota=used_count,
            remaining_ai_quota=999999,
            can_use_byok=True,
            is_exceeded=False,
        )

    plan_name = user.plan
    plan = db.scalar(select(Plan).where(Plan.name == plan_name)) or user.plan_rel
    monthly_limit = plan.monthly_ai_quota if plan else 10
    has_personal_key = bool(user.custom_api_key.strip())
    can_byok = has_personal_key or (plan.can_use_byok if plan else False)

    remaining = max(0, monthly_limit - used_count)
    is_exceeded = used_count >= monthly_limit and not has_personal_key

    return QuotaStatus(
        plan_name=plan_name,
        monthly_ai_quota=monthly_limit,
        used_ai_quota=used_count,
        remaining_ai_quota=remaining,
        can_use_byok=can_byok,
        is_exceeded=is_exceeded,
    )
