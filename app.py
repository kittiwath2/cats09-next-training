"""CATS Next local starter web application."""

from __future__ import annotations

import hmac
import os
import secrets
import sqlite3
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, has_request_context, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import RequestEntityTooLarge

import config
from core.data_access import AuditContext, MissingSchemaError
from core.data_explorer import (
    DEFAULT_PAGE_SIZE, DataExplorer, ExplorerInputError, compare_with_metadata, load_verification_status,
    parse_positive_int,
)
from core.dataset_intake import (
    AGENCY_RAW_CLASSIFICATION,
    AGENCY_ACK_FIELD,
    AGENCY_ACK_REQUIRED,
    AGENCY_RAW_LABEL,
    IMPORT_BUSY,
    IMPORT_BUSY_ELSEWHERE,
    DatasetIntakeJobStore,
    IntakeError,
    IntakeLimits,
    ensure_outside_workspace_and_git,
    import_agency_dataset_flow,
    install_training_package_flow,
)
from core.dataset_deletion import (
    DeletionError,
    DeletionIncomplete,
    acquire_id_lock,
    delete_private_dataset,
    release_id_lock,
    retry_trash,
    scan_leftovers,
)
from core.dataset_manager import DATASET_ID_PATTERN
from core.dataset_manager import DatasetManager
from core.dbf_import import (
    TOTALS_DISCLAIMER,
    ImportPlanStore,
    list_policies,
    masked_mode_available,
    prepare_plan,
    run_plan,
)
from core.module_registry import ModuleRegistry


_UPLOAD_CHUNK = 1024 * 1024


def _normalized_origin(url: str) -> str | None:
    """Return canonical ``scheme://host[:port]`` for an http(s) URL or Origin header, else None."""
    if not url or url.strip().lower() == "null":
        return None
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not parsed.hostname:
        return None
    host = parsed.hostname.lower()
    try:
        port = parsed.port
    except ValueError:
        return None
    default_port = 80 if scheme == "http" else 443
    if port is None or port == default_port:
        return f"{scheme}://{host}"
    return f"{scheme}://{host}:{port}"


def _verify_same_origin() -> str | None:
    """Reject cross-origin / cross-site browser requests via Sec-Fetch-Site, Origin, and Referer."""
    expected = _normalized_origin(request.host_url)
    fetch_site = request.headers.get("Sec-Fetch-Site", "").strip().lower()
    if fetch_site and fetch_site not in ("same-origin", "none"):
        return "ปฏิเสธคำขอข้ามแหล่งที่มา (Cross-Origin / Cross-Site Request)"
    origin = request.headers.get("Origin", "").strip()
    if origin:
        if expected is None or _normalized_origin(origin) != expected:
            return "ปฏิเสธคำขอข้าม Origin ที่ไม่ตรงกับแอปในเครื่อง"
        return None
    referer = request.headers.get("Referer", "").strip()
    if referer:
        if expected is None or _normalized_origin(referer) != expected:
            return "ปฏิเสธคำขอที่มี Referer ข้าม Origin"
    return None


def _get_csrf_token() -> str:
    token = session.get("csrf_token")
    if not isinstance(token, str) or len(token) < 32:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def _verify_csrf_token() -> str | None:
    expected = session.get("csrf_token")
    submitted = (request.headers.get("X-CSRF-Token") or request.form.get("csrf_token") or "").strip()
    if not isinstance(expected, str) or not expected or not submitted:
        return "ปฏิเสธคำขอ: ไม่พบโทเคนป้องกัน CSRF ที่ถูกต้อง กรุณาโหลดหน้า /datasets ใหม่แล้วลองอีกครั้ง"
    if not hmac.compare_digest(expected, submitted):
        return "ปฏิเสธคำขอ: โทเคนป้องกัน CSRF ไม่ถูกต้อง กรุณาโหลดหน้า /datasets ใหม่แล้วลองอีกครั้ง"
    return None


