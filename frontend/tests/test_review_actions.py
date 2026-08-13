from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "src" / "lib" / "api.ts"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_QUEUE_CLIENT = ROOT / "src" / "components" / "ReviewQueueClient.tsx"
PERSONAL_ACTIONS = ROOT / "src" / "components" / "PersonalKnowledgeActions.tsx"
LEGACY_REVIEW_ACTIONS = ROOT / "src" / "components" / "ReviewActions.tsx"
PROFILE_PAGE = ROOT / "src" / "app" / "profile" / "page.tsx"
FOOTER = ROOT / "src" / "components" / "Footer.tsx"
USER_NAV = ROOT / "src" / "components" / "UserNav.tsx"
RESET_PASSWORD_PAGE = ROOT / "src" / "app" / "auth" / "reset-password" / "page.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_api_exposes_authenticated_review_and_personal_save_helpers():
    source = API.read_text()
    assert "export async function getReviewQueueWithMeta(token = \"\")" in source
    assert "/review-queue?token=" in source
    assert "export async function saveViewpointCard(" in source
    assert "/user/saved-cards?token=" in source
    assert "UserSavedCardPayload" in source
    assert 'method: "POST"' in source
    assert "normalizeViewpointCard(body.viewpoint_card)" in source
    assert "export async function getCurrentUser(" in source
    assert "export async function getAdminOverviewWithMeta(" in source
    assert "export async function getAdminUsersWithMeta(" in source
    assert "export async function getAdminReviewQueueWithMeta(" in source
    assert "export async function adminReviewViewpointCard(" in source
    assert "export async function regenerateViewpointCard(" in source
    assert "analysis_prompt" in source
    assert "regenerate${query}" in source
    assert "/admin/overview?token=" in source
    assert "/admin/users?token=" in source
    assert "/admin/review-queue" in source


def test_review_page_uses_login_gated_client_queue():
    source = REVIEW_PAGE.read_text()
    assert 'import { ReviewQueueClient } from "@/components/ReviewQueueClient";' in source
    assert "<ReviewQueueClient />" in source
    assert "挑选值得保存的 AI 信号。" in source
    assert "普通用户不能进行全局审核" not in source
    assert "产品、技术或创业视角" not in source
    assert '"use server"' not in source
    assert "reviewViewpointCard" not in source
    assert "待审队列" not in source


def test_review_queue_client_requires_login_before_loading_candidates():
    source = REVIEW_QUEUE_CLIENT.read_text()
    assert '"use client";' in source
    assert 'localStorage.getItem("ai_signals_token")' in source
    assert "请先登录后再查看候选信号收件箱" in source
    assert "待筛选候选信号" in source
    assert "待审候选信号" not in source
    assert "getReviewQueueWithMeta(savedToken)" in source
    assert "<PersonalKnowledgeActions" in source
    assert "<ResonanceReviewPanel card={card} />" in source
    assert "Delete" not in source


def test_personal_knowledge_actions_save_with_user_classification():
    source = PERSONAL_ACTIONS.read_text()
    assert '"use client";' in source
    assert "saveViewpointCard(token" in source
    assert "regenerateViewpointCard(card.id" in source
    assert "library_category: category" in source
    assert "personal_tags" in source
    assert "resonance_reason_zh" in source
    assert 'import { Icon } from "@/components/Icon";' in source
    assert "保存到我的知识库" in source
    assert "个人归类" in source
    assert "我的共鸣原因" in source
    assert "分析关键词" in source
    assert "AI 重新分析" in source
    assert "重新 AI 分析" in source
    assert "分析角度（可选）" in source
    assert "可以直接重新分析，也可以补充你想让 AI 重点关注的问题。" in source
    assert "本次会消耗 1 次 AI 分析额度，与 Idea 对比共用免费次数。" not in source
    assert 'className="prompt-modal-hint"' not in source
    assert "window.dispatchEvent(new Event(\"user-profile-updated\"))" in source
    assert 'aria-label="关闭重新分析弹窗"' in source
    assert 'className="prompt-modal-close"' in source
    assert '<Icon name="close"' in source
    assert 'className="prompt-submit-action"' in source
    assert "打开重新分析弹窗" not in source
    assert "提示词方法" in source
    assert "工具调用" in source
    assert "placeholder=\"例如：学习方法, 产品判断, 工具调用\"" in source
    assert "placeholder=\"agent_workflow, product_hypothesis\"" not in source
    assert "Delete" not in source


def test_legacy_review_actions_no_longer_exposes_global_delete():
    source = LEGACY_REVIEW_ACTIONS.read_text()
    assert "deleted" not in source
    assert "Delete" not in source


def test_candidate_inbox_entry_lives_in_profile_not_public_footer():
    profile_source = PROFILE_PAGE.read_text()
    footer_source = FOOTER.read_text()
    assert 'href="/review"' in profile_source
    assert "候选信号收件箱" in profile_source
    assert 'href="/review"' not in footer_source
    assert 'href="/ai-ros"' not in footer_source
    assert "快速导航" not in footer_source


def test_user_nav_clears_stale_auth_feedback_and_offers_password_help():
    source = USER_NAV.read_text()
    assert "function resetAuthFeedback()" in source
    assert "function openAuthModal" in source
    assert "function closeAuthModal" in source
    assert "resetAuthFeedback();" in source
    assert "function handleVerifyEmail" in source
    assert "function handleRequestPasswordReset" in source
    assert "忘记密码" in source
    assert "/auth/verify-email" in source
    assert "/auth/password-reset/request" in source
    assert "请先验证邮箱后再登录" in source
    assert "真正重置密码只在邮件链接打开的页面完成" in source
    assert "setPasswordResetLink" in source
    assert "setActiveTab(\"reset\")" not in source
    assert "密码重置 Token" not in source
    assert "注册成功，已为您自动登录" not in source
    assert "登录成功！" in source


def test_reset_password_page_explains_email_link_entry():
    source = RESET_PASSWORD_PAGE.read_text()
    assert "请通过邮件中的密码重置链接进入" in source
    assert "链接里的 token 会自动带入" in source
    assert "先发送重置邮件" not in source


def test_review_action_buttons_look_clickable():
    source = CSS.read_text()
    assert ".review-actions button" in source
    assert "cursor: pointer" in source
    assert '.review-actions button[value="approved"]' in source
    assert "background: var(--accent-strong)" in source
    assert ".review-note-field" in source
    assert ".review-note-field textarea" in source
    assert ".review-note-field input" in source
    assert ".review-note-field select" in source
    assert ".source-check-action" in source
    assert ".prompt-modal-close" in source
    assert "width: 32px" in source
    assert "height: 32px" in source
    assert "box-shadow: none" in source
    assert ".prompt-submit-action" in source
    assert "background: var(--accent-strong)" in source
    assert ".review-actions button:not(:disabled):hover" in source
    assert ".review-actions button:focus-visible" in source
