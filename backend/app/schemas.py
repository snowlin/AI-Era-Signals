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


class UserUpdateKeyRequest(BaseModel):
    custom_api_key: str = Field(max_length=500)


class UserResponse(BaseModel):
    id: int
    email: str
    display_name: str
    plan: str
    custom_api_key_set: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserQuotaStatusResponse(BaseModel):
    plan_name: str
    monthly_ai_quota: int
    used_ai_quota: int
    remaining_ai_quota: int
    can_use_byok: bool
    is_exceeded: bool

