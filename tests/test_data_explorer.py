"""Read-only Data Explorer. Synthetic SQLite snapshots only."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

import pytest

from app import create_app
from core.data_access import AuditContext, MissingSchemaError
from core.data_explorer import (
    DataExplorer, ExplorerInputError, load_verification_status, parse_positive_int,
)
from core.dataset_manager import DatasetManager


def _client(root, dataset_id="demo_one"):
    app = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only"})
    client = app.test_client()
    if dataset_id:
        assert client.post("/datasets/select", data={"dataset_id": dataset_id}).status_code == 302
    return client


def _rows(n):
    return [(f"M{i:04d}", f"Name {i}") for i in range(1, n + 1)]


def _write_verification(folder, **overrides):
    metadata = json.loads((folder / "metadata.json").read_text())
    value = {
        "schema_version": "1", "dataset_id": metadata["dataset_id"], "snapshot_id": metadata["snapshot_id"],
        "computed_snapshot_hash": metadata["snapshot_id"],
        "checked_at": "2026-12-10T01:00:00+00:00", "technical_status": "passed",
        "checks": [{"id": "row_counts", "status": "passed", "message": "ok"}],
    }
    value.update(overrides)
    (folder / "verification.json").write_text(json.dumps(value), encoding="utf-8")


def _sha(folder):
    return hashlib.sha256((folder / "audit.sqlite").read_bytes()).hexdigest()


# --- verification status -----------------------------------------------------

def test_verification_states(dataset_factory):
    root, create = dataset_factory
    folder = create()
    dataset = DatasetManager(root).get("demo_one")
    assert load_verification_status(dataset).state == "not_verified"
    _write_verification(folder)
    assert load_verification_status(dataset).state == "passed"
    _write_verification(folder, technical_status="failed",
                        checks=[{"id": "snapshot_hash", "status": "failed", "message": "x"}])
    status = load_verification_status(dataset)
    assert status.state == "failed" and status.failed_checks == ("snapshot_hash",)
    _write_verification(folder, snapshot_id="an-older-snapshot")
    assert load_verification_status(dataset).state == "stale"
    _write_verification(folder, dataset_id="another_one")
    assert load_verification_status(dataset).state == "stale"
    (folder / "verification.json").write_text("{broken", encoding="utf-8")
    assert load_verification_status(dataset).state == "invalid"
    _write_verification(folder, computed_snapshot_hash="0" * 64)
    assert load_verification_status(dataset).state == "invalid"


@pytest.mark.parametrize("overrides", [
    {"checks": [{"id": "row_counts", "status": "skipped", "message": "x"}]},   # passed but a check skipped
    {"checks": [{"id": "row_counts", "status": "failed", "message": "x"}]},    # passed but a check failed
    {"checks": []},
    {"checks": [{"status": "passed"}]},
    {"checks": [{"id": "row_counts", "status": "maybe", "message": "x"}]},
    {"schema_version": "2"},
    {"technical_status": "approved"},
])
def test_inconsistent_reports_are_invalid_not_passed(dataset_factory, overrides):
    root, create = dataset_factory
    folder = create()
    _write_verification(folder, **overrides)
    assert load_verification_status(DatasetManager(root).get("demo_one")).state == "invalid"
    text = _client(root).get("/explore").get_data(as_text=True)
    assert "อ่านผลตรวจไม่ได้" in text and "ผ่านการตรวจทางเทคนิค" not in text


def test_symlinked_verification_is_invalid(dataset_factory, tmp_path):
    root, create = dataset_factory
    folder = create()
    _write_verification(folder)
    outside = tmp_path / "outside.json"
    outside.write_text((folder / "verification.json").read_text())
    (folder / "verification.json").unlink()
    (folder / "verification.json").symlink_to(outside)
    assert load_verification_status(DatasetManager(root).get("demo_one")).state == "invalid"


def _html(response):
    return response.get_data(as_text=True)


GREEN = "ผ่านการตรวจทางเทคนิค"
NOT_CONFIRMED = "ผลตรวจเดิมไม่ยืนยันสภาพไฟล์ปัจจุบัน"


def test_real_verifier_output_is_shown_as_passed(imported_dataset):
    from importers.foxpro.verify import verify_dataset
    root, folder = imported_dataset()
    assert verify_dataset("verify_ok", root)["technical_status"] == "passed"
    assert load_verification_status(DatasetManager(root).get("verify_ok")).state == "passed"
    response = _client(root, "verify_ok").get("/explore")
    assert response.status_code == 200
    assert GREEN in _html(response) and NOT_CONFIRMED not in _html(response)


def test_rows_changed_after_verification_drop_green_status(imported_dataset):
    from importers.foxpro.verify import verify_dataset
    root, folder = imported_dataset()
    verify_dataset("verify_ok", root)
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('INSERT INTO "MEMBERS" VALUES (?, ?)', ("X", "Y"))
    response = _client(root, "verify_ok").get("/explore")
    text = _html(response)
    assert response.status_code == 200          # structure intact; still open for analysis
    assert "(ไม่ตรง)" in text and "จำนวนแถวไม่ตรง" in text
    assert GREEN not in text and NOT_CONFIRMED in text and "เดิมระบุว่าผ่าน" in text


def test_zero_byte_sqlite_is_a_table_mismatch_not_an_empty_dataset(imported_dataset):
    from importers.foxpro.verify import verify_dataset
    root, folder = imported_dataset()
    verify_dataset("verify_ok", root)
    (folder / "audit.sqlite").write_bytes(b"")
    client = _client(root, "verify_ok")
    response = client.get("/explore")
    text = _html(response)
    assert response.status_code == 503
    assert "ไม่มีตาราง" not in text.replace("ไม่มีใน SQLite", "")  # never claims "no tables"
    assert "ตารางใน SQLite ไม่ตรงกับ metadata.json" in text
    assert "EMPTYTAB" in text and "MEMBERS" in text and "ไม่มีใน SQLite" in text
    assert GREEN not in text and NOT_CONFIRMED in text
    assert str(folder) not in text
    assert (folder / "audit.sqlite").stat().st_size == 0   # page never writes the file
    # A table that metadata lists but the damaged file lacks: still the file-state 503, not 404.
    response = client.get("/explore?table=MEMBERS")
    assert response.status_code == 503
    assert "ไม่พบตารางนี้ใน Dataset" in _html(response) and GREEN not in _html(response)
    for url in ("/explore?table=NOT_ANYWHERE", "/explore?table=MEMBERS&page=abc"):
        assert client.get(url).status_code == 503, url


def test_unknown_table_in_consistent_dataset_is_still_404(imported_dataset):
    root, _ = imported_dataset()
    client = _client(root, "verify_ok")
    assert client.get("/explore").status_code == 200
    response = client.get("/explore?table=NOT_ANYWHERE")
    assert response.status_code == 404
    assert "ไม่พบตารางนี้ใน Dataset" in _html(response)
    assert client.get("/explore?table=MEMBERS&page=abc").status_code == 400


def test_page_read_failure_after_table_list_drops_green_status(dataset_factory, monkeypatch):
    # Table list readable, but reading the rows fails (e.g. a damaged overflow page).
    root, create = dataset_factory
    folder = create()
    _write_verification(folder)
    client = _client(root)

    def broken_page(self, *args, **kwargs):
        raise sqlite3.DatabaseError("database disk image is malformed")

    monkeypatch.setattr(DataExplorer, "page", broken_page)
    response = client.get("/explore?table=DEMO_MEMBERS")
    text = _html(response)
    assert response.status_code == 503
    assert "ไม่สามารถอ่าน SQLite" in text and NOT_CONFIRMED in text
    assert GREEN not in text and 'class="badge success"' not in text


def test_extra_sqlite_table_is_a_mismatch_but_still_browsable(imported_dataset):
    root, folder = imported_dataset()
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('CREATE TABLE "INTRUDER" ("X" TEXT)')
    _write_verification(folder)
    client = _client(root, "verify_ok")
    text = _html(client.get("/explore"))
    assert "ไม่มีใน metadata: INTRUDER" in " ".join(re.sub(r"<[^>]+>", " ", text).split())
    assert GREEN not in text
    response = client.get("/explore?table=MEMBERS")
    assert response.status_code == 503
    assert "M001" in _html(response)            # rows still shown for root-cause analysis


def test_valid_empty_dataset_opens_normally_with_green_status(dataset_factory):
    root, create = dataset_factory
    folder = create("empty_ok")
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('DROP TABLE "DEMO_MEMBERS"')
    metadata = json.loads((folder / "metadata.json").read_text())
    metadata["tables"] = {}
    (folder / "metadata.json").write_text(json.dumps(metadata))
    _write_verification(folder)
    response = _client(root, "empty_ok").get("/explore")
    text = _html(response)
    assert response.status_code == 200
    assert "Dataset นี้ไม่มีตาราง" in text
    assert GREEN in text and NOT_CONFIRMED not in text


def test_unreadable_sqlite_503_page_has_no_green_status(dataset_factory):
    root, create = dataset_factory
    folder = create()
    _write_verification(folder)
    client = _client(root)
    assert GREEN in _html(client.get("/explore"))
    (folder / "audit.sqlite").write_bytes(b"not a SQLite database" * 50)
    for url in ("/explore", "/explore?table=DEMO_MEMBERS"):
        response = client.get(url)
        text = _html(response)
        assert response.status_code == 503, url
        assert GREEN not in text and 'class="badge success"' not in text
        assert NOT_CONFIRMED in text and "อ่าน SQLite ปัจจุบันไม่ได้" in text and "เดิมระบุว่าผ่าน" in text
        assert "ยอดบัญชี/ยอดควบคุมยังรอยืนยัน" in text


@pytest.mark.skipif(os.environ.get("CATS_INNER_PYTEST") == "1", reason="avoid recursion")
@pytest.mark.parametrize("mode", ["prepend", "importlib"])
def test_suites_pass_in_both_import_modes(mode):
    root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--import-mode={mode}",
         "tests/test_data_explorer.py", "tests/test_foxpro_verify.py"],
        cwd=root, env={**os.environ, "CATS_INNER_PYTEST": "1"}, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]


def test_explore_page_shows_status_warnings(dataset_factory):
    root, create = dataset_factory
    folder = create()
    client = _client(root)
    text = client.get("/explore").get_data(as_text=True)
    assert "ยังไม่ได้ตรวจ" in text and "ยอดบัญชี/ยอดควบคุมยังรอยืนยัน" in text
    assert "DEMO_MEMBERS" in text
    _write_verification(folder, technical_status="failed")
    page = client.get("/explore?table=DEMO_MEMBERS")
    assert page.status_code == 200  # still open for root-cause analysis
    assert "ผลตรวจไม่ผ่าน" in page.get_data(as_text=True)
    _write_verification(folder, snapshot_id="old")
    assert "ผลตรวจเก่า" in client.get("/explore").get_data(as_text=True)
    _write_verification(folder)
    text = client.get("/explore").get_data(as_text=True)
    assert "ผ่านการตรวจทางเทคนิค" in text and "ยอดบัญชี/ยอดควบคุมยังรอยืนยัน" in text


def test_explore_without_selection_and_navigation(dataset_factory):
    root, create = dataset_factory
    create()
    client = _client(root, dataset_id=None)
    page = client.get("/explore")
    assert page.status_code == 200
    assert "ยังไม่ได้เลือกชุดข้อมูล" in page.get_data(as_text=True)
    assert 'href="/explore"' in client.get("/").get_data(as_text=True)
    assert "ยังไม่ตรวจ" in client.get("/datasets").get_data(as_text=True)


def _section(text, start_marker, end_marker):
    start = text.index(start_marker)
    return text[start:text.index(end_marker, start)]


def test_layout_has_top_nav_table_list_left_and_details_right(dataset_factory):
    root, create = dataset_factory
    create(rows=_rows(2))
    client = _client(root)
    initial = client.get("/explore").get_data(as_text=True)
    assert '<nav class="primary-nav"' in initial and 'class="sidebar"' not in initial
    assert 'aria-current="page">สำรวจข้อมูล</a>' in initial
    sidebar = _section(initial, '<aside class="explorer-sidebar"', "</aside>")
    assert 'id="explorer-table-search"' in sidebar and 'data-explorer-table="DEMO_MEMBERS"' in sidebar
    assert "เลือกตารางเพื่อดูรายละเอียด" in initial            # empty state on the right

    selected = client.get("/explore?table=DEMO_MEMBERS").get_data(as_text=True)
    assert 'href="/explore?table=DEMO_MEMBERS#table-detail"' in selected
    selected_sidebar = _section(selected, '<aside class="explorer-sidebar"', "</aside>")
    assert 'class="explorer-table-link active"' in selected_sidebar and 'aria-current="page"' in selected_sidebar
    order = [selected.index(marker) for marker in (
        'class="explorer-sidebar"', 'class="explorer-main"', 'id="table-detail"', "ฟิลด์และชนิดข้อมูล", "ตัวอย่างข้อมูล</summary>")]
    assert order == sorted(order)
    assert '<details class="panel explorer-panel" open>\n  <summary>ตัวอย่างข้อมูล' in selected   # rows open, fields collapsed


def test_sidebar_groups_tables_and_opens_the_group_of_the_selected_table(dataset_factory):
    root, _, _ = _explorer_with_table(
        dataset_factory, 'CREATE TABLE "ZZ_EMPTY" ("A" TEXT)', [], 'INSERT INTO "ZZ_EMPTY" VALUES (?)')
    client = _client(root)
    text = client.get("/explore").get_data(as_text=True)
    populated = _section(text, "มีข้อมูล", "</details>")
    empty_group = text[text.rindex("<details", 0, text.index("ตารางว่าง")):]
    assert "DEMO_MEMBERS" in populated and "ZZ_EMPTY" not in populated
    assert empty_group.startswith('<details class="explorer-table-group">')        # closed by default
    text = client.get("/explore?table=ZZ_EMPTY").get_data(as_text=True)
    empty_group = text[text.rindex("<details", 0, text.index("ตารางว่าง")):]
    assert empty_group.startswith('<details class="explorer-table-group" open>')   # selected table stays visible


def test_switcher_lists_every_table_so_narrow_screens_need_not_scroll_back(dataset_factory):
    root, _, _ = _explorer_with_table(
        dataset_factory, 'CREATE TABLE "ZZ_EMPTY" ("A" TEXT)', [], 'INSERT INTO "ZZ_EMPTY" VALUES (?)')
    text = _client(root).get("/explore?table=DEMO_MEMBERS").get_data(as_text=True)
    switcher = _section(text, "data-explorer-switcher", "</form>")
    assert 'action="/explore#table-detail"' in text
    assert '<option value="DEMO_MEMBERS" selected>' in switcher and '<option value="ZZ_EMPTY">ZZ_EMPTY (ว่าง)' in switcher


def test_pager_and_filter_keep_table_filter_and_jump_to_details(dataset_factory):
    root, create = dataset_factory
    create(rows=[(f"M{i:03d}", "match" if i % 2 else "other") for i in range(1, 81)])
    client = _client(root)
    text = client.get("/explore?table=DEMO_MEMBERS&field=NAME&q=match&page_size=25").get_data(as_text=True)
    assert "แสดงแถว 1–25 จาก 40" in text and "หน้า 1 / 2" in text
    [next_link] = set(re.findall(r'href="(/explore\?[^"]*)">ถัดไป', text))
    assert all(part in next_link for part in ("table=DEMO_MEMBERS", "page=2", "field=NAME", "q=match", "page_size=25"))
    assert next_link.endswith("#table-detail")
    assert "ล้างตัวกรอง" in text
    text = client.get("/explore?table=DEMO_MEMBERS&field=NAME&q=match&page_size=25&page=2").get_data(as_text=True)
    assert "แสดงแถว 26–40 จาก 40" in text and "ถัดไป →" not in text and "← ก่อนหน้า" in text


def test_status_warning_is_always_visible_not_collapsible(dataset_factory):
    root, create = dataset_factory
    folder = create()
    client = _client(root)
    text = client.get("/explore").get_data(as_text=True)
    status = _section(text, 'class="panel explorer-status', "</section>")
    assert "<details" not in status and "ยังไม่ได้ตรวจ" in status and "tone-warning" in status
    _write_verification(folder)
    status = _section(client.get("/explore").get_data(as_text=True), 'class="panel explorer-status', "</section>")
    assert "tone-success" in status and GREEN in status and "ยอดบัญชี/ยอดควบคุมยังรอยืนยัน" in status


def test_missing_tables_are_listed_in_sidebar_on_file_problem(imported_dataset):
    root, folder = imported_dataset()
    (folder / "audit.sqlite").write_bytes(b"")
    response = _client(root, "verify_ok").get("/explore?table=MEMBERS")
    text = _html(response)
    assert response.status_code == 503
    status = _section(text, 'class="panel explorer-status', "</section>")
    assert "tone-danger" in status and NOT_CONFIRMED in status
    sidebar = _section(text, '<aside class="explorer-sidebar"', "</aside>")
    assert "ไม่มีใน SQLite" in sidebar and 'data-explorer-table="MEMBERS"' in sidebar


# --- schema, pagination and input validation ---------------------------------

def test_columns_and_table_counts(dataset_factory):
    root, create = dataset_factory
    create(rows=_rows(3))
    explorer = DataExplorer(AuditContext(DatasetManager(root).get("demo_one")))
    [summary] = explorer.tables()
    assert (summary.name, summary.row_count, summary.metadata_count) == ("DEMO_MEMBERS", 3, 3)
    assert [(c.name, c.declared_type) for c in explorer.columns("DEMO_MEMBERS")] == [("MEMBER_CODE", "TEXT"), ("NAME", "TEXT")]
    with pytest.raises(MissingSchemaError):
        explorer.columns("NOPE")


def test_pagination_defaults_cap_and_bounds(dataset_factory):
    root, create = dataset_factory
    create(rows=_rows(120))
    explorer = DataExplorer(AuditContext(DatasetManager(root).get("demo_one")))
    first = explorer.page("DEMO_MEMBERS")
    assert first.page_size == 50 and len(first.rows) == 50 and first.page_count == 3
    assert first.rows[0] == ["M0001", "Name 1"] and first.row_ids[0] == 1
    third = explorer.page("DEMO_MEMBERS", page=3)
    assert len(third.rows) == 20 and third.rows[-1][0] == "M0120"
    capped = explorer.page("DEMO_MEMBERS", page_size=1000)
    assert capped.page_size == 100 and len(capped.rows) == 100
    beyond = explorer.page("DEMO_MEMBERS", page=999)
    assert beyond.page == 3 and beyond.notes
    with pytest.raises(ExplorerInputError):
        explorer.page("DEMO_MEMBERS", page=0)


def test_page_never_fetches_more_than_page_size(dataset_factory, monkeypatch):
    root, create = dataset_factory
    create(rows=_rows(300))
    calls = []
    original = AuditContext.query

    def spy(self, sql, params=None, limit=1000):
        calls.append((sql, limit))
        return original(self, sql, params, limit)

    monkeypatch.setattr(AuditContext, "query", spy)
    explorer = DataExplorer(AuditContext(DatasetManager(root).get("demo_one")))
    explorer.page("DEMO_MEMBERS", page_size=100)
    row_queries = [(sql, limit) for sql, limit in calls if "LIMIT ? OFFSET ?" in sql]
    assert row_queries and all(limit <= 100 for _, limit in row_queries)


@pytest.mark.parametrize("raw", ["abc", "-1", "0", "1.5", "１", "9" * 12, " 2"])
def test_parse_positive_int_rejects_malformed(raw):
    with pytest.raises(ExplorerInputError):
        parse_positive_int(raw, 1, "page")


def test_web_pagination_and_bad_numbers(dataset_factory):
    root, create = dataset_factory
    create(rows=_rows(120))
    client = _client(root)
    text = client.get("/explore?table=DEMO_MEMBERS").get_data(as_text=True)
    assert "M0050" in text and "M0051" not in text and "หน้า 1 / 3" in text
    text = client.get("/explore?table=DEMO_MEMBERS&page=2&page_size=100").get_data(as_text=True)
    assert "M0101" in text and "M0100" not in text
    text = client.get("/explore?table=DEMO_MEMBERS&page_size=5000").get_data(as_text=True)
    assert "M0100" in text and "M0101" not in text
    for query in ("page=abc", "page=0", "page=-3", "page_size=1e9"):
        response = client.get(f"/explore?table=DEMO_MEMBERS&{query}")
        assert response.status_code == 400, query


def test_unknown_and_malicious_table_names(dataset_factory):
    root, create = dataset_factory
    folder = create()
    before = _sha(folder)
    client = _client(root)
    for name in ("NOPE", 'DEMO_MEMBERS"; DROP TABLE "DEMO_MEMBERS"; --', "sqlite_master", "DEMO_MEMBERS UNION SELECT 1,2"):
        response = client.get("/explore", query_string={"table": name})
        assert response.status_code == 404, name
        assert "ไม่พบตารางนี้" in response.get_data(as_text=True)
    assert _sha(folder) == before
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        assert conn.execute('SELECT COUNT(*) FROM "DEMO_MEMBERS"').fetchone()[0] == 2


def test_filter_is_literal_bound_and_validated(dataset_factory):
    root, create = dataset_factory
    folder = create(rows=[("M001", "Alpha"), ("M002", "100% match"), ("M003", "a_b"), ("M004", None)])
    before = _sha(folder)
    explorer = DataExplorer(AuditContext(DatasetManager(root).get("demo_one")))
    assert [r[0] for r in explorer.page("DEMO_MEMBERS", filter_field="NAME", filter_value="Alp").rows] == ["M001"]
    assert [r[0] for r in explorer.page("DEMO_MEMBERS", filter_field="NAME", filter_value="%").rows] == ["M002"]
    assert [r[0] for r in explorer.page("DEMO_MEMBERS", filter_field="NAME", filter_value="_").rows] == ["M003"]
    injected = explorer.page("DEMO_MEMBERS", filter_field="NAME", filter_value="' OR 1=1; DROP TABLE DEMO_MEMBERS; --")
    assert injected.total_rows == 0 and injected.rows == []
    with pytest.raises(MissingSchemaError):
        explorer.page("DEMO_MEMBERS", filter_field='NAME") OR 1=1 --', filter_value="x")
    with pytest.raises(ExplorerInputError):
        explorer.page("DEMO_MEMBERS", filter_field="NAME", filter_value="x" * 101)
    with pytest.raises(ExplorerInputError):
        explorer.page("DEMO_MEMBERS", filter_field=None, filter_value="x")
    assert _sha(folder) == before

    client = _client(root)
    response = client.get("/explore", query_string={"table": "DEMO_MEMBERS", "field": "BAD; --", "q": "x"})
    assert response.status_code == 400
    response = client.get("/explore", query_string={"table": "DEMO_MEMBERS", "field": "NAME", "q": "<script>alert(1)</script>"})
    assert response.status_code == 200
    assert "<script>alert(1)</script>" not in response.get_data(as_text=True)
    assert client.get("/explore", query_string={"table": "DEMO_MEMBERS", "q": "x"}).status_code == 400


def test_empty_table_and_no_tables(dataset_factory):
    root, create = dataset_factory
    create(rows=[])
    client = _client(root)
    response = client.get("/explore?table=DEMO_MEMBERS")
    assert response.status_code == 200
    assert "ไม่มีข้อมูลในตาราง" in response.get_data(as_text=True)

    folder = create("no_tables")
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('DROP TABLE "DEMO_MEMBERS"')
    metadata = json.loads((folder / "metadata.json").read_text())
    metadata["tables"] = {}
    (folder / "metadata.json").write_text(json.dumps(metadata))
    client = _client(root, "no_tables")
    response = client.get("/explore")
    assert response.status_code == 200
    assert "Dataset นี้ไม่มีตาราง" in response.get_data(as_text=True)


def test_corrupt_sqlite_shows_readable_error(dataset_factory):
    root, create = dataset_factory
    folder = create()
    client = _client(root)
    (folder / "audit.sqlite").write_bytes(b"not a SQLite database")
    response = client.get("/explore")
    text = response.get_data(as_text=True)
    assert response.status_code == 503
    assert "ไม่สามารถอ่าน SQLite" in text
    assert "ไม่มีตาราง" not in text          # must not claim the dataset is empty
    assert "ยอดบัญชี/ยอดควบคุมยังรอยืนยัน" in text
    assert str(folder) not in text
    response = client.get("/explore?table=DEMO_MEMBERS&page=2")
    assert response.status_code == 503
    assert "ไม่สามารถอ่าน SQLite" in response.get_data(as_text=True)


def test_cells_are_truncated_and_blobs_summarised(dataset_factory):
    root, create = dataset_factory
    folder = create(rows=[("M001", "x" * 500)])
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('CREATE TABLE "BLOBS" ("DATA" BLOB)')
        conn.execute('INSERT INTO "BLOBS" VALUES (?)', (b"\x00\x01\x02",))
    explorer = DataExplorer(AuditContext(DatasetManager(root).get("demo_one")))
    assert len(explorer.page("DEMO_MEMBERS").rows[0][1]) == 201
    assert explorer.page("BLOBS").rows[0][0] == "<BLOB 3 bytes>"
    [blobs, members] = explorer.tables()
    assert blobs.metadata_count is None and members.count_matches_metadata


# --- rowid shadowed by a real column ------------------------------------------

def _explorer_with_table(dataset_factory, ddl, rows, insert):
    root, create = dataset_factory
    folder = create()
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute(ddl)
        conn.executemany(insert, rows)
        table = re.search(r'CREATE TABLE "([^"]+)"', ddl).group(1)
    # Keep metadata consistent with SQLite, otherwise /explore correctly answers 503 (table mismatch).
    metadata = json.loads((folder / "metadata.json").read_text())
    metadata["tables"][table] = len(rows)
    (folder / "metadata.json").write_text(json.dumps(metadata))
    return root, folder, DataExplorer(AuditContext(DatasetManager(root).get("demo_one")))


@pytest.mark.parametrize("column", ["rowid", "ROWID", "Oid"])
def test_column_named_like_rowid_keeps_true_row_ids_and_order(dataset_factory, column):
    root, folder, explorer = _explorer_with_table(
        dataset_factory, f'CREATE TABLE "SHADOW" ("{column}" TEXT, "NAME" TEXT)',
        [("Z", "first"), ("A", "second"), ("M", "third")], 'INSERT INTO "SHADOW" VALUES (?, ?)',
    )
    first = explorer.page("SHADOW", page_size=2)
    second = explorer.page("SHADOW", page=2, page_size=2)
    assert first.row_ids == [1, 2] and second.row_ids == [3]
    assert [r[0] for r in first.rows + second.rows] == ["Z", "A", "M"]   # insertion order, not column order
    assert first.row_id_alias != column.casefold() and first.row_id_alias in ("rowid", "_rowid_", "oid")
    filtered = explorer.page("SHADOW", filter_field="NAME", filter_value="ir")
    assert filtered.row_ids == [1, 3]


def test_all_rowid_aliases_shadowed_pages_without_ids(dataset_factory):
    rows = [(f"r{i}", f"u{i}", f"o{i}", f"N{i:02d}") for i in (5, 1, 4, 2, 3)]
    root, folder, explorer = _explorer_with_table(
        dataset_factory, 'CREATE TABLE "ALL3" ("rowid" TEXT, "_rowid_" TEXT, "oid" TEXT, "NAME" TEXT)',
        rows, 'INSERT INTO "ALL3" VALUES (?, ?, ?, ?)',
    )
    pages = [explorer.page("ALL3", page=p, page_size=2) for p in (1, 2, 3)]
    seen = [r[3] for page in pages for r in page.rows]
    assert sorted(seen) == sorted(r[3] for r in rows) and len(seen) == 5   # every row exactly once
    assert all(page.row_id_alias is None and page.notes for page in pages)
    response = _client(root).get("/explore?table=ALL3")
    assert response.status_code == 200
    assert "ระบุแถวด้วย rowid ไม่ได้" in response.get_data(as_text=True)


def test_without_rowid_table_opens_and_pages_by_primary_key(dataset_factory):
    keys = ["k05", "k01", "k04", "k02", "k03"]
    root, folder, explorer = _explorer_with_table(
        dataset_factory, 'CREATE TABLE "NOROWID" ("K" TEXT PRIMARY KEY, "V" TEXT) WITHOUT ROWID',
        [(k, "v") for k in keys], 'INSERT INTO "NOROWID" VALUES (?, ?)',
    )
    pages = [explorer.page("NOROWID", page=p, page_size=2) for p in (1, 2, 3)]
    assert [r[0] for page in pages for r in page.rows] == sorted(keys)
    response = _client(root).get("/explore?table=NOROWID")
    assert response.status_code == 200          # previously failed as "cannot read SQLite"
    assert "ระบุแถวด้วย rowid ไม่ได้" in response.get_data(as_text=True)


def test_web_page_marks_alternate_rowid_alias(dataset_factory):
    root, folder, _ = _explorer_with_table(
        dataset_factory, 'CREATE TABLE "SHADOW" ("rowid" TEXT, "NAME" TEXT)',
        [("Z", "x")], 'INSERT INTO "SHADOW" VALUES (?, ?)',
    )
    response = _client(root).get("/explore?table=SHADOW")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "(_rowid_)" in text and "<td>1</td>" in text
