from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI_ROS_PAGE = ROOT / "src" / "app" / "ai-ros" / "page.tsx"
PRIMARY_NAV = ROOT / "src" / "components" / "PrimaryNav.tsx"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
VIEWPOINT_CARD = ROOT / "src" / "components" / "ViewpointCard.tsx"


def test_primary_nav_includes_ai_ros_library_entry():
    source = PRIMARY_NAV.read_text()
    assert '{ href: "/ai-ros", label: "AI-ROS" }' in source


def test_review_page_uses_compact_signal_card_and_separate_judgment_panel():
    source = REVIEW_PAGE.read_text()
    assert 'variant="reviewCompact"' in source
    assert "<ResonanceReviewPanel" in source
    assert "Review Candidate Signals" in source


def test_signals_page_uses_summary_cards_for_reading_flow():
    source = SIGNALS_PAGE.read_text()
    assert 'variant="signalSummary"' in source
    assert "已审核的 AI 时代信号" in source


def test_ai_ros_page_is_a_knowledge_base_view():
    assert AI_ROS_PAGE.exists()
    source = AI_ROS_PAGE.read_text()
    assert "AI-ROS Knowledge Base" in source
    assert "getViewpointsWithMeta" in source
    assert "hasKnowledgeDeposit" in source
    assert 'variant="aiRos"' in source


def test_viewpoint_card_supports_page_specific_variants():
    source = VIEWPOINT_CARD.read_text()
    assert '"reviewCompact" | "signalSummary" | "aiRos"' in source
    assert "renderReviewCompactCard" in source
    assert "renderSignalSummaryCard" in source
    assert "renderAiRosKnowledgeCard" in source
    assert "AI-ROS 知识沉淀" in source
    assert "本质分析" in source
    assert "timeless_conclusion_zh" in source
