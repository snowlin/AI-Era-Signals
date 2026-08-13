from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI_ROS_PAGE = ROOT / "src" / "app" / "ai-ros" / "page.tsx"
AI_ROS_CLIENT = ROOT / "src" / "components" / "PersonalKnowledgeBaseClient.tsx"
FOOTER = ROOT / "src" / "components" / "Footer.tsx"
PRIMARY_NAV = ROOT / "src" / "components" / "PrimaryNav.tsx"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_QUEUE_CLIENT = ROOT / "src" / "components" / "ReviewQueueClient.tsx"
ADMIN_PAGE = ROOT / "src" / "app" / "admin" / "page.tsx"
ADMIN_REVIEW_PAGE = ROOT / "src" / "app" / "admin" / "review" / "page.tsx"
ADMIN_DASHBOARD_CLIENT = ROOT / "src" / "components" / "AdminDashboardClient.tsx"
ADMIN_REVIEW_CLIENT = ROOT / "src" / "components" / "AdminReviewQueueClient.tsx"
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
VIEWPOINT_CARD = ROOT / "src" / "components" / "ViewpointCard.tsx"
API_CLIENT = ROOT / "src" / "lib" / "api.ts"


def test_primary_nav_includes_ai_ros_library_entry():
    source = PRIMARY_NAV.read_text()
    assert '{ href: "/ai-ros", label: "我的知识库" }' in source
    assert '{ href: "/admin", label: "后台管理", adminOnly: true }' in source
    assert "isAdmin" in source
    assert "精选洞察" not in source


def test_footer_keeps_login_aware_navigation_out_of_static_links():
    source = FOOTER.read_text()
    assert "快速导航" not in source
    assert 'href="/ai-ros"' not in source
    assert 'href="/ideas"' not in source
    assert 'href="/signals"' not in source
    assert 'href="/people"' not in source
    assert "我的知识库" not in source
    assert "Idea 对比" not in source
    assert "观点信号" not in source
    assert "领袖智库" not in source
    assert "精选洞察" not in source


def test_review_page_uses_compact_signal_card_and_separate_judgment_panel():
    page_source = REVIEW_PAGE.read_text()
    client_source = REVIEW_QUEUE_CLIENT.read_text()
    assert "<ReviewQueueClient />" in page_source
    assert 'variant="reviewCompact"' in client_source
    assert "<ResonanceReviewPanel" in client_source
    assert "请先登录后再查看候选信号收件箱" in client_source
    assert "待筛选候选信号" in client_source
    assert "待审候选信号" not in client_source


def test_admin_pages_define_management_and_review_surfaces():
    assert ADMIN_PAGE.exists()
    assert ADMIN_REVIEW_PAGE.exists()
    dashboard_source = ADMIN_DASHBOARD_CLIENT.read_text()
    review_source = ADMIN_REVIEW_CLIENT.read_text()
    nav_source = PRIMARY_NAV.read_text()

    assert "AdminDashboardClient" in ADMIN_PAGE.read_text()
    assert "AdminReviewQueueClient" in ADMIN_REVIEW_PAGE.read_text()
    assert "getAdminOverviewWithMeta" in dashboard_source
    assert "getAdminUsersWithMeta" in dashboard_source
    assert "管理员后台" in dashboard_source
    assert "用户管理" in dashboard_source
    assert "账号协助" in dashboard_source
    assert "重发验证邮件" in dashboard_source
    assert "发送密码重置邮件" in dashboard_source
    assert "管理员设置密码" not in dashboard_source
    assert "直接改密码" not in dashboard_source
    assert "getAdminReviewQueueWithMeta" in review_source
    assert "adminReviewViewpointCard" in review_source
    assert 'variant="adminReview"' in review_source
    assert "后台审核队列" in review_source
    assert "普通用户无权访问后台管理" in review_source
    assert "后台管理" in nav_source


def test_admin_account_assistance_uses_safe_email_actions():
    api_source = API_CLIENT.read_text()
    dashboard_source = ADMIN_DASHBOARD_CLIENT.read_text()
    assert "adminResendVerificationEmail" in api_source
    assert "adminSendPasswordResetEmail" in api_source
    assert "/resend-verification-email" in api_source
    assert "/password-reset-email" in api_source
    assert "dev_verification_url" in dashboard_source
    assert "dev_reset_url" in dashboard_source
    assert "password_hash" not in dashboard_source


def test_signals_page_uses_summary_cards_for_reading_flow():
    source = SIGNALS_PAGE.read_text()
    assert 'variant="signalSummary"' in source
    assert "公开精选 AI 时代信号" in source


def test_ai_ros_page_is_a_knowledge_base_view():
    assert AI_ROS_PAGE.exists()
    page_source = AI_ROS_PAGE.read_text()
    client_source = AI_ROS_CLIENT.read_text()
    assert "个人知识库" in page_source
    assert "PersonalKnowledgeBaseClient" in page_source
    assert "getSavedCardsWithMeta" in client_source
    assert "localStorage.getItem" in client_source
    assert 'variant="aiRos"' in client_source


def test_viewpoint_card_supports_page_specific_variants():
    source = VIEWPOINT_CARD.read_text()
    assert '"reviewCompact" | "adminReview" | "signalSummary" | "aiRos"' in source
    assert "renderReviewCompactCard" in source
    assert "renderAdminReviewCard" in source
    assert "renderSignalSummaryCard" in source
    assert "renderAiRosKnowledgeCard" in source
    assert "个人知识沉淀" in source
    assert "本质分析" in source
    assert "timeless_conclusion_zh" in source
