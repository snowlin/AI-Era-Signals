from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOME_PAGE = ROOT / "src" / "app" / "page.tsx"
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
PRIMARY_NAV = ROOT / "src" / "components" / "PrimaryNav.tsx"
PERSON_TABS = ROOT / "src" / "components" / "PersonTabs.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_home_page_is_dual_entry_without_feed_loading():
    source = HOME_PAGE.read_text()
    assert "Read Signals" in source
    assert "Review Idea" in source
    assert 'href="/signals"' in source
    assert 'href="/ideas"' in source
    assert "getViewpoints" not in source
    assert "PersonTabs" not in source


def test_signals_page_owns_existing_feed_flow():
    source = SIGNALS_PAGE.read_text()
    assert "getPeople" in source
    assert "getViewpoints" in source
    assert "PersonTabs" in source
    assert "ViewpointCard" in source
    assert 'action="/signals"' in source


def test_primary_nav_uses_new_routes():
    source = PRIMARY_NAV.read_text()
    assert '{ href: "/signals", label: "Signals" }' in source
    assert '{ href: "/ideas", label: "Ideas" }' in source
    assert '{ href: "/", label: "Signals" }' not in source


def test_person_tabs_keep_filtering_inside_signals_route():
    source = PERSON_TABS.read_text()
    assert 'return `/signals?${params.toString()}`;' in source


def test_dual_entry_styles_exist():
    source = CSS.read_text()
    assert ".entry-grid" in source
    assert ".entry-card" in source
