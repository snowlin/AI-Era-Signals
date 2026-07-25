from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_INDUSTRY_FILTER = ROOT / "src" / "components" / "ReviewIndustryFilter.tsx"
INDUSTRY = ROOT / "src" / "lib" / "industry.ts"
CSS = ROOT / "src" / "app" / "globals.css"


def test_review_page_has_industry_filter_from_url_params():
    source = REVIEW_PAGE.read_text()
    assert 'import { inferIndustryCategory, industryOptions, parseIndustryCategory } from "@/lib/industry";' in source
    assert 'import { signalKindOptions, parseSignalKind } from "@/lib/signal-kind";' in source
    assert "type ReviewPageProps" in source
    assert "searchParams?: Promise<Record<string, string | string[] | undefined>>" in source
    assert 'const activeIndustry = parseIndustryCategory(firstParam(params.industry));' in source
    assert 'const activeSignalKind = parseSignalKind(firstParam(params.signal_kind));' in source
    assert "platformFilteredCards.filter((card) => inferIndustryCategory(card).value === activeIndustry)" in source
    assert "card.signal_kind === activeSignalKind" in source
    assert 'import { ReviewIndustryFilter } from "@/components/ReviewIndustryFilter";' in source
    assert "<ReviewIndustryFilter" in source
    assert "行业分类" in source
    assert "信号类型" in source


def test_review_industry_filter_auto_submits_without_apply_button():
    assert REVIEW_INDUSTRY_FILTER.exists()
    source = REVIEW_INDUSTRY_FILTER.read_text()
    assert '"use client";' in source
    assert 'name="industry"' in source
    assert 'name="signal_kind"' in source
    assert 'defaultValue={activeIndustry}' in source
    assert 'defaultValue={activeSignalKind}' in source
    assert "event.currentTarget.form?.requestSubmit();" in source
    assert "Apply" not in source
    assert '<button type="submit"' not in source


def test_signal_kind_helper_defines_filter_options():
    signal_kind = ROOT / "src" / "lib" / "signal-kind.ts"
    assert signal_kind.exists()
    source = signal_kind.read_text()
    assert "export type SignalKindValue" in source
    assert "person_viewpoint" in source
    assert "research_validation" in source
    assert "community_signal" in source
    assert "media_interpretation" in source
    assert "policy_context" in source
    assert "official_statement" in source
    assert "export function parseSignalKind" in source
    assert "export function signalKindLabel" in source


def test_industry_helper_uses_explainable_keyword_rules():
    assert INDUSTRY.exists()
    source = INDUSTRY.read_text()
    assert "export type IndustryCategoryValue" in source
    assert "export const industryOptions" in source
    assert "export function parseIndustryCategory" in source
    assert "export function inferIndustryCategory" in source
    assert "healthcare" in source
    assert "education" in source
    assert "software" in source
    assert "labor_economics" in source
    assert "other" in source
    assert "dietetic" in source
    assert "developer" in source


def test_review_industry_filter_has_dedicated_styles():
    source = CSS.read_text()
    assert ".review-filter-bar" in source
    assert ".review-filter-bar select" in source
    assert ".review-filter-count" in source
