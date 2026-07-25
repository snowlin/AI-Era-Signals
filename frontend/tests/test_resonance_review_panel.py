from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "src" / "components" / "ResonanceReviewPanel.tsx"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_ACTIONS = ROOT / "src" / "components" / "ReviewActions.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_review_page_uses_resonance_review_panel() -> None:
    source = REVIEW_PAGE.read_text()

    assert 'import { ResonanceReviewPanel } from "@/components/ResonanceReviewPanel";' in source
    assert 'className="review-signal-card"' in source
    assert 'className="review-source-section"' in source
    assert 'className="review-judgment-section"' in source
    assert "<ViewpointCard card={card} variant=\"reviewCompact\" />" in source
    assert "<ResonanceReviewPanel card={card} />" in source
    assert "Review Candidate Signals" in source


def test_resonance_review_panel_surfaces_personal_decision_context() -> None:
    source = PANEL.read_text()

    assert "type ResonanceReviewPanelProps" in source
    assert "共鸣筛选" in source
    assert "共鸣原因" in source
    assert "五维判断" in source
    assert "下一步行动" in source
    assert "知识沉淀" in source
    assert "证据风险" in source
    assert "Source check needed" in source
    assert "No resonance generated yet" in source
    assert "card.resonance_reason_zh" in source
    assert "card.five_dimension_judgment" in source
    assert "dimensionOrder.map" in source
    assert ".slice(0, 3)" not in source
    assert "dimension.judgment_zh" in source
    assert "dimension.reason_zh" in source
    assert "formatDimensionScore" in source
    assert 'className="dimension-review-list"' in source
    assert 'className="dimension-review-item"' in source
    assert "card.next_actions" in source
    assert "card.knowledge_deposit_value" in source
    assert "card.confidence_score < 0.5" in source
    assert 'card.quote_type === "uncertain"' in source


def test_review_actions_use_personal_ai_ros_language() -> None:
    source = REVIEW_ACTIONS.read_text()

    assert "Approve signal" in source
    assert "Approving..." in source
    assert "Save to AI-ROS" not in source
    assert "Keep for source check" in source
    assert "Skip" in source
    assert "Skipping..." in source
    assert "Reject</button>" not in source
    assert "sourceUrl" in source


def test_resonance_review_panel_has_dedicated_styles() -> None:
    source = CSS.read_text()

    assert ".review-signal-card" in source
    assert ".review-source-section" in source
    assert ".review-judgment-section" in source
    assert ".resonance-review-panel" in source
    assert ".resonance-summary-strip" in source
    assert "grid-template-columns: repeat(auto-fit, minmax(260px, 1fr))" in source
    assert ".dimension-review-list" in source
    assert ".resonance-summary-strip .dimension-review-item" in source
    assert ".dimension-review-heading" in source
    assert "justify-content: normal" in source
    assert "grid-template-columns: minmax(0, 1fr) auto" in source
    assert "overflow-wrap: normal" in source
    assert ".resonance-risk-list" in source
    assert ".source-check-action" in source
