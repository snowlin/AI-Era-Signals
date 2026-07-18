from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / "src" / "app" / "layout.tsx"
PRIMARY_NAV = ROOT / "src" / "components" / "PrimaryNav.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_layout_uses_primary_nav_component():
    source = LAYOUT.read_text()
    assert 'import { PrimaryNav } from "@/components/PrimaryNav";' in source
    assert "<PrimaryNav />" in source


def test_primary_nav_sets_aria_current_from_pathname():
    source = PRIMARY_NAV.read_text()
    assert '"use client";' in source
    assert 'import { usePathname } from "next/navigation";' in source
    assert 'aria-current={isActive ? "page" : undefined}' in source
    assert 'function isActivePath(pathname: string, href: string): boolean' in source
    assert 'pathname === href || pathname.startsWith(`${href}/`)' in source
    assert 'href === "/" ? pathname === "/"' in source


def test_primary_nav_has_active_styles():
    source = CSS.read_text()
    assert ".primary-nav a[aria-current=\"page\"]" in source
    assert "background: var(--accent-strong);" in source
    assert "color: var(--panel);" in source
