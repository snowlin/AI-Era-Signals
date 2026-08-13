from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )


class Person(TimestampMixin, Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(140), nullable=False, unique=True, index=True)
    organization: Mapped[str] = mapped_column(String(160), nullable=False)
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    role_source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tracking_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    tier: Mapped[str] = mapped_column(String(40), nullable=False)
    primary_track: Mapped[str] = mapped_column(String(80), nullable=False, default="ai_product_strategy")
    learning_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    region: Mapped[str] = mapped_column(String(40), nullable=False, default="global")

    raw_items: Mapped[list["RawItem"]] = relationship(back_populates="person")
    viewpoint_cards: Mapped[list["ViewpointCard"]] = relationship(back_populates="person")


class Source(TimestampMixin, Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_type: Mapped[str] = mapped_column(String(60), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    reliability_note: Mapped[str] = mapped_column(Text, nullable=False, default="")

    raw_items: Mapped[list["RawItem"]] = relationship(back_populates="source")


class RawItem(TimestampMixin, Base):
    __tablename__ = "raw_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), nullable=False)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="new")

    person: Mapped[Person] = relationship(back_populates="raw_items")
    source: Mapped[Source] = relationship(back_populates="raw_items")
    viewpoint_cards: Mapped[list["ViewpointCard"]] = relationship(back_populates="raw_item")


class ViewpointCard(TimestampMixin, Base):
    __tablename__ = "viewpoint_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    raw_item_id: Mapped[int] = mapped_column(ForeignKey("raw_items.id"), nullable=False)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), nullable=False)
    signal_kind: Mapped[str] = mapped_column(String(60), nullable=False, default="person_viewpoint")
    quote_type: Mapped[str] = mapped_column(String(40), nullable=False)
    viewpoint: Mapped[str] = mapped_column(Text, nullable=False)
    summary_zh: Mapped[str] = mapped_column(Text, nullable=False)
    career_implication_zh: Mapped[str] = mapped_column(Text, nullable=False)
    growth_implication_zh: Mapped[str] = mapped_column(Text, nullable=False)
    product_implication_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")
    technical_implication_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")
    startup_implication_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")
    resonance_reason_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")
    five_dimension_judgment: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    next_actions: Mapped[list[dict[str, str]]] = mapped_column(JSON, nullable=False, default=list)
    knowledge_deposit_value: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    essence_analysis: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    pattern_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    decision_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reusable_principle: Mapped[str] = mapped_column(Text, nullable=False, default="")
    knowledge_export_status: Mapped[str] = mapped_column(String(40), nullable=False, default="not_exported")
    generation_meta: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    career_relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    growth_relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    review_status: Mapped[str] = mapped_column(String(40), nullable=False, default="pending")
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    human_reviewed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    raw_item: Mapped[RawItem] = relationship(back_populates="viewpoint_cards")
    person: Mapped[Person] = relationship(back_populates="viewpoint_cards")
    saved_by_users: Mapped[list["UserSavedCard"]] = relationship(back_populates="viewpoint_card")

    @property
    def source_title(self) -> str:
        return self.raw_item.title if self.raw_item else ""

    @property
    def source_published_at(self) -> datetime | None:
        return self.raw_item.published_at if self.raw_item else None

    @property
    def source_type(self) -> str:
        if not self.raw_item or not self.raw_item.source:
            return "unknown"
        return self.raw_item.source.source_type


class Plan(TimestampMixin, Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(60), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    monthly_ai_quota: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    monthly_idea_review_quota: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    max_saved_cards: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    can_use_byok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_export_report: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    users: Mapped[list["User"]] = relationship(back_populates="plan_rel")


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    plan: Mapped[str] = mapped_column(String(40), nullable=False, default="free")
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    custom_api_key: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    account_status: Mapped[str] = mapped_column(String(40), nullable=False, default="active")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    plan_rel: Mapped[Plan | None] = relationship(back_populates="users")
    usage_events: Mapped[list["UsageEvent"]] = relationship(back_populates="user")
    saved_cards: Mapped[list["UserSavedCard"]] = relationship(back_populates="user")
    review_actions: Mapped[list["ReviewAction"]] = relationship(back_populates="user")
    auth_tokens: Mapped[list["EmailAuthToken"]] = relationship(back_populates="user")


class EmailAuthToken(TimestampMixin, Base):
    __tablename__ = "email_auth_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="auth_tokens")


class UsageEvent(TimestampMixin, Base):
    __tablename__ = "usage_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    client_ip: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    feature: Mapped[str] = mapped_column(String(80), nullable=False)
    model_provider: Mapped[str] = mapped_column(String(80), nullable=False, default="ollama")
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    user: Mapped[User | None] = relationship(back_populates="usage_events")


class UserSavedCard(TimestampMixin, Base):
    __tablename__ = "user_saved_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    viewpoint_card_id: Mapped[int] = mapped_column(ForeignKey("viewpoint_cards.id"), nullable=False, index=True)
    user_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    library_category: Mapped[str] = mapped_column(String(80), nullable=False, default="reading_inbox")
    personal_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    resonance_reason_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")

    user: Mapped[User] = relationship(back_populates="saved_cards")
    viewpoint_card: Mapped[ViewpointCard] = relationship(back_populates="saved_by_users")


class ReviewAction(TimestampMixin, Base):
    __tablename__ = "review_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    viewpoint_card_id: Mapped[int] = mapped_column(ForeignKey("viewpoint_cards.id"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")

    user: Mapped[User] = relationship(back_populates="review_actions")
