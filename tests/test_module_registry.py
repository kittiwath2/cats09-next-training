"""Ten simulated team modules copied from module_template/, loaded together. Synthetic data only."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shutil
import sys
import uuid

import pytest

from app import create_app


TEMPLATE = Path(__file__).resolve().parent.parent / "module_template"
# Ten teams across the nine business categories of the brief (two in "loan").
CATEGORIES = ["loan", "member", "share", "loan", "procurement", "collection", "processing", "saving", "service", "guarantee"]
NAV_ORDER = ["สมาชิก", "หุ้น", "เงินให้กู้", "ค้ำประกัน", "จัดหาสินค้ามาจำหน่าย", "รวบรวม", "แปรรูป", "เงินรับฝาก", "บริการ"]


def team_name(i: int) -> str:
    return f"โมดูลทีม {i:02d}"


def team_version(i: int) -> str:
    return f"1.{i}.0"


def _supports_synthetic(i: int) -> bool:
    return i % 2 == 0


@pytest.fixture
def team_modules(tmp_path, monkeypatch):
    """Build an importable package holding ten copies of module_template/."""
    package = f"cats_sim_{uuid.uuid4().hex}"
    base = tmp_path / package
    base.mkdir()
    (base / "__init__.py").write_text("")

    def add(i: int, category: str, *, enabled=True, routes_source: str | None = None, manifest_overrides=None):
        (base / category).mkdir(exist_ok=True)
        (base / category / "__init__.py").write_text("")
        dest = base / category / f"team_{i:02d}"
        shutil.copytree(TEMPLATE, dest, ignore=shutil.ignore_patterns("__pycache__"))
        manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
        manifest.update(
            id=f"team-{i:02d}-check", name=team_name(i), category=category, enabled=enabled,
            version=team_version(i),
            route=f"/audit/{category}/team-{i:02d}",
            supported_sources=["synthetic-demo"] if _supports_synthetic(i) else ["mem-loan-1.9"],
        )
        manifest.update(manifest_overrides or {})
        (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        if routes_source is not None:
            (dest / "routes.py").write_text(routes_source, encoding="utf-8")
        return dest

    for i, category in enumerate(CATEGORIES):
        add(i, category)
    monkeypatch.syspath_prepend(str(tmp_path))
    yield base, package, add
    for name in [m for m in sys.modules if m == package or m.startswith(package + ".")]:
        del sys.modules[name]


def _app(base, package, root):
    return create_app({"TESTING": True, "SECRET_KEY": "test-only", "DATASETS_ROOT": root,
                       "MODULES_ROOT": base, "MODULES_PACKAGE": package})


def _client(app, dataset_id="demo_one"):
    client = app.test_client()
    if dataset_id:
        assert client.post("/datasets/select", data={"dataset_id": dataset_id}).status_code == 302
    return client


def _text(response):
    return response.get_data(as_text=True)


def test_ten_template_copies_load_together_without_errors(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    app = _app(base, package, root)
    registry = app.extensions["cats_module_registry"]
    assert registry.errors == [] and registry.warnings == []
    assert len(registry.modules) == 10
    assert sorted(s.state for s in registry.statuses) == ["loaded"] * 10


def test_each_copy_renders_its_own_page(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    client = _client(_app(base, package, root))
    for i, category in enumerate(CATEGORIES):
        response = client.get(f"/audit/{category}/team-{i:02d}/")
        text = _text(response)
        assert team_name(i) in text, i
        others = [team_name(j) for j in range(10) if j != i]
        # Other team names may appear only in the sidebar, never as this page's heading.
        assert re.search(r"<h1>(.*?)</h1>", text).group(1) == team_name(i)
        if _supports_synthetic(i):
            assert response.status_code == 200 and "insufficient_data" in text
        else:
            assert response.status_code == 409
            assert "ไม่รองรับระบบต้นทาง" in text and "insufficient_data" not in text
        assert all(name in text for name in others)  # full grouped menu is present


def test_pages_without_selected_dataset_still_open(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    client = _client(_app(base, package, root), dataset_id=None)
    for i, category in enumerate(CATEGORIES):
        response = client.get(f"/audit/{category}/team-{i:02d}/")
        assert response.status_code == 200
        assert "เลือก Dataset ก่อนเปิดโมดูล" in _text(response)


def test_unsupported_dataset_never_reaches_module_code(team_modules, dataset_factory, monkeypatch):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    app = _app(base, package, root)
    calls = []
    module = sys.modules[f"{package}.member.team_01.routes"]
    monkeypatch.setattr(module, "run", lambda context: calls.append(context) or None)
    response = _client(app).get("/audit/member/team-01/")
    assert response.status_code == 409 and calls == []


def test_navigation_is_grouped_by_category_in_brief_order(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    text = _text(_client(_app(base, package, root)).get("/"))
    nav = text[text.index('<nav class="primary-nav"'):text.index("</nav>")]
    groups = re.findall(r'<span class="nav-group">(.*?)</span>', nav)
    assert groups == NAV_ORDER
    loan = nav[nav.index(">เงินให้กู้<"):nav.index(">จัดหาสินค้ามาจำหน่าย<")]
    assert team_name(0) in loan and team_name(3) in loan
    assert nav.count("(ไม่รองรับ)") == 5  # odd-numbered teams support mem-loan-1.9 only
    assert '<span class="nav-count">10</span>' in nav
    assert len(re.findall(r'class="nav-module[ "]', nav)) == 10


def test_top_menu_marks_the_open_module_as_current(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    client = _client(_app(base, package, root))
    text = _text(client.get("/audit/share/team-02/"))
    nav = text[text.index('<nav class="primary-nav"'):text.index("</nav>")]
    assert '<details class="nav-modules current"' in nav
    current = re.findall(r'<a href="([^"]+)"[^>]*aria-current="page"', nav)
    assert current == ["/audit/share/team-02/"]
    home = _text(client.get("/"))
    home_nav = home[home.index('<nav class="primary-nav"'):home.index("</nav>")]
    assert '<details class="nav-modules"' in home_nav
    assert re.findall(r'<a href="([^"]+)"[^>]*aria-current="page"', home_nav) == ["/"]


def test_ten_modules_answer_concurrent_requests(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    app = _app(base, package, root)

    def visit(i):
        client = _client(app)
        results = []
        for _ in range(5):
            response = client.get(f"/audit/{CATEGORIES[i]}/team-{i:02d}/")
            heading = re.search(r"<h1>(.*?)</h1>", _text(response)).group(1)
            results.append((response.status_code, heading))
        return i, results

    with ThreadPoolExecutor(max_workers=10) as pool:
        outcomes = dict(pool.map(visit, range(10)))
    for i, results in outcomes.items():
        expected = 200 if _supports_synthetic(i) else 409
        assert results == [(expected, team_name(i))] * 5, i


OLD_STYLE_ROUTES = '''
from flask import Blueprint, render_template
blueprint = Blueprint("old_style", __name__, template_folder="templates")

@blueprint.get("/")
def index():
    return render_template("shared/index.html")
'''


def test_shared_template_names_are_reported(team_modules, dataset_factory):
    base, package, add = team_modules
    root, create = dataset_factory
    create()
    for i in (10, 11):
        dest = add(i, "service", routes_source=OLD_STYLE_ROUTES)
        (dest / "templates" / "shared").mkdir()
        (dest / "templates" / "shared" / "index.html").write_text(f"<h1>{team_name(i)}</h1>", encoding="utf-8")
    app = _app(base, package, root)
    registry = app.extensions["cats_module_registry"]
    # Both old-style copies expose templates/ globally: index.html and shared/index.html collide.
    assert len(registry.warnings) == 2
    assert any("'shared/index.html'" in w for w in registry.warnings)
    assert any("'index.html'" in w for w in registry.warnings)
    assert all(w.startswith("team-11-check:") for w in registry.warnings)
    client = _client(app, dataset_id=None)
    # The failure mode the warning is about: the second module gets the first one's page.
    assert team_name(10) in _text(client.get("/audit/service/team-11/"))
    assert "shared/index.html" in _text(client.get("/modules"))


def test_status_page_lists_loaded_disabled_and_broken_modules(team_modules, dataset_factory):
    base, package, add = team_modules
    root, create = dataset_factory
    create()
    add(20, "member", enabled=False)
    add(21, "member", manifest_overrides={"route": "/not-audit/x"})
    app = _app(base, package, root)
    client = _client(app)
    text = _text(client.get("/modules"))
    assert re.search(r"<strong>10</strong><span>เปิดใช้และโหลดสำเร็จ", text)
    assert re.search(r"<strong>1</strong><span>ปิดใช้", text)
    assert re.search(r"<strong>1</strong><span>โหลดไม่สำเร็จ", text)
    assert "Invalid route" in text and team_name(20) in text
    assert text.count(">รองรับ<") == 5 and text.count(">ไม่รองรับ<") == 5
    assert client.get("/audit/member/team-20/").status_code == 404   # disabled → not registered
    assert 'href="/modules"' in text


def test_status_page_without_dataset(team_modules, dataset_factory):
    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    text = _text(_client(_app(base, package, root), dataset_id=None).get("/modules"))
    assert "ยังไม่ได้เลือก Dataset" in text and text.count("ยังไม่เลือก") >= 10


def test_each_copy_reports_its_own_manifest_identity(team_modules, dataset_factory):
    """Results (and future exports) must name the copy's manifest ID/version, not the template's."""
    from core.data_access import AuditContext
    from core.dataset_manager import DatasetManager

    base, package, _ = team_modules
    root, create = dataset_factory
    create()
    app = _app(base, package, root)
    context = AuditContext(DatasetManager(root).get("demo_one"))
    seen = set()
    for i, category in enumerate(CATEGORIES):
        logic = sys.modules[f"{package}.{category}.team_{i:02d}.audit_logic"]
        result = logic.run(context)
        manifest = json.loads((base / category / f"team_{i:02d}" / "manifest.json").read_text(encoding="utf-8"))
        assert (result.module_id, result.module_version) == (manifest["id"], manifest["version"])
        assert (result.module_id, result.module_version) == (f"team-{i:02d}-check", team_version(i))
        seen.add(result.module_id)
    assert len(seen) == 10 and "template-check" not in seen
    # The same identity is what the running page shows for supported datasets.
    client = _client(app)
    for i, category in enumerate(CATEGORIES):
        if _supports_synthetic(i):
            text = _text(client.get(f"/audit/{category}/team-{i:02d}/"))
            assert f"team-{i:02d}-check v{team_version(i)}" in text
