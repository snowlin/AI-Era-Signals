import base64
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Plan, UsageEvent, User


SECRET_KEY = os.getenv("BACKEND_SECRET_KEY", "ai-era-signals-secret-key-2026")
SALT = b"ai_era_signals_salt_2026"


def hash_password(password: str) -> str:
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), SALT, 100000)
    return key.hex()


def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed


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
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_session_token(user.id, user.email, user.plan)
    return user, token


def authenticate_user(db: Session, email: str, password: str) -> tuple[User, str]:
    normalized_email = email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(password, user.password_hash):
        raise ValueError("邮箱或密码错误")

    token = create_session_token(user.id, user.email, user.plan)
    return user, token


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
    plan_name = user.plan
    plan = user.plan_rel or db.scalar(select(Plan).where(Plan.name == plan_name))
    monthly_limit = plan.monthly_ai_quota if plan else 10
    can_byok = plan.can_use_byok if plan else False

    # Count usage in current calendar month
    now = datetime.now(UTC)
    first_day_of_month = datetime(now.year, now.month, 1, tzinfo=UTC)

    events_count = db.scalars(
        select(UsageEvent).where(
            UsageEvent.user_id == user.id,
            UsageEvent.feature == "ai_regenerate",
            UsageEvent.created_at >= first_day_of_month,
        )
    ).all()
    used_count = len(events_count)
    remaining = max(0, monthly_limit - used_count)
    is_exceeded = used_count >= monthly_limit and not (can_byok and bool(user.custom_api_key))

    return QuotaStatus(
        plan_name=plan_name,
        monthly_ai_quota=monthly_limit,
        used_ai_quota=used_count,
        remaining_ai_quota=remaining,
        can_use_byok=can_byok,
        is_exceeded=is_exceeded,
    )
