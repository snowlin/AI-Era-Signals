from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCORE_PILL = ROOT / "src" / "components" / "ScorePill.tsx"
VIEWPOINT_CARD = ROOT / "src" / "components" / "ViewpointCard.tsx"


def test_score_pill_explains_metric_meaning_in_chinese_and_english():
    source = SCORE_PILL.read_text()
    assert "description" in source
    assert "AI 估算" in source
    assert "不是客观事实" in source


def test_viewpoint_card_passes_metric_descriptions_to_score_pills():
    source = VIEWPOINT_CARD.read_text()
    assert 'description="职业相关度：这条信号对工作、岗位、职业选择的参考价值。"' in source
    assert 'description="成长相关度：这条信号对学习路径、技能提升、工具使用的参考价值。"' in source
    assert 'description="证据可信度：AI 根据来源文本、证据长度和明确程度估算的可靠性。"' in source
