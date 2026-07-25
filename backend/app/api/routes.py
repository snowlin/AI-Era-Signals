from typing import Literal

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Person, RawItem, User, ViewpointCard
from app.schemas import (
    HealthResponse,
    IdeaReviewRequest,
    IdeaReviewResponse,
    ManualRawItemCreate,
    ManualRawItemResponse,
    PersonResponse,
    ReviewRequest,
    ReviewResponse,
    TokenResponse,
    UserLoginRequest,
    UserQuotaStatusResponse,
    UserRegisterRequest,
    UserResponse,
    UserUpdateKeyRequest,
    ViewpointCardResponse,
)
from app.services.idea_review import IdeaReviewInput, review_idea
from app.services.ingestion import ManualRawItemInput, ingest_manual_raw_item, regenerate_viewpoint_card_ai_fields
from app.services.review import dedupe_cards_by_source_url, list_pending_review_cards, review_viewpoint_card
from app.services.user_service import (
    authenticate_user,
    decode_session_token,
    get_user_quota_status,
    record_usage_event,
    register_user,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="ai-era-signals-backend")


@router.get("/people", response_model=list[PersonResponse])
def list_people(db: Session = Depends(get_db)) -> list[Person]:
    return list(db.scalars(select(Person).order_by(Person.id)))


QuoteTypeFilter = Literal["direct_quote", "paraphrase", "media_summary", "uncertain"]
SignalKindFilter = Literal[
    "person_viewpoint",
    "research_validation",
    "community_signal",
    "media_interpretation",
    "policy_context",
    "official_statement",
]


@router.get("/viewpoints", response_model=list[ViewpointCardResponse])
def list_viewpoints(
    q: str | None = Query(default=None, min_length=1),
    person_id: int | None = None,
    quote_type: QuoteTypeFilter | None = None,
    signal_kind: SignalKindFilter | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    db: Session = Depends(get_db),
) -> list[ViewpointCard]:
    statement = (
        select(ViewpointCard)
        .options(
            joinedload(ViewpointCard.person),
            joinedload(ViewpointCard.raw_item).joinedload(RawItem.source),
        )
        .where(ViewpointCard.review_status == "approved")
    )
    if q:
        query = f"%{q.strip()}%"
        statement = statement.join(ViewpointCard.raw_item)
        statement = statement.where(
            or_(
                ViewpointCard.viewpoint.ilike(query),
                ViewpointCard.summary_zh.ilike(query),
                ViewpointCard.career_implication_zh.ilike(query),
                ViewpointCard.growth_implication_zh.ilike(query),
                ViewpointCard.evidence_excerpt.ilike(query),
                RawItem.title.ilike(query),
                RawItem.source_url.ilike(query),
                RawItem.raw_text.ilike(query),
            )
        )
    if person_id is not None:
        statement = statement.where(ViewpointCard.person_id == person_id)
    if quote_type is not None:
        statement = statement.where(ViewpointCard.quote_type == quote_type)
    if signal_kind is not None:
        statement = statement.where(ViewpointCard.signal_kind == signal_kind)
    if created_from is not None:
        statement = statement.where(ViewpointCard.created_at >= created_from)
    if created_to is not None:
        statement = statement.where(ViewpointCard.created_at < created_to)

    return dedupe_cards_by_source_url(list(db.scalars(statement.order_by(ViewpointCard.created_at.desc()))))


@router.get("/review-queue", response_model=list[ViewpointCardResponse])
def review_queue(db: Session = Depends(get_db)) -> list[ViewpointCard]:
    return list_pending_review_cards(db)


@router.post("/raw-items/manual", response_model=ManualRawItemResponse)
def create_manual_raw_item(
    payload: ManualRawItemCreate,
    db: Session = Depends(get_db),
) -> ManualRawItemResponse:
    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=payload.person_id,
            source_id=payload.source_id,
            title=payload.title,
            source_url=payload.source_url,
            raw_text=payload.raw_text,
            published_at=payload.published_at,
        ),
    )
    return ManualRawItemResponse(raw_item=raw_item, viewpoint_card=card)


@router.post("/viewpoints/{viewpoint_id}/review", response_model=ReviewResponse)
def review_viewpoint(
    viewpoint_id: int,
    payload: ReviewRequest,
    db: Session = Depends(get_db),
) -> ReviewResponse:
    try:
        card = review_viewpoint_card(db, viewpoint_id, payload.review_status, payload.review_note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReviewResponse(viewpoint_card=card)


@router.post("/viewpoints/{viewpoint_id}/regenerate", response_model=ReviewResponse)
def regenerate_viewpoint_fields(
    viewpoint_id: int,
    db: Session = Depends(get_db),
) -> ReviewResponse:
    try:
        card = regenerate_viewpoint_card_ai_fields(db, viewpoint_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ReviewResponse(viewpoint_card=card)


@router.post("/ideas/review", response_model=IdeaReviewResponse)
def review_idea_endpoint(
    payload: IdeaReviewRequest,
    db: Session = Depends(get_db),
) -> IdeaReviewResponse:
    result = review_idea(db, IdeaReviewInput(idea=payload.idea))
    return IdeaReviewResponse.model_validate(result)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        plan=user.plan,
        custom_api_key_set=bool(user.custom_api_key.strip()),
        created_at=user.created_at,
    )


@router.post("/auth/register", response_model=TokenResponse)
def register_user_endpoint(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        user, token = register_user(db, payload.email, payload.password, payload.display_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TokenResponse(access_token=token, token_type="bearer", user=_to_user_response(user))


@router.post("/auth/login", response_model=TokenResponse)
def login_user_endpoint(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        user, token = authenticate_user(db, payload.email, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return TokenResponse(access_token=token, token_type="bearer", user=_to_user_response(user))


@router.get("/user/me", response_model=UserResponse)
def get_current_user_endpoint(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserResponse:
    decoded = decode_session_token(token)
    if not decoded:
        raise HTTPException(status_code=401, detail="未认证或登录过期")
    user = db.get(User, decoded["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return _to_user_response(user)


@router.put("/user/custom-key", response_model=UserResponse)
def update_custom_key_endpoint(
    payload: UserUpdateKeyRequest,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserResponse:
    decoded = decode_session_token(token)
    if not decoded:
        raise HTTPException(status_code=401, detail="未认证或登录过期")
    user = db.get(User, decoded["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    user.custom_api_key = payload.custom_api_key.strip()
    db.commit()
    db.refresh(user)
    return _to_user_response(user)


@router.get("/user/quota", response_model=UserQuotaStatusResponse)
def get_user_quota_endpoint(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserQuotaStatusResponse:
    decoded = decode_session_token(token)
    if not decoded:
        raise HTTPException(status_code=401, detail="未认证或登录过期")
    user = db.get(User, decoded["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    quota = get_user_quota_status(db, user)
    return UserQuotaStatusResponse(
        plan_name=quota.plan_name,
        monthly_ai_quota=quota.monthly_ai_quota,
        used_ai_quota=quota.used_ai_quota,
        remaining_ai_quota=quota.remaining_ai_quota,
        can_use_byok=quota.can_use_byok,
        is_exceeded=quota.is_exceeded,
    )

