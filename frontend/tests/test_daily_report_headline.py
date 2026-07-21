from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "src" / "lib" / "api.ts"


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
    assert "headline: buildDailyReportHeadline(cards)" in get_daily_report_body


def test_daily_report_uses_today_time_range_filter():
    source = API.read_text()
    assert "function getTodayDateRange(): Pick<ViewpointFilters, \"created_from\" | \"created_to\">" in source
    assert "new Date(now.getFullYear(), now.getMonth(), now.getDate())" in source
    assert "created_from: startOfToday.toISOString()" in source
    assert "created_to: startOfTomorrow.toISOString()" in source
    assert "const cardsResult = await getViewpointsWithMeta(getTodayDateRange());" in source
    assert "const cards = cardsResult.data;" in source
