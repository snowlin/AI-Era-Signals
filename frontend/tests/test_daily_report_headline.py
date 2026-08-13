from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "src" / "lib" / "api.ts"
DAILY_PAGE = ROOT / "src" / "app" / "reports" / "daily" / "page.tsx"
DAILY_CLIENT = ROOT / "src" / "components" / "PersonalDailyReportClient.tsx"
PROFILE_PAGE = ROOT / "src" / "app" / "profile" / "page.tsx"


def test_daily_report_headline_is_derived_from_cards():
    source = API.read_text()
    assert "function buildDailyReportHeadline(cards: ViewpointCard[]): string" in source
    assert "if (cards.length === 0)" in source
    assert "No approved AI work signals are available yet." in source
    assert "AI work signals from" in source


def test_daily_report_no_longer_uses_unreachable_backend_headline_with_cards():
    source = API.read_text()
    get_daily_report_body = source.split("export async function getDailyReport()", 1)[1]
    assert "headline: fallbackDailyReport.headline" not in get_daily_report_body
    assert "buildDailyReportHeadline(cards)" in get_daily_report_body


def test_daily_report_uses_today_time_range_filter():
    source = API.read_text()
    assert "function getTodayDateRange(): Pick<ViewpointFilters, \"created_from\" | \"created_to\">" in source
    assert "new Date(now.getFullYear(), now.getMonth(), now.getDate())" in source
    assert "created_from: startOfToday.toISOString()" in source
    assert "created_to: startOfTomorrow.toISOString()" in source
    assert "let cardsResult = await getViewpointsWithMeta(getTodayDateRange());" in source
    assert "let cards = cardsResult.data;" in source


def test_daily_report_is_personal_entry_not_primary_navigation():
    page_source = DAILY_PAGE.read_text()
    client_source = DAILY_CLIENT.read_text()
    profile_source = PROFILE_PAGE.read_text()
    assert 'import { PersonalDailyReportClient } from "@/components/PersonalDailyReportClient";' in page_source
    assert "<PersonalDailyReportClient />" in page_source
    assert 'localStorage.getItem("ai_signals_token")' in client_source
    assert "getSavedCardsWithMeta(savedToken)" in client_source
    assert "getReviewQueueWithMeta(savedToken)" in client_source
    assert "请先登录后查看个人每日简报" in client_source
    assert 'href="/reports/daily"' in profile_source
    assert "我的每日简报" in profile_source


def test_profile_page_explains_personal_key_unlimited_ai_usage():
    profile_source = PROFILE_PAGE.read_text()
    assert "user.custom_api_key_set ? (" in profile_source
    assert "绑定后可解除免费额度限制，适合高频 AI 分析与推导。" in profile_source
    assert "个人 Key 已启用，AI 分析不再受免费额度限制。" in profile_source
    assert "剩余 {quota.remaining_ai_quota} 次免费生成配额" in profile_source
    assert "绑定后生成的 AI 请求将使用你自己的 Key" not in profile_source
