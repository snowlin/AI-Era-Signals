from typing import Literal

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Person, RawItem, ReviewAction, UsageEvent, User, UserSavedCard, ViewpointCard
from app.schemas import (
    AdminOverviewResponse,
    AdminUserDetailResponse,
    AdminUserSummaryResponse,
    AuthActionResponse,
    BatchAutoReviewRequest,
    BatchAutoReviewResponse,
    EmailVerifyRequest,
    HealthResponse,
    IdeaReviewRequest,
    IdeaReviewResponse,
    ManualRawItemCreate,
    ManualRawItemResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    PersonResponse,
    RegenerateRequest,
    ReviewRequest,
    ReviewResponse,
    TokenResponse,
    UserSavedCardCreate,
    UserSavedCardSaveResponse,
    UserLoginRequest,
    UserQuotaStatusResponse,
    UserRegisterRequest,
    UserResponse,
    UserUpdateKeyRequest,
    UserUpdateProfileRequest,
    ViewpointCardResponse,
)
from app.services.idea_review import IdeaReviewInput, review_idea
from app.services.email_service import build_auth_link, deliver_auth_email
from app.services.ingestion import ManualRawItemInput, ingest_manual_raw_item, regenerate_viewpoint_card_ai_fields
from app.services.review import (
    batch_auto_review_cards,
    dedupe_cards_by_source_url,
    list_pending_review_cards,
    list_user_candidate_cards,
    review_viewpoint_card,
)
from app.services.saved_cards import list_user_saved_viewpoint_cards, save_viewpoint_card_for_user
from app.services.user_service import (
    authenticate_user,
    create_session_token,
    decode_session_token,
    get_user_quota_status,
    record_usage_event,
    register_pending_user,
    request_email_verification_resend,
    request_password_reset,
    reset_password_with_token,
    verify_email_token,
)

router = APIRouter()


