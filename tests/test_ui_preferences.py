"""UI theme tokens, font scaling controls, offline constraints, and page consistency tests.

Synthetic fixtures only; no real cooperative records.
"""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

from app import create_app


REPO_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = REPO_ROOT / "static"


def _client(root, dataset_id="demo_one"):
    app = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only"})
    client = app.test_client()
    if dataset_id:
        assert client.post("/datasets/select", data={"dataset_id": dataset_id}).status_code == 302
    return client


def _assert_shared_chrome(html: str) -> None:
    assert "/static/preferences.js" in html
    assert "/static/fonts.css" in html
    assert "/static/style.css" in html
    assert "/static/layout.css" in html
    assert "/static/layout.js" in html
    assert 'href="#main-content"' in html
    assert 'id="main-content"' in html
    for theme_id, label in (
        ("system", "ตามระบบ"),
        ("classic", "สว่างโทนเดิม"),
        ("light", "สว่างโทนใหม่"),
        ("dark", "มืด"),
    ):
        assert f'data-theme-choice="{theme_id}"' in html
        assert label in html
    for palette_id, label in (
        ("teal", "Teal เดิม"),
        ("ocean", "Ocean Blue"),
        ("jade", "Jade Green"),
        ("plum", "Plum"),
        ("persimmon", "Warm Persimmon"),
    ):
        assert f'data-palette-choice="{palette_id}"' in html
        assert f"swatch-{palette_id}" in html
        assert label in html
    for family_id, label in (
        ("plex", "IBM Plex Thai"),
        ("sarabun", "Sarabun"),
        ("noto", "Noto Sans Thai"),
        ("system", "ฟอนต์ระบบ"),
    ):
        assert f'data-font-family-choice="{family_id}"' in html
        assert label in html
    for scale_id, label in (
        ("sm", "เล็ก"),
        ("md", "ปกติ"),
        ("lg", "ใหญ่"),
        ("xl", "ใหญ่มาก"),
    ):
        assert f'data-font-choice="{scale_id}"' in html
        assert label in html
    assert "data-prefs-reset" in html and "คืนค่าเริ่มต้น" in html
    # Must remain strictly local/offline (no external CDN asset references).
    assert not re.search(r'(?:src|href)=["\'](?:https?:)?//', html)


def test_display_controls_and_offline_chrome_present_on_all_core_and_error_pages(dataset_factory):
    root, create = dataset_factory
    create("demo_one")

    unsup_folder = create("demo_unsup")
    meta_path = unsup_folder / "metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["source_system"] = "other-system"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    corrupt_folder = create("demo_corrupt")
    (corrupt_folder / "audit.sqlite").write_bytes(b"corrupt-sqlite-bytes")

    client = _client(root, "demo_one")
    for url in (
        "/",
        "/datasets",
        "/explore",
        "/explore?table=DEMO_MEMBERS",
        "/modules",
        "/about",
        "/audit/sample/completeness/",
        "/audit/sample/completeness/?table=DEMO_MEMBERS&field=NAME",
    ):
        response = client.get(url)
        assert response.status_code == 200, url
        _assert_shared_chrome(response.get_data(as_text=True))

    # 409 unsupported source page
    assert client.post("/datasets/select", data={"dataset_id": "demo_unsup"}).status_code == 302
    resp_409 = client.get("/audit/sample/completeness/")
    assert resp_409.status_code == 409
    _assert_shared_chrome(resp_409.get_data(as_text=True))

    # 503 corrupt SQLite Data Explorer page
    assert client.post("/datasets/select", data={"dataset_id": "demo_corrupt"}).status_code == 302
    resp_503 = client.get("/explore")
    assert resp_503.status_code == 503
    _assert_shared_chrome(resp_503.get_data(as_text=True))


def test_style_css_defines_tokens_themes_font_scales_and_removes_legacy_sidebar():
    css = (STATIC_DIR / "style.css").read_text(encoding="utf-8")
    # Legacy unused sidebar rules must be removed.
    assert ".sidebar" not in css
    assert ".nav-heading" not in css
    # Required themes & system preference media query.
    assert ':root[data-theme="classic"]' in css
    assert ':root[data-theme="dark"]' in css
    assert "@media (prefers-color-scheme: dark)" in css
    assert ':root[data-theme="system"]' in css
    # Font scales must use percentage (preserving browser 200% text zoom).
    for scale in ("sm", "md", "lg", "xl"):
        assert f':root[data-font-scale="{scale}"]' in css
    assert "font-size: 100%;" in css
    # Accessibility: visible keyboard focus and reduced motion.
    assert ":focus-visible" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    # No external URLs or CDN imports.
    assert "@import" not in css
    assert "http://" not in css and "https://" not in css


def test_layout_and_explorer_css_use_design_tokens_not_hardcoded_hex():
    for filename in ("layout.css", "explorer.css"):
        css = (STATIC_DIR / filename).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css), f"Hardcoded hex color found in {filename}"
        assert "http://" not in css and "https://" not in css