def _save_upload_bounded(file_storage, staging_dir: Path, max_bytes: int, prefix: str) -> Path:
    """Stream an uploaded file to disk in ``staging_dir`` enforcing ``max_bytes`` without loading into RAM."""
    staging_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=prefix, suffix=".zip", dir=staging_dir)
    tmp_path = Path(tmp_name)
    written = 0
    try:
        with os.fdopen(fd, "wb") as out:
            while True:
                chunk = file_storage.stream.read(_UPLOAD_CHUNK)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    limit_mb = max(1, max_bytes // (1024 * 1024))
                    raise IntakeError(f"ไฟล์ ZIP มีขนาดเกินกำหนด (สูงสุด {limit_mb} MB)")
                out.write(chunk)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    if written == 0:
        tmp_path.unlink(missing_ok=True)
        raise IntakeError("กรุณาเลือกไฟล์ ZIP ที่ไม่ว่างเปล่า")
    return tmp_path


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secrets.token_hex(32),
        TRUSTED_HOSTS=list(config.TRUSTED_HOSTS),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
        DATA_ROOT=config.DATA_ROOT,
        DATASETS_ROOT=config.DATASETS_ROOT,
        PRIVATE_DATASETS_ROOT=config.PRIVATE_DATASETS_ROOT,
        WORKSPACE_ROOT=config.BASE_DIR,
        MAX_TRAINING_ZIP_BYTES=config.MAX_TRAINING_ZIP_BYTES,
        MAX_AGENCY_ZIP_BYTES=config.MAX_AGENCY_ZIP_BYTES,
        MAX_ZIP_FILES=config.MAX_ZIP_FILES,
        MAX_ZIP_MEMBER_BYTES=config.MAX_ZIP_MEMBER_BYTES,
        MAX_ZIP_UNCOMPRESSED_BYTES=config.MAX_ZIP_UNCOMPRESSED_BYTES,
        PRIVACY_POLICIES_ROOT=config.PRIVACY_POLICIES_ROOT,
        DICTIONARY_JSON=config.DICTIONARY_JSON,
    )
    if test_config:
        app.config.update(test_config)
        # Keep isolated test runs from touching the developer's home directory or real local_data.
        if "DATASETS_ROOT" in test_config:
            datasets_resolved = Path(app.config["DATASETS_ROOT"]).resolve()
            if "DATA_ROOT" not in test_config:
                app.config["DATA_ROOT"] = datasets_resolved.parent
            if "PRIVATE_DATASETS_ROOT" not in test_config:
                app.config["PRIVATE_DATASETS_ROOT"] = datasets_resolved.parent / "private_datasets"
            if "PRIVACY_POLICIES_ROOT" not in test_config:
                app.config["PRIVACY_POLICIES_ROOT"] = Path(app.config["DATA_ROOT"]) / "privacy-policies"

    # Always generate a fresh high-entropy access code & boot nonce per server start; never read from env.
    agency_access_code = secrets.token_urlsafe(18)
    auth_boot_nonce = secrets.token_hex(16)
    app.extensions["cats_agency_access_code"] = agency_access_code

    def _is_agency_authorized() -> bool:
        if not has_request_context():
            return False
        stored = session.get("agency_auth_nonce")
        return isinstance(stored, str) and bool(stored) and hmac.compare_digest(stored, auth_boot_nonce)

    training_root = Path(app.config["DATASETS_ROOT"]).resolve()
    training_data_root = Path(app.config["DATA_ROOT"]).resolve()
    private_root = Path(app.config["PRIVATE_DATASETS_ROOT"]).resolve()
    workspace_root = Path(app.config["WORKSPACE_ROOT"]).resolve()
    policies_root = Path(app.config["PRIVACY_POLICIES_ROOT"]).resolve()
    dictionary_path = Path(app.config["DICTIONARY_JSON"]) if app.config.get("DICTIONARY_JSON") else None
    limits = IntakeLimits(
        max_training_zip_bytes=int(app.config["MAX_TRAINING_ZIP_BYTES"]),
        max_agency_zip_bytes=int(app.config["MAX_AGENCY_ZIP_BYTES"]),
        max_zip_files=int(app.config["MAX_ZIP_FILES"]),
        max_zip_member_bytes=int(app.config["MAX_ZIP_MEMBER_BYTES"]),
        max_zip_uncompressed_bytes=int(app.config["MAX_ZIP_UNCOMPRESSED_BYTES"]),
    )
    if "MAX_CONTENT_LENGTH" not in (test_config or {}):
        app.config["MAX_CONTENT_LENGTH"] = (
            max(limits.max_training_zip_bytes, limits.max_agency_zip_bytes) + 4 * 1024 * 1024
        )

    manager = DatasetManager(training_root, private_root=private_root, allow_private=_is_agency_authorized)
    job_store = DatasetIntakeJobStore()
    plan_store = ImportPlanStore()
    # Dataset IDs with an import or deletion running. Each holds a lock file in the private root
    # (``.<id>.cats-next-lock``), so a second app process sharing that root is kept out too.
    active_ids: dict[str, Path | None] = {}
    active_ids_lock = threading.Lock()

    def _begin_import(dataset_id: str, purpose: str = "import") -> str | None:
        """Reserve ``dataset_id``; returns None when reserved, otherwise the reason it is busy."""
        with active_ids_lock:
            if dataset_id in active_ids:
                return IMPORT_BUSY
            lock = None
            if DATASET_ID_PATTERN.fullmatch(dataset_id):
                try:
                    safe_private = ensure_outside_workspace_and_git(
                        private_root, workspace_root=workspace_root, training_root=training_root
                    )
                except IntakeError:
                    safe_private = None          # the operation itself reports the unsafe root
                if safe_private is not None:
                    try:
                        lock = acquire_id_lock(safe_private, dataset_id, purpose)
                    except OSError:
                        return "เขียนไฟล์ล็อกในพื้นที่ส่วนตัวไม่ได้ กรุณาตรวจสิทธิ์โฟลเดอร์"
                    if lock is None:
                        return IMPORT_BUSY_ELSEWHERE
            active_ids[dataset_id] = lock
            return None

    def _end_import(dataset_id: str) -> None:
        with active_ids_lock:
            release_id_lock(active_ids.pop(dataset_id, None))

    def _held_lock_names() -> set[str]:
        with active_ids_lock:
            return {lock.name for lock in active_ids.values() if lock is not None}
    # MODULES_ROOT/MODULES_PACKAGE let tests load simulated team modules; defaults are unchanged.
    registry = ModuleRegistry(
        Path(app.config.get("MODULES_ROOT") or Path(__file__).resolve().parent / "audit_modules"),
        package=app.config.get("MODULES_PACKAGE", "audit_modules"),
    )
    app.extensions["cats_dataset_manager"] = manager
    app.extensions["cats_module_registry"] = registry
    app.extensions["cats_intake_jobs"] = job_store
    registry.load(app)

    def selected_dataset():
        dataset_id = session.get("dataset_id")
        return manager.get(dataset_id) if dataset_id else None

    def _wants_json() -> bool:
        return request.headers.get("X-Requested-With") == "fetch" or "application/json" in request.headers.get("Accept", "")

    def _render_datasets(
        active_job: dict | None = None,
        status_code: int = 200,
        agency_auth_error: str | None = None,
        dbf_plan: dict | None = None,
        delete_notice: dict | None = None,
    ):
        ready = manager.list_ready()
        authorized = _is_agency_authorized()
        leftovers = scan_leftovers(private_root, _held_lock_names()) if authorized else {"retryable": [], "manual": []}
        verification = {item.dataset_id: load_verification_status(item) for item in ready}
        return (
            render_template(
                "datasets.html",
                datasets=ready,
                verification=verification,
                active_job=active_job,
                agency_authorized=authorized,
                agency_auth_error=agency_auth_error,
                dbf_plan=dbf_plan,
                masked_mode_available=masked_mode_available(),
                dbf_totals_disclaimer=TOTALS_DISCLAIMER,
                delete_notice=delete_notice,
                private_leftovers=leftovers,
                privacy_policies=list_policies(policies_root) if authorized else [],
                training_datasets_root=str(training_root),
                private_datasets_root=str(private_root),
                agency_raw_classification=AGENCY_RAW_CLASSIFICATION,
                agency_raw_label=AGENCY_RAW_LABEL,
                agency_ack_field=AGENCY_ACK_FIELD,
                max_training_mb=max(1, limits.max_training_zip_bytes // (1024 * 1024)),
                max_agency_mb=max(1, limits.max_agency_zip_bytes // (1024 * 1024)),
                max_zip_files=limits.max_zip_files,
            ),
            status_code,
        )

    @app.after_request
    def _prevent_sensitive_caching(response):
        if _is_agency_authorized() or request.path.startswith(("/datasets", "/explore", "/audit")):
            response.headers.setdefault("Cache-Control", "no-store, private")
            response.headers.setdefault("Pragma", "no-cache")
        return response

    @app.errorhandler(RequestEntityTooLarge)
    def handle_upload_too_large(_exc):
        message = "ไฟล์ที่อัปโหลดมีขนาดเกินขีดจำกัดสูงสุดของระบบ กรุณาตรวจสอบขนาดไฟล์ ZIP"
        if _wants_json():
            return jsonify({"status": "failed", "error": message}), 413
        fake_job = {
            "job_id": None,
            "flow": "upload",
            "status": "failed",
            "percent": 0,
            "step_label": "ไฟล์เกินขนาดที่อนุญาต",
            "steps": [],
            "result": None,
            "error": message,
        }
        return _render_datasets(active_job=fake_job, status_code=413)

    @app.context_processor
    def navigation_context():
        dataset = selected_dataset()
        return {
            "current_dataset": dataset,
            "navigation_modules": registry.modules,
            "navigation_groups": registry.grouped(),
            "agency_raw_classification": AGENCY_RAW_CLASSIFICATION,
            "agency_raw_label": AGENCY_RAW_LABEL,
            "csrf_token": _get_csrf_token(),
        }

    def _forbidden_response(flow: str, message: str):
        if _wants_json():
            return jsonify({"status": "failed", "error": message}), 403
        fake_job = {
            "job_id": None,
            "flow": flow,
            "status": "failed",
            "percent": 0,
            "step_label": "ปฏิเสธคำขอ",
            "steps": [],
            "result": None,
            "error": message,
        }
        return _render_datasets(active_job=fake_job, status_code=403)

    @app.get("/")
    def home():
        return render_template(
            "home.html", datasets=manager.list_ready(),
            registry_errors=registry.errors,
        )

    @app.get("/datasets")
    def datasets():
        job_id = request.args.get("job", "").strip()
        active_job = job_store.get(job_id) if job_id else None
        if active_job and active_job.get("requires_agency_auth") and not _is_agency_authorized():
            return _render_datasets(
                active_job=None,
                status_code=403,
                agency_auth_error="ต้องยืนยันตัวผู้ใช้ในเครื่องก่อนดูผลสถานะงานนำเข้าข้อมูลหน่วยงานจริง",
            )
        return _render_datasets(active_job=active_job)

    @app.post("/datasets/agency-auth/unlock")
    def unlock_agency_access():
        origin_error = _verify_same_origin()
        if origin_error:
            return _forbidden_response("agency_auth", origin_error)
        csrf_error = _verify_csrf_token()
        if csrf_error:
            return _forbidden_response("agency_auth", csrf_error)
        submitted = request.form.get("access_code", "").strip()
        current_csrf = session.get("csrf_token") or ""
        valid = (
            bool(submitted)
            and submitted != current_csrf
            and hmac.compare_digest(submitted, agency_access_code)
        )
        if not valid:
            msg = (
                "รหัสยืนยันตัวผู้ใช้ในเครื่องไม่ถูกต้อง "
                "กรุณาใช้รหัสที่แสดงในหน้าต่างเทอร์มินัล/Command Prompt ที่เปิดแอป (ไม่ใช่โทเคนหน้าเว็บ)"
            )
            if _wants_json():
                return jsonify({"authorized": False, "error": msg}), 403
            return _render_datasets(status_code=403, agency_auth_error=msg)
        session["agency_auth_nonce"] = auth_boot_nonce
        if _wants_json():
            return jsonify({"authorized": True}), 200
        return redirect(url_for("datasets"), code=303)

    @app.post("/datasets/agency-auth/lock")
    def lock_agency_access():
        origin_error = _verify_same_origin()
        if origin_error:
            return _forbidden_response("agency_auth", origin_error)
        csrf_error = _verify_csrf_token()
        if csrf_error:
            return _forbidden_response("agency_auth", csrf_error)
        current = selected_dataset()
        if current is not None and DatasetManager.is_private_dataset(current):
            session.pop("dataset_id", None)
        session.pop("agency_auth_nonce", None)
        if _wants_json():
            return jsonify({"authorized": False}), 200
        return redirect(url_for("datasets"), code=303)

    @app.get("/datasets/jobs/<job_id>")
    def dataset_job_status(job_id: str):
        job = job_store.get(job_id)
        if job is None:
            return jsonify({"error": "ไม่พบสถานะงานที่ระบุ"}), 404
        if job.get("requires_agency_auth") and not _is_agency_authorized():
            return jsonify({"error": "ต้องยืนยันตัวผู้ใช้ในเครื่องก่อนเข้าถึงสถานะงานข้อมูลหน่วยงานจริง"}), 403
        return jsonify(job)

    @app.post("/datasets/receive-training")
    def receive_training_dataset():
        origin_error = _verify_same_origin()
        if origin_error:
            return _forbidden_response("training_package", origin_error)
        csrf_error = _verify_csrf_token()
        if csrf_error:
            return _forbidden_response("training_package", csrf_error)
        wants_json = _wants_json()
        upload = request.files.get("package_zip")
        expected_sha256 = request.form.get("expected_sha256", "")

        def _respond_immediate_error(exc: Exception):
            job = job_store.create("training_package")
            job_store.fail(job.job_id, exc)
            snapshot = job_store.get(job.job_id)
            if wants_json:
                return jsonify(snapshot), 400
            return _render_datasets(active_job=snapshot, status_code=400)

        if upload is None or not (upload.filename or "").strip():
            return _respond_immediate_error(IntakeError("กรุณาเลือกไฟล์ ZIP ของชุดข้อมูลอบรมที่ได้รับ"))
        if not expected_sha256.strip():
            return _respond_immediate_error(IntakeError("กรุณากรอกค่า SHA-256 ที่ผู้จัดอบรมประกาศแยก"))

        upload_staging = training_data_root / ".upload_tmp"
        try:
            saved_zip = _save_upload_bounded(
                upload, upload_staging, limits.max_training_zip_bytes, "training-pkg-"
            )
        except IntakeError as exc:
            return _respond_immediate_error(exc)

        def _cleanup() -> None:
            saved_zip.unlink(missing_ok=True)
            if upload_staging.is_dir():
                try:
                    if not any(upload_staging.iterdir()):
                        upload_staging.rmdir()
                except OSError:
                    pass

        job = job_store.run_job(
            "training_package",
            lambda progress: install_training_package_flow(
                saved_zip,
                expected_sha256,
                training_datasets_root=training_root,
                training_data_root=training_data_root,
                private_datasets_root=private_root,
                limits=limits,
                update_progress=progress,
            ),
            background=wants_json,
            cleanup=_cleanup,
        )
        if wants_json:
            return (
                jsonify(
                    {
                        "job_id": job.job_id,
                        "status_url": url_for("dataset_job_status", job_id=job.job_id),
                    }
                ),
                202,
            )
        snapshot = job_store.get(job.job_id)
        if snapshot and snapshot["status"] == "failed":
            return _render_datasets(active_job=snapshot, status_code=400)
        return redirect(url_for("datasets", job=job.job_id), code=303)

    @app.post("/datasets/import-agency")
    def import_agency_dataset():
        origin_error = _verify_same_origin()
        if origin_error:
            return _forbidden_response("agency_import", origin_error)
        csrf_error = _verify_csrf_token()
        if csrf_error:
            return _forbidden_response("agency_import", csrf_error)
        if not _is_agency_authorized():
            return _forbidden_response(
                "agency_import",
                "ต้องยืนยันตัวผู้ใช้ในเครื่องด้วยรหัสเข้าถึงก่อนนำเข้าข้อมูลหน่วยงานจริง",
            )
        wants_json = _wants_json()
        source_mode = request.form.get("source_mode", "folder").strip()
        dataset_id = request.form.get("dataset_id", "").strip()
        if request.form.get(AGENCY_ACK_FIELD) != "yes":
            job = job_store.create("agency_import")
            job_store.fail(job.job_id, IntakeError(AGENCY_ACK_REQUIRED))
            snapshot = job_store.get(job.job_id)
            return (jsonify(snapshot), 400) if wants_json else _render_datasets(active_job=snapshot, status_code=400)
        display_name = request.form.get("display_name", "").strip()
        encoding = request.form.get("encoding", "cp874").strip()
        source_folder = request.form.get("source_folder", "")
        upload = request.files.get("dbf_zip")

        def _respond_immediate_error(exc: Exception):
            job = job_store.create("agency_import")
            job_store.fail(job.job_id, exc)
            snapshot = job_store.get(job.job_id)
            if wants_json:
                return jsonify(snapshot), 400
            return _render_datasets(active_job=snapshot, status_code=400)

        saved_zip: Path | None = None
        upload_staging: Path | None = None
        if source_mode == "zip":
            try:
                safe_private = ensure_outside_workspace_and_git(
                    private_root,
                    workspace_root=workspace_root,
                    training_root=training_root,
                )
            except IntakeError as exc:
                return _respond_immediate_error(exc)
            if upload is None or not (upload.filename or "").strip():
                return _respond_immediate_error(IntakeError("กรุณาเลือกไฟล์ ZIP ของ DBF/FPT"))
            upload_staging = safe_private / ".upload_tmp"
            try:
                saved_zip = _save_upload_bounded(
                    upload, upload_staging, limits.max_agency_zip_bytes, "agency-dbf-"
                )
            except IntakeError as exc:
                return _respond_immediate_error(exc)

        busy = _begin_import(dataset_id)
        if busy:
            if saved_zip is not None:
                saved_zip.unlink(missing_ok=True)
            return _respond_immediate_error(IntakeError(busy))

        def _cleanup() -> None:
            _end_import(dataset_id)
            if saved_zip is not None:
                saved_zip.unlink(missing_ok=True)
            if upload_staging is not None and upload_staging.is_dir():
                try:
                    if not any(upload_staging.iterdir()):
                        upload_staging.rmdir()
                except OSError:
                    pass

        job = job_store.run_job(
            "agency_import",
            lambda progress: import_agency_dataset_flow(
                source_mode=source_mode,
                dataset_id=dataset_id,
                display_name=display_name,
                encoding=encoding,
                source_folder=source_folder,
                zip_path=saved_zip,
                training_datasets_root=training_root,
                private_datasets_root=private_root,
                workspace_root=workspace_root,
                limits=limits,
                update_progress=progress,
            ),
            background=wants_json,
            cleanup=_cleanup,
        )
        if wants_json:
            return (
                jsonify(
                    {
                        "job_id": job.job_id,
                        "status_url": url_for("dataset_job_status", job_id=job.job_id),
                    }
                ),
                202,
            )
        snapshot = job_store.get(job.job_id)
        if snapshot and snapshot["status"] == "failed":
            return _render_datasets(active_job=snapshot, status_code=400)
        return redirect(url_for("datasets", job=job.job_id), code=303)

    def _plan_owner() -> str:
        owner = session.get("dbf_plan_owner")
        if not isinstance(owner, str) or len(owner) < 32:
            owner = secrets.token_urlsafe(32)
            session["dbf_plan_owner"] = owner
        return owner

    def _dbf_guard():
        """Origin, CSRF and local unlock checks shared by the DBF/FPT import steps."""
        origin_error = _verify_same_origin()
        if origin_error:
            return _forbidden_response("dbf_import", origin_error)
        csrf_error = _verify_csrf_token()
        if csrf_error:
            return _forbidden_response("dbf_import", csrf_error)
        if not _is_agency_authorized():
            return _forbidden_response(
                "dbf_import", "ต้องยืนยันตัวผู้ใช้ในเครื่องด้วยรหัสเข้าถึงก่อนนำเข้า DBF/FPT ของหน่วยงาน"
            )
        return None

    def _dbf_failure(exc: Exception, status_code: int = 400):
        job = job_store.create("dbf_import", requires_agency_auth=True)
        job_store.fail(job.job_id, exc)
        snapshot = job_store.get(job.job_id)
        if _wants_json():
            return jsonify(snapshot), status_code
        return _render_datasets(active_job=snapshot, status_code=status_code)

    @app.post("/datasets/import-dbf/preview")
    def preview_dbf_import():
        """Steps 1–2 submitted: validate source, mode and policy; show step 3 (confirm). Nothing is imported."""
        guard = _dbf_guard()
        if guard is not None:
            return guard
        source_kind = request.form.get("source_mode", "folder").strip()
        saved_zip: Path | None = None
        upload_staging: Path | None = None
        try:
            if source_kind == "zip":
                safe_private = ensure_outside_workspace_and_git(
                    private_root, workspace_root=workspace_root, training_root=training_root
                )
                upload = request.files.get("dbf_zip")
                if upload is None or not (upload.filename or "").strip():
                    raise IntakeError("กรุณาเลือกไฟล์ ZIP ของ DBF/FPT")
                upload_staging = safe_private / ".upload_tmp"
                saved_zip = _save_upload_bounded(upload, upload_staging, limits.max_agency_zip_bytes, "dbf-plan-")
            plan = prepare_plan(
                owner=_plan_owner(),
                mode=request.form.get("import_mode", "").strip(),
                source_kind=source_kind,
                source_folder=request.form.get("source_folder", ""),
                zip_path=saved_zip,
                dataset_id=request.form.get("dataset_id", ""),
                display_name=request.form.get("display_name", ""),
                encoding=request.form.get("encoding", "cp874"),
                policy_name=request.form.get("policy_name", "").strip() or None,
                training_datasets_root=training_root,
                private_datasets_root=private_root,
                policies_root=policies_root,
                workspace_root=workspace_root,
                limits=limits,
            )
        except Exception as exc:  # noqa: BLE001 — sanitized by the job store
            return _dbf_failure(exc)
        finally:
            if saved_zip is not None:
                saved_zip.unlink(missing_ok=True)
            if upload_staging is not None and upload_staging.is_dir():
                try:
                    if not any(upload_staging.iterdir()):
                        upload_staging.rmdir()
                except OSError:
                    pass
        plan_store.add(plan)
        return _render_datasets(dbf_plan={**plan.summary, "plan_id": plan.plan_id})

    @app.post("/datasets/import-dbf/start")
    def start_dbf_import():
        """Step 3 confirmed: run the import, verifier and post-import checks (progress, then results)."""
        guard = _dbf_guard()
        if guard is not None:
            return guard
        plan_id = request.form.get("plan_id", "").strip()
        pending = plan_store.peek(plan_id, _plan_owner())
        if pending is not None and pending.mode == "agency_raw" and request.form.get(AGENCY_ACK_FIELD) != "yes":
            # Keep the plan: the user can tick the acknowledgement and confirm again.
            return _render_datasets(dbf_plan={**pending.summary, "plan_id": pending.plan_id},
                                    agency_auth_error=AGENCY_ACK_REQUIRED, status_code=400)
        plan = plan_store.take(plan_id, _plan_owner())
        if plan is None:
            return _dbf_failure(IntakeError("ไม่พบรายการที่รอยืนยัน หรือหมดเวลาแล้ว กรุณาเริ่มจากขั้นเลือกแหล่งข้อมูลใหม่"))
        busy = _begin_import(plan.dataset_id)
        if busy:
            plan.cleanup()
            return _dbf_failure(IntakeError(busy), status_code=409)

        def _finish() -> None:
            _end_import(plan.dataset_id)
            plan.cleanup()

        wants_json = _wants_json()
        job = job_store.run_job(
            "dbf_import",
            lambda progress: run_plan(
                plan,
                training_datasets_root=training_root,
                training_data_root=training_data_root,
                private_datasets_root=private_root,
                policies_root=policies_root,
                workspace_root=workspace_root,
                dictionary_path=dictionary_path,
                update_progress=progress,
            ),
            background=wants_json,
            cleanup=_finish,
            requires_agency_auth=True,
        )
        if wants_json:
            return jsonify({"job_id": job.job_id, "status_url": url_for("dataset_job_status", job_id=job.job_id)}), 202
        snapshot = job_store.get(job.job_id)
        if snapshot and snapshot["status"] == "failed":
            return _render_datasets(active_job=snapshot, status_code=400)
        return redirect(url_for("datasets", job=job.job_id) + "#intake-result", code=303)

    @app.post("/datasets/import-dbf/cancel")
    def cancel_dbf_import():
        guard = _dbf_guard()
        if guard is not None:
            return guard
        plan = plan_store.take(request.form.get("plan_id", "").strip(), _plan_owner())
        if plan is not None:
            plan.cleanup()
        return redirect(url_for("datasets"), code=303)

    def _delete_guard():
        origin_error = _verify_same_origin()
        if origin_error:
            return _forbidden_response("dataset_delete", origin_error)
        csrf_error = _verify_csrf_token()
        if csrf_error:
            return _forbidden_response("dataset_delete", csrf_error)
        if not _is_agency_authorized():
            return _forbidden_response("dataset_delete", "ต้องปลดล็อกข้อมูลหน่วยงานก่อนลบ Dataset ข้อมูลหน่วยงาน")
        return None

    @app.post("/datasets/delete-private")
    def delete_private_dataset_route():
        """Delete one private agency Dataset after unlock and typed confirmation of its ID."""
        guard = _delete_guard()
        if guard is not None:
            return guard
        dataset_id = request.form.get("dataset_id", "").strip()
        try:
            # Holding the ID lock blocks an import of the same ID (here or in another app) mid-deletion.
            if DATASET_ID_PATTERN.fullmatch(dataset_id):
                busy = _begin_import(dataset_id, purpose="delete")
                if busy:
                    raise DeletionError("ลบไม่ได้ตอนนี้: " + busy, status=409)
            try:
                delete_private_dataset(
                    dataset_id,
                    request.form.get("confirm_dataset_id", ""),
                    private_root=private_root,
                    training_root=training_root,
                    workspace_root=workspace_root,
                )
            finally:
                _end_import(dataset_id)
        except DeletionError as exc:
            return _render_datasets(delete_notice={"ok": False, "message": str(exc)}, status_code=exc.status)
        except DeletionIncomplete as exc:
            if session.get("dataset_id") == dataset_id:
                session.pop("dataset_id", None)
            return _render_datasets(delete_notice={"ok": False, "message": str(exc)}, status_code=500)
        if session.get("dataset_id") == dataset_id:
            session.pop("dataset_id", None)
        return _render_datasets(delete_notice={
            "ok": True,
            "message": f"ลบ Dataset {dataset_id} ออกจากพื้นที่ส่วนตัวแล้ว ขั้นต่อไป: ลบสำเนา DBF/ZIP ต้นทาง "
                       "และไฟล์ export ที่ดาวน์โหลดด้วยตนเอง แล้วตรวจว่าไม่มีไฟล์ทดสอบค้าง ก่อนเปิดเครื่องมือ AI",
        })

    @app.post("/datasets/delete-leftovers")
    def delete_private_leftovers():
        guard = _delete_guard()
        if guard is not None:
            return guard
        trash_name = request.form.get("trash_name", "").strip()
        try:
            retry_trash(private_root, trash_name, training_root=training_root, workspace_root=workspace_root)
        except DeletionError as exc:
            return _render_datasets(delete_notice={"ok": False, "message": str(exc)}, status_code=exc.status)
        except DeletionIncomplete as exc:
            return _render_datasets(delete_notice={"ok": False, "message": str(exc)}, status_code=500)
        return _render_datasets(delete_notice={"ok": True, "message": f"ลบโฟลเดอร์ค้าง {trash_name} แล้ว"})

    @app.post("/datasets/select")
    def select_dataset():
        origin_error = _verify_same_origin()
        if origin_error:
            abort(403, origin_error)
        dataset_id = request.form.get("dataset_id", "")
        if manager.get(dataset_id) is None:
            abort(400, "Dataset is not ready")
        session["dataset_id"] = dataset_id
        return redirect(url_for("home"))

    @app.post("/datasets/clear")
    def clear_dataset():
        origin_error = _verify_same_origin()
        if origin_error:
            abort(403, origin_error)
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
    application = create_app()
    print(
        "\n================================================================\n"
        f"CATS Next Local Server: http://{config.HOST}:{config.PORT}\n"
        "รหัสยืนยันตัวผู้ใช้ในเครื่องสำหรับข้อมูลหน่วยงานจริง (สุ่มใหม่ทุกครั้งที่เปิดเซิร์ฟเวอร์):\n"
        f"  {application.extensions['cats_agency_access_code']}\n"
        "กรอกรหัสนี้ในหน้า /datasets เมื่อต้องการนำเข้าหรือดูข้อมูลหน่วยงานจริง\n"
        "ห้ามแชร์รหัสนี้ให้บัญชีอื่น ถ่ายภาพหน้าจอ หรือส่งให้ AI ภายนอก\n"
        "================================================================\n",
        flush=True,
    )
    application.run(host=config.HOST, port=config.PORT, debug=False, use_reloader=False)
