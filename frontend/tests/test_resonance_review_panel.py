from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "src" / "components" / "ResonanceReviewPanel.tsx"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_QUEUE_CLIENT = ROOT / "src" / "components" / "ReviewQueueClient.tsx"
PERSONAL_ACTIONS = ROOT / "src" / "components" / "PersonalKnowledgeActions.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_review_page_uses_resonance_review_panel() -> None:
    page_source = REVIEW_PAGE.read_text()
    client_source = REVIEW_QUEUE_CLIENT.read_text()

    assert 'import { ReviewQueueClient } from "@/components/ReviewQueueClient";' in page_source
    assert 'import { ResonanceReviewPanel } from "@/components/ResonanceReviewPanel";' in client_source
    assert 'className="review-signal-card"' in client_source
    assert 'className="review-source-section"' in client_source
    assert 'className="review-judgment-section"' in client_source
    assert "<ViewpointCard card={card} variant=\"reviewCompact\" />" in client_source
    assert "<ResonanceReviewPanel card={card} />" in client_source
    assert "<PersonalKnowledgeActions" in client_source
    assert "AI model judgment" in client_source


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
    assert "大模型判断尚未生成" in source
    assert "card.resonance_reason_zh" in source
    assert "card.five_dimension_judgment" in source
    assert "dimensionOrder.map" in source
    assert ".slice(0, 3)" not in source
    assert "dimension.judgment_zh" in source
    assert "dimension.reason_zh" in source
    assert "isModelGeneratedThought" in source
    assert "大模型判断尚未生成" in source
    assert "formatDimensionScore" in source
    assert 'className="dimension-review-list"' in source
    assert 'className="dimension-review-item"' in source
    assert "card.next_actions" in source
    assert "card.knowledge_deposit_value" in source
    assert "card.confidence_score < 0.5" in source
    assert 'card.quote_type === "uncertain"' in source


def test_resonance_review_panel_does_not_show_local_fallback_dimensions() -> None:
    source = PANEL.read_text()

    assert "card.generation_meta.thought" in source
    assert 'thoughtMeta.provider === "ollama"' in source
    assert 'thoughtMeta.provider === "openai"' in source
    assert "thoughtMeta.fallback_used" in source
    assert "visibleDimensionEntries" in source


def test_review_actions_use_personal_ai_ros_language() -> None:
    source = PERSONAL_ACTIONS.read_text()

    assert "保存到我的知识库" in source
    assert "个人归类" in source
    assert "我的共鸣原因" in source
    assert "Delete" not in source
    assert "source_url" in source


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