def test_style_css_defines_palettes_in_light_and_dark_and_keeps_status_semantic():
    css = (STATIC_DIR / "style.css").read_text(encoding="utf-8")
    for palette in ("ocean", "jade", "plum", "persimmon"):
        assert f':root[data-palette="{palette}"]' in css
        assert f':root[data-palette="{palette}"][data-theme="dark"]' in css
        assert f':root[data-palette="{palette}"][data-theme="system"]' in css
    # Palette blocks must never override semantic status colors (pass / warn / fail).
    palette_section = css[css.index(':root[data-palette="ocean"]'):css.index("/* Palette Swatch Preview Tokens")]
    palette_rules = re.sub(r"/\*.*?\*/", "", palette_section, flags=re.S)
    for forbidden in ("--color-success-", "--color-warning-", "--color-danger-"):
        assert forbidden not in palette_rules, f"{forbidden} must stay invariant across palettes"


def test_offline_fonts_css_and_ofl_notice_match_all_bundled_woff2_files():
    fonts_css = (STATIC_DIR / "fonts.css").read_text(encoding="utf-8")
    ofl_notice = (STATIC_DIR / "fonts" / "OFL-NOTICE.txt").read_text(encoding="utf-8")
    assert "http://" not in fonts_css and "https://" not in fonts_css
    for family in ("IBM Plex Sans Thai", "Sarabun", "Noto Sans Thai"):
        assert family in fonts_css
        assert family in ofl_notice
    # SIL OFL 1.1 compliance: full license text + copyright notices for every bundled family.
    assert "SIL OPEN FONT LICENSE Version 1.1" in ofl_notice
    for copyright_holder in ("IBM Corp.", "The Sarabun Project Authors", "The Noto Project Authors"):
        assert copyright_holder in ofl_notice
    woff2_refs = sorted(re.findall(r"url\(['\"]?(\./fonts/[^'\")]+\.woff2)['\"]?\)", fonts_css))
    disk_files = sorted(f"./fonts/{p.name}" for p in (STATIC_DIR / "fonts").glob("*.woff2"))
    assert len(woff2_refs) == 24
    assert woff2_refs == disk_files
    for ref in woff2_refs:
        assert (STATIC_DIR / ref).is_file(), f"Missing bundled font file: {ref}"
        assert f"static/fonts/{Path(ref).name}" in ofl_notice, f"Missing in OFL-NOTICE.txt: {ref}"


def test_preferences_js_handles_storage_errors_and_validates_allowlists():
    js = (STATIC_DIR / "preferences.js").read_text(encoding="utf-8")
    assert "try {" in js and "catch" in js
    for theme in ('"system"', '"classic"', '"light"', '"dark"'):
        assert theme in js
    for palette in ('"teal"', '"ocean"', '"jade"', '"plum"', '"persimmon"'):
        assert palette in js
    for family in ('"plex"', '"sarabun"', '"noto"', '"system"'):
        assert family in js
    for scale in ('"sm"', '"md"', '"lg"', '"xl"'):
        assert scale in js
    # Existing localStorage keys must remain backward compatible.
    assert '"cats_next_theme"' in js
    assert '"cats_next_font_scale"' in js
    assert '"cats_next_palette"' in js
    assert '"cats_next_font_family"' in js


def test_modules_page_uses_shared_table_without_inline_colors(dataset_factory):
    root, create = dataset_factory
    create()
    html = _client(root).get("/modules").get_data(as_text=True)
    assert 'class="data-table explorer-table"' in html
    assert "#e3ecea" not in html
    assert 'style="' not in html


def test_privacy_warning_and_status_text_present_on_datasets_and_explorer(dataset_factory):
    root, create = dataset_factory
    folder = create("demo_priv")
    meta_path = folder / "metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["data_classification"] = "pseudonymized_trial_not_approved"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    client = _client(root, "demo_priv")
    datasets_html = client.get("/datasets").get_data(as_text=True)
    assert "privacy-callout" in datasets_html
    assert "ห้ามส่งชุดนี้ให้ AI ภายนอก" in datasets_html

    explorer_html = client.get("/explore").get_data(as_text=True)
    assert 'class="notice warning" role="alert"' in explorer_html
    assert "ชุดข้อมูลแปลงเพื่อทบทวนเท่านั้น" in explorer_html
    assert "ยอดบัญชี/ยอดควบคุมยังรอยืนยัน" in explorer_html


def test_ui_guidelines_document_exists_and_covers_core_topics():
    doc = (REPO_ROOT / "docs/ui-guidelines.md").read_text(encoding="utf-8")
    for keyword in (
        "--color-bg", "--color-surface", "--color-text", "--color-focus",
        "data-theme", "data-palette", "data-font-family", "data-font-scale",
        "cats_next_palette", "cats_next_font_family", "OFL-NOTICE.txt",
        "Ocean Blue", "Jade Green", "Plum", "Warm Persimmon",
        "IBM Plex Sans Thai", "Sarabun", "Noto Sans Thai",
        "WCAG 2.2", ".table-scroll", ".badge",
        "Manual Human Verification Checklist",
        "Microsoft Edge",
        "document.documentElement.style.fontSize = '200%'",
    ):
        assert keyword in doc, keyword
    assert "ลบคีย์ทั้งสาม" not in doc
    assert "หรือปิด JavaScript หน้าเว็บจะแสดงผลด้วยฟอนต์ระบบ" not in doc

    skill_path = REPO_ROOT / ".agents/skills/cats-module-ui/SKILL.md"
    if skill_path.is_file():
        skill = skill_path.read_text(encoding="utf-8")
        assert "feat/modern-ui" not in skill
        assert "working tree ของ" not in skill
