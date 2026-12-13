import json
import sqlite3

import pytest
from flask import Blueprint, Flask

from app import create_app
from core.data_access import MissingSchemaError, get_audit_context
from core.dataset_manager import DatasetManager
from core.module_registry import ModuleRegistry


def test_dataset_manager_only_lists_complete_ready_snapshots(dataset_factory):
    root, create = dataset_factory
    create("ready_one")
    create("failed_one", status="failed")
    missing = create("missing_file")
    (missing / "audit.sqlite").unlink()
    manager = DatasetManager(root)
    assert [item.dataset_id for item in manager.list_ready()] == ["ready_one"]
    assert manager.get("../ready_one") is None
    metadata_path = root / "ready_one" / "metadata.json"
    metadata = json.loads(metadata_path.read_text())
    metadata["dataset_id"] = "different"
    metadata_path.write_text(json.dumps(metadata))
    assert manager.get("ready_one") is None


def test_data_access_is_read_only_and_validates_identifiers(dataset_factory):
    root, create = dataset_factory
    create()
    context = get_audit_context(DatasetManager(root), "demo_one")
    assert context.query('SELECT COUNT(*) AS n FROM "DEMO_MEMBERS"')[0]["n"] == 2
    context.require_fields({"DEMO_MEMBERS": ["NAME"]})
    with pytest.raises(MissingSchemaError):
        context.quote_field("DEMO_MEMBERS", 'NAME"; DROP TABLE DEMO_MEMBERS; --')
    for statement, values in (
        ('UPDATE "DEMO_MEMBERS" SET "NAME" = ?', ("changed",)),
        ('INSERT INTO "DEMO_MEMBERS" ("MEMBER_CODE", "NAME") VALUES (?, ?)', ("M003", "New")),
        ('DELETE FROM "DEMO_MEMBERS" WHERE "MEMBER_CODE" = ?', ("M001",)),
    ):
        with pytest.raises(sqlite3.OperationalError):
            context.query(statement, values)
    assert context.query('SELECT "NAME" FROM "DEMO_MEMBERS" WHERE "MEMBER_CODE" = ?', ("M001",))[0]["NAME"] == "Sample One"


def test_local_web_selection_switch_and_technical_module(dataset_factory):
    root, create = dataset_factory
    create("demo_one", [("M001", "A"), ("M002", "")])
    create("demo_two", [("M003", "B"), ("M004", "C")])
    app = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only"})
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert b"sample-completeness" not in client.get("/").data  # UI uses user-facing title.
    assert client.post("/datasets/select", data={"dataset_id": "../demo_one"}).status_code == 400
    assert client.post("/datasets/select", data={"dataset_id": "demo_one"}).status_code == 302
    page = client.get("/audit/sample/completeness/?table=DEMO_MEMBERS&field=NAME")
    assert page.status_code == 200
    assert b"completed_with_exception" in page.data
    assert b"snapshot-demo_one" in page.data
    assert client.post("/datasets/select", data={"dataset_id": "demo_two"}).status_code == 302
    page = client.get("/audit/sample/completeness/?table=DEMO_MEMBERS&field=NAME")
    assert b"completed_no_exception" in page.data
    assert b"snapshot-demo_two" in page.data


def test_empty_dataset_is_insufficient_data(dataset_factory):
    root, create = dataset_factory
    create(rows=[])
    app = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only"})
    client = app.test_client()
    client.post("/datasets/select", data={"dataset_id": "demo_one"})
    page = client.get("/audit/sample/completeness/?table=DEMO_MEMBERS&field=NAME")
    assert b"insufficient_data" in page.data


def test_module_refuses_unsupported_source(dataset_factory):
    root, create = dataset_factory
    folder = create()
    metadata_path = folder / "metadata.json"
    metadata = json.loads(metadata_path.read_text())
    metadata["source_system"] = "another-system"
    metadata_path.write_text(json.dumps(metadata))
    app = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only"})
    client = app.test_client()
    client.post("/datasets/select", data={"dataset_id": "demo_one"})
    page = client.get("/audit/sample/completeness/?table=DEMO_MEMBERS&field=NAME")
    assert page.status_code == 409  # blocked centrally by the registry before the module runs
    assert "ไม่รองรับระบบต้นทาง" in page.get_data(as_text=True)
    assert "completed_with_exception" not in page.get_data(as_text=True)


def test_registry_rejects_duplicate_route_and_survives_broken_module(tmp_path, monkeypatch):
    root = tmp_path / "audit_modules"
    for name, module_id, route in (
        ("one", "module-one", "/audit/demo/shared"),
        ("two", "module-two", "/audit/demo/shared"),
        ("broken", "broken-one", "/audit/demo/broken"),
    ):
        folder = root / name
        folder.mkdir(parents=True)
        (folder / "manifest.json").write_text(json.dumps({
            "id": module_id, "name": name, "category": "demo", "description": "test",
            "version": "0.1.0", "route": route, "entrypoint": "routes:blueprint",
            "supported_sources": ["synthetic-demo"], "enabled": True,
        }))

    def fake_import(name):
        if ".broken." in name:
            raise ImportError("broken module")
        return type("FakeModule", (), {"blueprint": Blueprint(name.replace(".", "_"), name)})

    monkeypatch.setattr("core.module_registry.importlib.import_module", fake_import)
    registry = ModuleRegistry(root)
    registry.load(Flask(__name__))
    assert [module.id for module in registry.modules] == ["module-one"]
    assert len(registry.errors) == 2
    assert any("Duplicate" in error for error in registry.errors)
    assert any("broken module" in error for error in registry.errors)
