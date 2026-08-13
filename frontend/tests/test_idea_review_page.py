from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IDEAS_PAGE = ROOT / "src" / "app" / "ideas" / "page.tsx"
IDEA_REVIEW_ROUTE = ROOT / "src" / "app" / "api" / "ideas" / "review" / "route.ts"
API = ROOT / "src" / "lib" / "api.ts"
TYPES = ROOT / "src" / "lib" / "types.ts"
CSS = ROOT / "src" / "app" / "globals.css"


def test_ideas_page_exposes_idea_review_form_and_result_sections():
    source = IDEAS_PAGE.read_text()
    assert '"use client"' in source
    assert "reviewIdea" in source
    assert 'localStorage.getItem("ai_signals_token")' in source
    assert "请先登录后再使用 Idea 对比" in source
    assert "textarea" in source
    assert "Review idea" in source
    assert "Preliminary judgment" in source
    assert "Matched signals" in source
    assert "Resonance reason" in source
    assert "Five-dimension judgment" in source
    assert "Knowledge deposit value" in source
    assert "Evidence gaps" in source
    assert "Next actions" in source


def test_api_client_posts_to_idea_review_endpoint():
    source = API.read_text()
    assert "reviewIdea(token: string, payload: IdeaReviewRequest)" in source
    assert "/api/ideas/review?token=" in source
    assert "encodeURIComponent(token)" in source
    assert "postJson" not in source
    assert "IdeaReviewResponse" in source


def test_next_route_proxies_idea_review_to_fastapi():
    source = IDEA_REVIEW_ROUTE.read_text()
    assert "export async function POST" in source
    assert "request.json()" in source
    assert "new URL(request.url)" in source
    assert "searchParams.get(\"token\")" in source
    assert "BACKEND_API_BASE_URL" in source
    assert "/ideas/review?token=" in source
    assert 'cache: "no-store"' in source
    assert "Response.json" in source


def test_idea_review_types_are_declared():
    source = TYPES.read_text()
    assert "export type IdeaReviewRequest" in source
    assert "export type IdeaReviewResponse" in source
    assert '"insufficient_evidence"' in source
    assert "five_dimension_judgment" in source
    assert "knowledge_deposit_value_zh" in source
    assert "generation_meta" in source


def test_idea_review_styles_exist():
    source = CSS.read_text()
    assert ".idea-review-layout" in source
    assert ".idea-result-grid" in source
