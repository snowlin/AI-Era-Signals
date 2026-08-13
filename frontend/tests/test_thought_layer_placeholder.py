from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VIEWPOINT_CARD = ROOT / "src" / "components" / "ViewpointCard.tsx"


def test_viewpoint_card_filters_default_ai_ros_placeholder_text():
    source = VIEWPOINT_CARD.read_text()
    assert "function isPlaceholderThoughtText" in source
    assert "AI-ROS 待深化" in source
    assert "AI-ROS 待判断" in source
    assert "AI-ROS 待提炼" in source
    assert "hasMeaningfulThoughtLayer" in source
    assert "meaningfulThoughtSections" in source
    assert "card.product_implication_zh ||" not in source


def test_viewpoint_card_labels_unready_thought_layer_without_fake_details():
    source = VIEWPOINT_CARD.read_text()
    assert "大模型判断尚未生成" in source
    assert "真实洞察尚未生成" in source


def test_viewpoint_card_prioritizes_ai_ros_v2_decision_sections():
    source = VIEWPOINT_CARD.read_text()
    assert "共鸣原因" in source
    assert "五维判断" in source
    assert "下一步行动" in source
    assert "知识沉淀价值" in source
    assert "hasAiRosV2Layer" in source


def test_viewpoint_card_exposes_generation_source_metadata():
    source = VIEWPOINT_CARD.read_text()
    assert "generation_meta" in source
    assert "生成来源" in source
    assert "fallback" in source


def test_viewpoint_card_hides_local_fallback_decision_details():
    source = VIEWPOINT_CARD.read_text()
    assert "isModelGeneratedThought" in source
    assert "visibleDimensionEntries" in source
    assert "visibleResonanceReason" in source
    assert 'thoughtMeta.provider === "ollama"' in source
    assert 'thoughtMeta.provider === "openai"' in source
    assert "thoughtMeta.fallback_used" in source
