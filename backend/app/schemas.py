from datetime import datetime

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


class ReviewResponse(BaseModel):
    viewpoint_card: ViewpointCardResponse
