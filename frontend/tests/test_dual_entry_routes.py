from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOME_PAGE = ROOT / "src" / "app" / "page.tsx"
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
PRIMARY_NAV = ROOT / "src" / "components" / "PrimaryNav.tsx"
PERSON_TABS = ROOT / "src" / "components" / "PersonTabs.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_home_page_is_dual_entry_without_feed_loading():
    source = HOME_PAGE.read_text()
    assert "浏览 AI 时代信号" in source
    assert "验证我的假设与想法" in source
    assert 'href="/signals"' in source
    assert 'href="/ideas"' in source
    assert 'href="/review"' not in source
    assert "getReviewQueue" not in source
    assert "PersonTabs" not in source


def test_signals_page_owns_existing_feed_flow():
    source = SIGNALS_PAGE.read_text()
    assert "getPeople" in source
    assert "getViewpoints" in source
    assert "PersonTabs" not in source
    assert "ViewpointCard" in source
    assert 'action="/signals"' in source
    assert "公开精选 AI 时代信号" in source
    assert "登录后可保存" in source
    assert "已审核的 AI 时代信号" not in source
    assert "已通过审核" not in source


def test_signals_page_uses_review_style_filter_conditions():
    source = SIGNALS_PAGE.read_text()
    assert 'import { inferIndustryCategory, industryOptions, parseIndustryCategory } from "@/lib/industry";' in source
    assert 'import { sourceDomainFromUrl } from "@/lib/source-domain";' in source
    assert 'name="person_id"' in source
    assert 'name="industry"' in source
    assert 'name="source_domain"' in source
    assert "人物" in source
    assert "行业分类" in source
    assert "信号类型" in source
    assert "来源分类" in source
    assert "关键词搜索（可选）" in source
    assert "搜索人物、公司、职业、学习、来源" in source
    assert "应用筛选" in source
    assert "当前筛选" in source
    assert "Quote type" not in source
    assert 'name="quote_type"' not in source
    assert "quoteTypeOptions" not in source
    assert "<PersonTabs" not in source


def test_primary_nav_uses_new_routes():
    source = PRIMARY_NAV.read_text()
    assert "publicNavItems" in source
    assert "privateNavItems" in source
    assert 'localStorage.getItem("ai_signals_token")' in source
    assert '{ href: "/signals", label: "观点信号" }' in source
    assert '{ href: "/ai-ros", label: "我的知识库" }' in source
    assert '{ href: "/reports/daily", label: "我的每日简报" }' in source
    assert '{ href: "/ideas", label: "Idea 对比" }' in source
    assert "privateNavItems.filter((item) => !item.adminOnly || isAdmin)" in source
    assert '{ href: "/admin", label: "后台管理", adminOnly: true }' in source
    assert '{ href: "/reports/daily", label: "每日简报" }' not in source
    assert '{ href: "/review", label: "待审队列" }' not in source


def test_legacy_person_tabs_no_longer_used_by_signals_route():
    page_source = SIGNALS_PAGE.read_text()
    assert 'import { PersonTabs } from "@/components/PersonTabs";' not in page_source
    assert "<PersonTabs" not in page_source


def test_dual_entry_styles_exist():
    source = CSS.read_text()
    assert ".entry-grid" in source
    assert ".entry-card" in source
    assert ".filter-primary-row" in source
    assert ".filter-search-row" in source
    assert ".active-filter-strip" in source
    assert ".filter-bar button" in source
    assert "background: var(--accent-strong)" in source
