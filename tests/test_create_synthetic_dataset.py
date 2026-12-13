"""Synthetic training Dataset generator: generated values only, opens in the app, writes under the data root."""

import json
import os
import sqlite3

import pytest

from app import create_app
from scripts import create_synthetic_dataset as syn


@pytest.fixture(autouse=True)
def data_root(tmp_path, monkeypatch):
    """The app data root (local_data) for each test; the generator must stay inside it."""
    root = tmp_path / "local_data"
    monkeypatch.setattr(syn.config, "DATA_ROOT", root)
    monkeypatch.setattr(syn.config, "DATASETS_ROOT", root / "datasets")
    return root


def _rows(folder, table):
    with sqlite3.connect(f"file:{folder / 'audit.sqlite'}?mode=ro", uri=True) as connection:
        return connection.execute(f'SELECT * FROM "{table}"').fetchall()


def test_tables_are_deterministic_and_clearly_synthetic():
    first, again, other = syn.build_tables(50, seed=7), syn.build_tables(50, seed=7), syn.build_tables(50, seed=8)
    assert {name: t.records for name, t in first.items()} == {name: t.records for name, t in again.items()}
    assert first["SYN_LOAN"].records != other["SYN_LOAN"].records
    for name, table in first.items():
        assert name.startswith("SYN_")
        assert all(f.name.startswith("SYN_") for f in table.fields)
    members = first["SYN_MEMBER"].records
    assert len(members) == 50 and all(r["SYN_NAME"].startswith("สมาชิกสังเคราะห์") for r in members)
    member_ids = {r["SYN_MEMID"] for r in members}
    assert all(r["SYN_MEMID"] in member_ids for r in first["SYN_LOAN"].records)
    loan_ids = {r["SYN_LOANID"] for r in first["SYN_LOAN"].records}
    assert all(r["SYN_LOANID"] in loan_ids for r in first["SYN_PAYMNT"].records)


def test_member_count_is_bounded():
    for bad in (0, 9, 5001):
        try:
            syn.build_tables(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


def test_created_dataset_is_labelled_synthetic_and_passes_verification(tmp_path):
    root = tmp_path / "local_data" / "datasets"
    folder, report = syn.create_synthetic_dataset(root, "synthetic_demo", members=40, seed=3)
    assert report["technical_status"] == "passed"
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["source_system"] == "synthetic-demo"
    assert metadata["data_classification"] == "synthetic"
    assert metadata["synthetic_generator"] == syn.GENERATOR and metadata["generator_seed"] == 3
    assert "ไม่ใช่ข้อมูลจริง" in metadata["display_name"]
    expected = syn.build_tables(40, seed=3)
    assert metadata["tables"] == {name: len(t.records) for name, t in expected.items()}
    log = json.loads((folder / "import_log.json").read_text(encoding="utf-8"))
    member_log = next(t for t in log["tables"] if t["table"] == "SYN_MEMBER")
    assert member_log["deleted"] == 1 and member_log["imported"] == 40
    # blanks exist so the sample completeness module has exceptions to show
    assert any(row[2] == "" for row in _rows(folder, "SYN_MEMBER"))
    assert sorted(p.name for p in root.iterdir()) == ["synthetic_demo"]


def test_cli_writes_only_under_data_root_and_never_overwrites(tmp_path, data_root, capsys):
    assert syn.main(["--members", "20"]) == 0
    assert (data_root / "datasets" / "synthetic_demo" / "verification.json").is_file()
    out = capsys.readouterr().out
    assert "passed" in out and str(tmp_path) not in out
    assert syn.main(["--members", "20"]) == 1                      # same ID is refused, not overwritten
    assert syn.main(["--dataset-id", "other", "--output-root", str(tmp_path / "elsewhere")]) == 1
    assert not (tmp_path / "elsewhere").exists()
    assert syn.main(["--dataset-id", "Bad ID"]) == 1


def test_app_opens_explorer_sample_module_and_export(tmp_path):
    root = tmp_path / "local_data" / "datasets"
    syn.create_synthetic_dataset(root, "synthetic_demo", members=30, seed=1)
    client = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only"}).test_client()
    assert "synthetic_demo" in client.get("/datasets").get_data(as_text=True)
    client.post("/datasets/select", data={"dataset_id": "synthetic_demo"})
    assert "SYN_MEMBER" in client.get("/explore").get_data(as_text=True)
    assert "SYN_AMOUNT" in client.get("/explore?table=SYN_LOAN").get_data(as_text=True)
    page = client.get("/audit/sample/completeness/?table=SYN_MEMBER&field=SYN_GROUP")
    assert page.status_code == 200
    export = client.get("/audit/sample/completeness/export",
                        query_string={"table": "SYN_MEMBER", "field": "SYN_GROUP", "format": "csv"})
    assert export.status_code == 200 and export.mimetype == "text/csv"


def test_function_refuses_output_outside_data_root_before_writing(tmp_path, data_root):
    outside = tmp_path / "elsewhere" / "datasets"
    with pytest.raises(syn.OutputOutsideDataRoot):
        syn.create_synthetic_dataset(outside, "synthetic_demo", members=10)
    assert not outside.exists() and not (tmp_path / "elsewhere").exists()
    with pytest.raises(syn.OutputOutsideDataRoot):                      # ".." cannot climb out
        syn.create_synthetic_dataset(data_root / ".." / "escape", "synthetic_demo", members=10)
    assert not (tmp_path / "escape").exists()


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="symlinks unavailable")
def test_function_refuses_symlink_that_points_outside(tmp_path, data_root):
    target = tmp_path / "outside_target"
    target.mkdir()
    data_root.mkdir(parents=True)
    link = data_root / "datasets"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("cannot create symlink here")
    with pytest.raises(syn.OutputOutsideDataRoot):
        syn.create_synthetic_dataset(link, "synthetic_demo", members=10)
    assert list(target.iterdir()) == []