def _require_current_user(db: Session, token: str) -> User:
    decoded = decode_session_token(token)
    if not decoded:
        raise HTTPException(status_code=401, detail="未认证或登录过期")
    user = db.get(User, decoded["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


def _require_admin_user(db: Session, token: str) -> User:
    user = _require_current_user(db, token)
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="普通用户无权访问后台管理")
    return user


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
ReviewStatusFilter = Literal["pending", "approved", "rejected"]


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

    return dedupe_cards_by_source_url(list(db.scalars(statement.order_by(ViewpointCard.updated_at.desc()))))


@router.get("/review-queue", response_model=list[ViewpointCardResponse])
def review_queue(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> list[ViewpointCard]:
    user = _require_current_user(db, token)
    return list_user_candidate_cards(db, user)


def _build_card_query(
    *,
    q: str | None = None,
    person_id: int | None = None,
    signal_kind: SignalKindFilter | None = None,
    review_status: ReviewStatusFilter | None = None,
):
    statement = select(ViewpointCard).options(
        joinedload(ViewpointCard.person),
        joinedload(ViewpointCard.raw_item).joinedload(RawItem.source),
    )
    if review_status is not None:
        statement = statement.where(ViewpointCard.review_status == review_status)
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
    if signal_kind is not None:
        statement = statement.where(ViewpointCard.signal_kind == signal_kind)
    return statement.order_by(ViewpointCard.created_at.desc())


@router.get("/admin/review-queue", response_model=list[ViewpointCardResponse])
def admin_review_queue(
    token: str = Query(default=""),
    q: str | None = Query(default=None, min_length=1),
    person_id: int | None = None,
    signal_kind: SignalKindFilter | None = None,
    review_status: ReviewStatusFilter | None = "pending",
    db: Session = Depends(get_db),
) -> list[ViewpointCard]:
    _require_admin_user(db, token)
    return dedupe_cards_by_source_url(
        list(
            db.scalars(
                _build_card_query(
                    q=q,
                    person_id=person_id,
                    signal_kind=signal_kind,
                    review_status=review_status,
                )
            )
        )
    )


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
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    admin_user = _require_admin_user(db, token)
    if payload.review_status not in {"approved", "pending", "rejected"}:
        raise HTTPException(status_code=400, detail="管理员审核状态只能是 approved、pending 或 rejected")
    try:
        card = review_viewpoint_card(db, viewpoint_id, payload.review_status, payload.review_note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.add(
        ReviewAction(
            user_id=admin_user.id,
            viewpoint_card_id=viewpoint_id,
            action=payload.review_status,
            note=payload.review_note.strip(),
        )
    )
    db.commit()
    return ReviewResponse(viewpoint_card=card)


@router.get("/user/saved-cards", response_model=list[ViewpointCardResponse])
def list_saved_cards(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> list[ViewpointCard]:
    user = _require_current_user(db, token)
    return list_user_saved_viewpoint_cards(db, user)


@router.post("/user/saved-cards", response_model=UserSavedCardSaveResponse)
def save_user_card(
    payload: UserSavedCardCreate,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserSavedCardSaveResponse:
    user = _require_current_user(db, token)
    try:
        saved_card = save_viewpoint_card_for_user(
            db,
            user,
            viewpoint_card_id=payload.viewpoint_card_id,
            user_note=payload.user_note,
            library_category=payload.library_category,
            personal_tags=payload.personal_tags,
            resonance_reason_zh=payload.resonance_reason_zh,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    card = db.get(ViewpointCard, payload.viewpoint_card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="信号卡片不存在")
    return UserSavedCardSaveResponse(saved_card=saved_card, viewpoint_card=card)


def _check_and_record_quota(db: Session, token: str, feature: str = "ai_regenerate") -> None:
    if token:
        decoded = decode_session_token(token)
        if decoded:
            user = db.get(User, decoded["user_id"])
            if user:
                quota = get_user_quota_status(db, user)
                if quota.is_exceeded:
                    raise HTTPException(
                        status_code=429,
                        detail="免费 AI 分析额度已用完。您可以在设置中绑定个人 API Key 或升级早鸟 Pro 继续使用。",
                    )
                record_usage_event(db, user_id=user.id, feature=feature)
                return
    record_usage_event(db, user_id=None, feature=feature)


@router.post("/viewpoints/{viewpoint_id}/regenerate", response_model=ReviewResponse)
def regenerate_viewpoint_fields(
    viewpoint_id: int,
    payload: RegenerateRequest | None = None,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    _check_and_record_quota(db, token, feature="ai_regenerate")
    try:
        card = regenerate_viewpoint_card_ai_fields(
            db,
            viewpoint_id,
            analysis_prompt=payload.analysis_prompt if payload else "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ReviewResponse(viewpoint_card=card)


@router.post("/ideas/review", response_model=IdeaReviewResponse)
def review_idea_endpoint(
    payload: IdeaReviewRequest,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> IdeaReviewResponse:
    _require_current_user(db, token)
    _check_and_record_quota(db, token, feature="idea_review")
    result = review_idea(db, IdeaReviewInput(idea=payload.idea))
    return IdeaReviewResponse.model_validate(result)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        plan=user.plan,
        custom_api_key_set=bool(user.custom_api_key.strip()),
        is_admin=user.is_admin,
        email_verified=user.email_verified,
        account_status=user.account_status,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


def _last_active_at(user: User, latest_usage_at: datetime | None) -> datetime | None:
    if user.last_login_at and latest_usage_at:
        return max(user.last_login_at, latest_usage_at)
    return user.last_login_at or latest_usage_at


def _admin_user_summary(db: Session, user: User) -> AdminUserSummaryResponse:
    latest_usage_at = db.scalar(
        select(func.max(UsageEvent.created_at)).where(UsageEvent.user_id == user.id)
    )
    return AdminUserSummaryResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        plan=user.plan,
        is_admin=user.is_admin,
        email_verified=user.email_verified,
        account_status=user.account_status,
        custom_api_key_set=bool(user.custom_api_key.strip()),
        created_at=user.created_at,
        last_login_at=user.last_login_at,
        last_active_at=_last_active_at(user, latest_usage_at),
        usage_events_count=db.scalar(
            select(func.count(UsageEvent.id)).where(UsageEvent.user_id == user.id)
        )
        or 0,
        saved_cards_count=db.scalar(
            select(func.count(UserSavedCard.id)).where(UserSavedCard.user_id == user.id)
        )
        or 0,
        review_actions_count=db.scalar(
            select(func.count(ReviewAction.id)).where(ReviewAction.user_id == user.id)
        )
        or 0,
    )


@router.get("/admin/overview", response_model=AdminOverviewResponse)
def admin_overview(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> AdminOverviewResponse:
    _require_admin_user(db, token)
    active_since = datetime.now(UTC) - timedelta(days=7)
    active_login_user_ids = set(
        db.scalars(select(User.id).where(User.last_login_at >= active_since)).all()
    )
    active_usage_user_ids = {
        user_id
        for user_id in db.scalars(
            select(UsageEvent.user_id).where(
                UsageEvent.user_id.is_not(None),
                UsageEvent.created_at >= active_since,
            )
        ).all()
        if user_id is not None
    }
    return AdminOverviewResponse(
        total_users=db.scalar(select(func.count(User.id))) or 0,
        active_users_7d=len(active_login_user_ids | active_usage_user_ids),
        ai_calls_total=db.scalar(select(func.count(UsageEvent.id))) or 0,
        saved_cards_total=db.scalar(select(func.count(UserSavedCard.id))) or 0,
        pending_review_cards=db.scalar(
            select(func.count(ViewpointCard.id)).where(ViewpointCard.review_status == "pending")
        )
        or 0,
    )


@router.get("/admin/users", response_model=list[AdminUserSummaryResponse])
def admin_users(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> list[AdminUserSummaryResponse]:
    _require_admin_user(db, token)
    users = db.scalars(select(User).order_by(User.created_at.desc(), User.id.desc())).all()
    return [_admin_user_summary(db, user) for user in users]


@router.get("/admin/users/{user_id}", response_model=AdminUserDetailResponse)
def admin_user_detail(
    user_id: int,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> AdminUserDetailResponse:
    _require_admin_user(db, token)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    summary = _admin_user_summary(db, user)
    recent_usage_features = list(
        db.scalars(
            select(UsageEvent.feature)
            .where(UsageEvent.user_id == user.id)
            .order_by(UsageEvent.created_at.desc())
            .limit(10)
        )
    )
    return AdminUserDetailResponse(**summary.model_dump(), recent_usage_features=recent_usage_features)


@router.post("/admin/users/{user_id}/resend-verification-email", response_model=AuthActionResponse)
def admin_resend_verification_email(
    user_id: int,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> AuthActionResponse:
    _require_admin_user(db, token)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    verification_token = request_email_verification_resend(db, user)
    if verification_token is None:
        return AuthActionResponse(message="该用户邮箱已验证，无需重发验证邮件。", email=user.email)

    verification_url = build_auth_link("/auth/verify-email", verification_token)
    delivery = deliver_auth_email(
        to_email=user.email,
        subject="验证你的 AI Era Signals 邮箱",
        body=f"请点击以下链接完成邮箱验证：\n\n{verification_url}\n\n如果不是你本人注册，请忽略这封邮件。",
        dev_link=verification_url,
    )
    return AuthActionResponse(
        message="验证邮件已发送。",
        email=user.email,
        dev_verification_url=delivery.dev_link,
        dev_verification_token=verification_token if delivery.mode == "dev" else "",
    )


@router.post("/admin/users/{user_id}/password-reset-email", response_model=AuthActionResponse)
def admin_send_password_reset_email(
    user_id: int,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> AuthActionResponse:
    _require_admin_user(db, token)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    reset_token = request_password_reset(db, user.email)
    reset_url = ""
    delivery_mode = ""
    if reset_token:
        reset_url = build_auth_link("/auth/reset-password", reset_token)
        delivery = deliver_auth_email(
            to_email=user.email,
            subject="重置你的 AI Era Signals 密码",
            body=f"请点击以下链接重置密码：\n\n{reset_url}\n\n该链接会在 30 分钟后过期。如果不是你本人操作，请忽略这封邮件。",
            dev_link=reset_url,
        )
        delivery_mode = delivery.mode
        reset_url = delivery.dev_link
    return AuthActionResponse(
        message="如果该用户邮箱已验证，密码重置邮件已发送。",
        email=user.email,
        dev_reset_url=reset_url,
        dev_reset_token=reset_token if reset_token and delivery_mode == "dev" else "",
    )


@router.post("/auth/register", response_model=AuthActionResponse)
def register_user_endpoint(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> AuthActionResponse:
    try:
        user, verification_token = register_pending_user(db, payload.email, payload.password, payload.display_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    verification_url = build_auth_link("/auth/verify-email", verification_token)
    delivery = deliver_auth_email(
        to_email=user.email,
        subject="验证你的 AI Era Signals 邮箱",
        body=f"请点击以下链接完成邮箱验证：\n\n{verification_url}\n\n如果不是你本人注册，请忽略这封邮件。",
        dev_link=verification_url,
    )
    return AuthActionResponse(
        message="注册申请已提交，请先验证邮箱后再登录。",
        email=user.email,
        dev_verification_url=delivery.dev_link,
        dev_verification_token=verification_token if delivery.mode == "dev" else "",
    )


@router.post("/auth/verify-email", response_model=TokenResponse)
def verify_email_endpoint(
    payload: EmailVerifyRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        user = verify_email_token(db, payload.token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    token = create_session_token(user.id, user.email, user.plan)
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


@router.post("/auth/password-reset/request", response_model=AuthActionResponse)
def password_reset_request_endpoint(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> AuthActionResponse:
    reset_token = request_password_reset(db, payload.email)
    reset_url = ""
    delivery_mode = ""
    if reset_token:
        reset_url = build_auth_link("/auth/reset-password", reset_token)
        delivery = deliver_auth_email(
            to_email=payload.email.lower().strip(),
            subject="重置你的 AI Era Signals 密码",
            body=f"请点击以下链接重置密码：\n\n{reset_url}\n\n该链接会在 30 分钟后过期。如果不是你本人操作，请忽略这封邮件。",
            dev_link=reset_url,
        )
        delivery_mode = delivery.mode
        reset_url = delivery.dev_link
    return AuthActionResponse(
        message="如果该邮箱已注册且已验证，我们会发送密码重置邮件。",
        email=payload.email.lower().strip(),
        dev_reset_url=reset_url,
        dev_reset_token=reset_token if reset_token and delivery_mode == "dev" else "",
    )


@router.post("/auth/password-reset/confirm", response_model=AuthActionResponse)
def password_reset_confirm_endpoint(
    payload: PasswordResetConfirmRequest,
    db: Session = Depends(get_db),
) -> AuthActionResponse:
    try:
        user = reset_password_with_token(db, payload.token, payload.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AuthActionResponse(message="密码已重置，请使用新密码登录。", email=user.email)


@router.get("/user/me", response_model=UserResponse)
def get_current_user_endpoint(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserResponse:
    user = _require_current_user(db, token)
    return _to_user_response(user)


@router.put("/user/profile", response_model=UserResponse)
def update_profile_endpoint(
    payload: UserUpdateProfileRequest,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserResponse:
    user = _require_current_user(db, token)
    user.display_name = payload.display_name.strip()
    db.commit()
    db.refresh(user)
    return _to_user_response(user)


@router.put("/user/custom-key", response_model=UserResponse)
def update_custom_key_endpoint(
    payload: UserUpdateKeyRequest,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserResponse:
    user = _require_current_user(db, token)
    user.custom_api_key = payload.custom_api_key.strip()
    db.commit()
    db.refresh(user)
    return _to_user_response(user)


@router.get("/user/quota", response_model=UserQuotaStatusResponse)
def get_user_quota_endpoint(
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> UserQuotaStatusResponse:
    user = _require_current_user(db, token)
    quota = get_user_quota_status(db, user)
    return UserQuotaStatusResponse(
        plan_name=quota.plan_name,
        monthly_ai_quota=quota.monthly_ai_quota,
        used_ai_quota=quota.used_ai_quota,
        remaining_ai_quota=quota.remaining_ai_quota,
        can_use_byok=quota.can_use_byok,
        is_exceeded=quota.is_exceeded,
    )


@router.post("/admin/batch-auto-review", response_model=BatchAutoReviewResponse)
def batch_auto_review_endpoint(
    payload: BatchAutoReviewRequest | None = None,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
) -> BatchAutoReviewResponse:
    _require_admin_user(db, token)
    req = payload or BatchAutoReviewRequest()
    result = batch_auto_review_cards(db, limit=req.limit, min_confidence=req.min_confidence)
    return BatchAutoReviewResponse(
        processed=int(result["processed"]),
        auto_approved=int(result["auto_approved"]),
        auto_rejected=int(result["auto_rejected"]),
        requires_human=int(result["requires_human"]),
        message=str(result["message"]),
    )
