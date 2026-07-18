from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "src" / "app" / "globals.css"


def test_page_heading_is_compact_workbench_header():
    source = CSS.read_text()
    assert ".page-heading {" in source
    assert "grid-template-columns: minmax(0, 1fr) minmax(260px, auto);" in source
    assert "margin-bottom: 18px;" in source
    assert "padding: 14px 16px;" in source
    assert "font-size: clamp(1.35rem, 2.1vw, 2rem);" in source
    assert "line-height: 1.08;" in source
