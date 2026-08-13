from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class PersonResponse(BaseModel):
    id: int
    name: str
    slug: str
    organization: str
    role_title: str
    role_source_url: str
    last_verified_at: datetime
    tracking_keywords: list[str]
    tier: str
    primary_track: str
    learning_tags: list[str]
    region: str

    model_config = ConfigDict(from_attributes=True)


class ManualRawItemCreate(BaseModel):
    person_id: int
    source_id: int
    title: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    raw_text: str = Field(min_length=1)
    published_at: datetime | None = None


class ViewpointCardResponse(BaseModel):
    id: int
    raw_item_id: int
    person_id: int
    created_at: datetime
    source_title: str
    source_type: str
    source_published_at: datetime | None
    signal_kind: str
    quote_type: str
    viewpoint: str
    summary_zh: str
    career_implication_zh: str
    growth_implication_zh: str
    product_implication_zh: str
    technical_implication_zh: str
    startup_implication_zh: str
    resonance_reason_zh: str
    five_dimension_judgment: dict[str, object]
    next_actions: list[dict[str, str]]
    knowledge_deposit_value: dict[str, object]
    essence_analysis: dict[str, object]
    pattern_tags: list[str]
    decision_notes: str
    reusable_principle: str
    knowledge_export_status: str
    generation_meta: dict[str, object]
    career_relevance_score: float
    growth_relevance_score: float
    confidence_score: float
    evidence_excerpt: str
    source_url: str
    review_status: str
    review_note: str
    human_reviewed: bool

    model_config = ConfigDict(from_attributes=True)


class RawItemResponse(BaseModel):
    id: int
    source_id: int
    person_id: int
    title: str
    source_url: str
    raw_text: str
    status: str
    published_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ManualRawItemResponse(BaseModel):
    raw_item: RawItemResponse
    viewpoint_card: ViewpointCardResponse | None


class ReviewRequest(BaseModel):
    review_status: str
    review_note: str = Field(default="", max_length=2000)


class ReviewResponse(BaseModel):
    viewpoint_card: ViewpointCardResponse | None = None


class RegenerateRequest(BaseModel):
    analysis_prompt: str = Field(default="", max_length=1000)


class UserSavedCardCreate(BaseModel):
    viewpoint_card_id: int
    user_note: str = Field(default="", max_length=2000)
    library_category: str = Field(default="reading_inbox", max_length=80)
    personal_tags: list[str] = Field(default_factory=list, max_length=20)
    resonance_reason_zh: str = Field(default="", max_length=2000)


class UserSavedCardResponse(BaseModel):
    id: int
    user_id: int
    viewpoint_card_id: int
    user_note: str
    library_category: str
    personal_tags: list[str]
    resonance_reason_zh: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserSavedCardSaveResponse(BaseModel):
    saved_card: UserSavedCardResponse
    viewpoint_card: ViewpointCardResponse


PreliminaryJudgment = Literal[
    "insufficient_evidence",
    "partially_supported",
    "partially_challenged",
    "worth_tracking",
    "not_relevant",
]


class IdeaReviewRequest(BaseModel):
    idea: str = Field(min_length=1, max_length=2000)


class IdeaReviewMatchedSignalResponse(BaseModel):
    viewpoint_card_id: int
    person_name: str
    organization: str
    viewpoint: str
    summary_zh: str
    evidence_excerpt: str
    source_url: str
    relevance_reason_zh: str

    model_config = ConfigDict(from_attributes=True)


class IdeaReviewDimensionResponse(BaseModel):
    score: int
    judgment_zh: str

    model_config = ConfigDict(from_attributes=True)


class IdeaReviewResponse(BaseModel):
    idea: str
    preliminary_judgment: PreliminaryJudgment
    summary_en: str
    summary_zh: str
    resonance_reason_zh: str
    five_dimension_judgment: dict[str, IdeaReviewDimensionResponse]
    matched_signals: list[IdeaReviewMatchedSignalResponse]
    evidence_gaps_zh: list[str]
    next_actions_zh: list[str]
    knowledge_deposit_value_zh: str
    generation_meta: dict[str, object]

    model_config = ConfigDict(from_attributes=True)


class UserRegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=6, max_length=100)
    display_name: str = Field(default="", max_length=120)


class UserLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=100)


class EmailVerifyRequest(BaseModel):
    token: str = Field(min_length=10, max_length=500)


class PasswordResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)


class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(min_length=10, max_length=500)
    new_password: str = Field(min_length=6, max_length=100)


class UserUpdateKeyRequest(BaseModel):
    custom_api_key: str = Field(max_length=500)


class UserUpdateProfileRequest(BaseModel):
    display_name: str = Field(max_length=120)


class UserResponse(BaseModel):
    id: int
    email: str
    display_name: str
    plan: str
    custom_api_key_set: bool
    is_admin: bool
    email_verified: bool
    account_status: str
    created_at: datetime
    last_login_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class AuthActionResponse(BaseModel):
    message: str
    email: str | None = None
    dev_verification_url: str = ""
    dev_verification_token: str = ""
    dev_reset_url: str = ""
    dev_reset_token: str = ""


class UserQuotaStatusResponse(BaseModel):
    plan_name: str
    monthly_ai_quota: int
    used_ai_quota: int
    remaining_ai_quota: int
    can_use_byok: bool
    is_exceeded: bool


class AdminOverviewResponse(BaseModel):
    total_users: int
    active_users_7d: int
    ai_calls_total: int
    saved_cards_total: int
    pending_review_cards: int


class AdminUserSummaryResponse(BaseModel):
    id: int
    email: str
    display_name: str
    plan: str
    is_admin: bool
    email_verified: bool
    account_status: str
    custom_api_key_set: bool
    created_at: datetime
    last_login_at: datetime | None
    last_active_at: datetime | None
    usage_events_count: int
    saved_cards_count: int
    review_actions_count: int


class AdminUserDetailResponse(AdminUserSummaryResponse):
    recent_usage_features: list[str]


class BatchAutoReviewRequest(BaseModel):
    limit: int = Field(default=50, ge=1, le=200)
    min_confidence: float = Field(default=0.7, ge=0.0, le=1.0)


class BatchAutoReviewResponse(BaseModel):
    processed: int
    auto_approved: int
    auto_rejected: int
    requires_human: int
    message: str
