from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
PERSON_TABS = ROOT / "src" / "components" / "PersonTabs.tsx"
VIEWPOINT_CARD = ROOT / "src" / "components" / "ViewpointCard.tsx"


def test_signals_page_uses_person_select_in_filter_bar():
    source = SIGNALS_PAGE.read_text()
    assert 'import { parseSignalKind, signalKindOptions } from "@/lib/signal-kind";' in source
    assert 'import { PersonTabs } from "@/components/PersonTabs";' not in source
    assert "<PersonTabs" not in source
    assert 'name="person_id"' in source
    assert 'name="signal_kind"' in source
    assert "signalKindOptions.map" in source
    assert "created_from" not in source
    assert "created_to" not in source


def test_person_tabs_component_preserves_filters_in_links():
    source = PERSON_TABS.read_text()
    assert 'aria-label="Tracked people"' in source
    assert 'className="person-tabs"' in source
    assert 'params.set("person_id", String(person.id));' in source
    assert 'params.set("q", filters.q);' in source
    assert 'params.set("industry", filters.industry);' in source
    assert 'params.set("source_domain", filters.source_domain);' in source
    assert 'params.set("signal_kind", filters.signal_kind);' in source
    assert 'aria-current={person.id === activePersonId ? "page" : undefined}' in source


def test_viewpoint_card_has_bilingual_signal_sections():
    source = VIEWPOINT_CARD.read_text()
    assert 'className="bilingual-signal"' in source
    assert "English signal" in source
    assert "中文解读" in source
    assert 'className="evidence-block"' in source


def test_viewpoint_card_shows_source_metadata_and_time():
    source = VIEWPOINT_CARD.read_text()
    assert "function formatPublishedDate" in source
    assert "function quoteTypeLabel" in source
    assert "function reviewStatusLabel" in source
    assert "function sourceTypeLabel" in source
    assert "function signalKindLabel" in source
    assert "内容类型:" in source
    assert "审核状态:" in source
    assert "候选状态:" in source
    assert "来源类型:" in source
    assert "信号类型:" in source
    assert "source_published_at" in source
    assert "source_title" in source
    assert "<time" in source
    assert "发布时间:" in source
    assert "未提供" in source
    assert 'className="source-title-row"' in source
    assert 'className="source-published-date"' in source
    assert "sourceDomain" in source
    assert "来源分类:" in source
    assert "关联人物:" in source
    assert "recencyLabel" not in source
    assert "新近性" not in source
    assert "无法判断是否最近" not in source
    assert "卡片生成" not in source


def test_public_signal_summary_hides_internal_review_language():
    source = VIEWPOINT_CARD.read_text()
    summary_start = source.index("function renderSignalSummaryCard()")
    summary_end = source.index("function renderAiRosKnowledgeCard()")
    summary_source = source[summary_start:summary_end]
    review_start = source.index("function renderReviewCompactCard()")
    review_end = source.index("function renderSignalSummaryCard()")
    review_source = source[review_start:review_end]

    assert "公开精选" in summary_source
    assert "审核状态:" not in summary_source
    assert "审核状态:" not in review_source
    assert "候选状态:" in review_source
    assert "待筛选" in source
    assert "candidateStatusLabel" in review_source


def test_viewpoint_card_shows_human_review_note_when_present():
    source = VIEWPOINT_CARD.read_text()
    assert "card.review_note.trim()" in source
    assert "审核备注" in source
    assert 'className="human-review-note"' in source


def test_viewpoint_card_displays_model_generated_thought_fields():
    source = VIEWPOINT_CARD.read_text()
    assert "个人知识判断" in source
    assert "大模型判断尚未生成" in source
    assert "产品启发" in source
    assert "技术启发" in source
    assert "创业启发" in source
    assert "可复用原则" in source
    assert "决策备注" in source
    assert "Pattern tags" in source
