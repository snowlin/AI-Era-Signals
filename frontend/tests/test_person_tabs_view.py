from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
PERSON_TABS = ROOT / "src" / "components" / "PersonTabs.tsx"
VIEWPOINT_CARD = ROOT / "src" / "components" / "ViewpointCard.tsx"


def test_signals_page_uses_person_tabs_instead_of_person_select():
    source = SIGNALS_PAGE.read_text()
    assert 'import { PersonTabs } from "@/components/PersonTabs";' in source
    assert "<PersonTabs" in source
    assert 'name="person_id"' not in source
    assert "created_from" not in source
    assert "created_to" not in source


def test_person_tabs_component_preserves_filters_in_links():
    source = PERSON_TABS.read_text()
    assert 'aria-label="Tracked people"' in source
    assert 'className="person-tabs"' in source
    assert 'params.set("person_id", String(person.id));' in source
    assert 'params.set("q", filters.q);' in source
    assert 'params.set("quote_type", filters.quote_type);' in source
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
    assert "source_published_at" in source
    assert "source_title" in source
    assert "<time" in source
    assert "发布时间:" in source
    assert "未提供" in source
    assert 'className="source-title-row"' in source
    assert 'className="source-published-date"' in source
    assert "recencyLabel" not in source
    assert "新近性" not in source
    assert "无法判断是否最近" not in source
    assert "卡片生成" not in source


def test_viewpoint_card_shows_human_review_note_when_present():
    source = VIEWPOINT_CARD.read_text()
    assert "card.review_note.trim()" in source
    assert "审核备注" in source
    assert 'className="human-review-note"' in source


def test_viewpoint_card_displays_ai_ros_thought_fields():
    source = VIEWPOINT_CARD.read_text()
    assert "AI-ROS thought layer" in source
    assert "产品启发" in source
    assert "技术启发" in source
    assert "创业启发" in source
    assert "可复用原则" in source
    assert "决策备注" in source
    assert "Pattern tags" in source
