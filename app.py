"""CATS Next local starter web application."""

from __future__ import annotations

import secrets
import sqlite3
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

import config
from core.data_access import AuditContext, MissingSchemaError
from core.data_explorer import (
    DEFAULT_PAGE_SIZE, DataExplorer, ExplorerInputError, compare_with_metadata, load_verification_status,
    parse_positive_int,
)
from core.dataset_manager import DatasetManager
from core.module_registry import ModuleRegistry


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secrets.token_hex(32), DATASETS_ROOT=config.DATASETS_ROOT)
    if test_config:
        app.config.update(test_config)
    manager = DatasetManager(Path(app.config["DATASETS_ROOT"]))
    # MODULES_ROOT/MODULES_PACKAGE let tests load simulated team modules; defaults are unchanged.
    registry = ModuleRegistry(
        Path(app.config.get("MODULES_ROOT") or Path(__file__).resolve().parent / "audit_modules"),
        package=app.config.get("MODULES_PACKAGE", "audit_modules"),
    )
    app.extensions["cats_dataset_manager"] = manager
    app.extensions["cats_module_registry"] = registry
    registry.load(app)

    def selected_dataset():
        dataset_id = session.get("dataset_id")
        return manager.get(dataset_id) if dataset_id else None

    @app.context_processor
    def navigation_context():
        dataset = selected_dataset()
        return {
            "current_dataset": dataset,
            "navigation_modules": registry.modules,
            "navigation_groups": registry.grouped(),
        }

    @app.get("/")
    def home():
        return render_template(
            "home.html", datasets=manager.list_ready(),
            registry_errors=registry.errors,
        )

    @app.get("/datasets")
    def datasets():
        ready = manager.list_ready()
        verification = {item.dataset_id: load_verification_status(item) for item in ready}
        return render_template("datasets.html", datasets=ready, verification=verification)

    @app.post("/datasets/select")
    def select_dataset():
        dataset_id = request.form.get("dataset_id", "")
        if manager.get(dataset_id) is None:
            abort(400, "Dataset is not ready")
        session["dataset_id"] = dataset_id
        return redirect(url_for("home"))

    @app.post("/datasets/clear")
    def clear_dataset():
        session.pop("dataset_id", None)
        return redirect(url_for("datasets"))

    @app.get("/explore")
    def explore():
        dataset = selected_dataset()
        if dataset is None:
            return render_template("data_explorer.html", dataset=None)
        explorer = DataExplorer(AuditContext(dataset))
        args = request.args
        table = args.get("table", "")
        view = {
            "dataset": dataset,
            "verification": load_verification_status(dataset),
            "tables": [],
            "selected_table": None,
            "columns": [],
            "row_page": None,
            "error": None,
            "filter_field": args.get("field", ""),
            "filter_value": args.get("q", ""),
            "sqlite_unreadable": False,
            # Set when the current SQLite file contradicts its registration; the page then must not
            # show the earlier verification as green (no full-file hash is computed per request).
            "file_problem": None,
            "comparison": None,
            "file_warning": None,
        }
        read_error = "ไม่สามารถอ่าน SQLite ของ Dataset นี้ได้ โปรดตรวจไฟล์และผลตรวจรับทางเทคนิค"
        try:
            view["tables"] = explorer.tables()
        except (sqlite3.Error, OSError):
            view["sqlite_unreadable"] = True
            view["file_problem"] = "unreadable"
            view["error"] = read_error
            return render_template("data_explorer.html", **view), 503
        comparison = compare_with_metadata(dataset, view["tables"])
        view["comparison"] = comparison
        status = 200
        if not comparison.names_match:
            # e.g. a zero-byte or replaced audit.sqlite: SQLite opens but lacks registered tables.
            view["file_problem"] = "tables_mismatch"
            view["file_warning"] = (
                "ตารางใน SQLite ไม่ตรงกับ metadata.json ของ Dataset นี้ — ไฟล์อาจเสีย ถูกตัด หรือถูกแทนที่ "
                "ห้ามใช้ข้อมูลชุดนี้ในการตรวจสอบจนกว่าจะ import และตรวจรับใหม่"
            )
            status = 503
        elif comparison.count_mismatches:
            view["file_problem"] = "counts_mismatch"
            view["file_warning"] = (
                "จำนวนแถวใน SQLite ไม่ตรงกับ metadata.json ในบางตาราง — ไฟล์อาจถูกแก้หลัง import "
                "ให้รันการตรวจรับใหม่ก่อนใช้งาน"
            )
        if table:
            try:
                page = parse_positive_int(args.get("page"), 1, "page")
                page_size = parse_positive_int(args.get("page_size"), DEFAULT_PAGE_SIZE, "page_size")
                view["columns"] = explorer.columns(table)
                view["selected_table"] = table
                view["row_page"] = explorer.page(
                    table, page, page_size, args.get("field") or None, args.get("q") or None,
                )
            except MissingSchemaError:
                status = 404 if not view["columns"] else 400
                view["error"] = "ไม่พบตารางนี้ใน Dataset" if status == 404 else "ไม่พบฟิลด์ที่เลือกในตารางนี้"
            except ExplorerInputError as exc:
                status = 400
                view["error"] = str(exc)
            except (sqlite3.Error, OSError):
                status = 503
                view["file_problem"] = view["file_problem"] or "unreadable"
                view["error"] = read_error
        if view["file_problem"] == "tables_mismatch":
            # The file contradicts its registration: that outranks a per-request 404/400, so every
            # /explore request for this dataset stays 503 (the specific error text is still shown).
            status = 503
        return render_template("data_explorer.html", **view), status

    @app.get("/modules")
    def modules():
        dataset = selected_dataset()
        loaded = {spec.id: spec for spec in registry.modules}
        return render_template(
            "modules.html", statuses=registry.statuses, loaded=loaded, dataset=dataset,
            registry_warnings=registry.warnings,
        )

    @app.get("/about")
    def about():
        return render_template("about.html")

    return app


if __name__ == "__main__":
    create_app().run(host=config.HOST, port=config.PORT, debug=False, use_reloader=False)
