"""End-to-end and security tests for /datasets intake flows using synthetic fixtures only.

Covers:
1. Flow 1 — Receive approved training SQLite Dataset ZIP (checksum, 4-file scope, verify before
   publish, corrupt SQLite & relationship mismatch refusal, no overwrite, separated verdicts).
2. Flow 2 — Import own-agency FoxPro DBF/FPT from local folder path OR uploaded ZIP into private
   storage OUTSIDE Git and the AI workspace, verify before publish, source path/symlink refusal,
   strict ZIP pre-flight checks, progress polling, and sanitized errors (zero record values).
3. Cross-origin (Origin / Referer / Sec-Fetch-Site) and CSRF token enforcement in both HTML form
   and JS fetch modes.
4. Honest OS-account AI boundary wording in UI and docs/ui-guidelines.md.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import stat
import time
import zipfile

import pytest

from app import create_app
from core import dataset_intake
from core.dataset_intake import (
    AGENCY_RAW_CLASSIFICATION,
    AGENCY_RAW_LABEL,
    IntakeError,
    IntakeLimits,
    ensure_outside_workspace_and_git,
    extract_dbf_zip_safely,
)
from scripts import create_synthetic_dataset as syn
from scripts import dataset_package as pkg
from tests.test_foxpro_importer import write_synthetic_dbf


RELATIONSHIPS = [
    {"child": {"table": "SYN_LOAN", "field": "SYN_MEMID"}, "parent": {"table": "SYN_MEMBER", "field": "SYN_MEMID"}},
    {"child": {"table": "SYN_PAYMNT", "field": "SYN_LOANID"}, "parent": {"table": "SYN_LOAN", "field": "SYN_LOANID"}},
]


@pytest.fixture(autouse=True)
def _allow_tmp_synthetic_root(tmp_path, monkeypatch):
    monkeypatch.setattr(syn.config, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(syn.config, "DATASETS_ROOT", tmp_path / "datasets")


def _build_training_package(
    holder_root: Path,
    zip_path: Path,
    dataset_id: str = "train_pkg_01",
    *,
    extra: dict[str, bytes] | None = None,
    manifest_update: dict | None = None,
    replace_and_rehash: dict[str, bytes] | None = None,
    mismatch_relationship: bool = False,
    add_symlink: bool = False,
) -> str:
    """Build a synthetic approved training package; optionally replace files WITH matching manifest hashes."""
    folder, report = syn.create_synthetic_dataset(holder_root, dataset_id, members=25, seed=9)
    assert report["technical_status"] == "passed"
    meta_path = folder / "metadata.json"
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    metadata.update(
        data_classification=pkg.APPROVED_CLASSIFICATION,
        privacy_use_limit=pkg.USE_LIMIT,
        privacy_policy_sha256="b" * 64,
    )
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")

    relationships = [
        {**rel, "expected": pkg.relationship_counts(holder_root, dataset_id, rel["child"], rel["parent"])}
        for rel in RELATIONSHIPS
    ]
    if mismatch_relationship:
        relationships[0]["expected"]["matched"] += 1

    file_bytes = {name: (folder / name).read_bytes() for name in pkg.PACKAGED_FILES}
    if replace_and_rehash:
        file_bytes.update(replace_and_rehash)
        # Keep snapshot_id consistent with corrupt audit.sqlite if caller replaced it.
        if "audit.sqlite" in replace_and_rehash:
            corrupt_hash = hashlib.sha256(dataset_id.encode("utf-8") + file_bytes["audit.sqlite"]).hexdigest()
            metadata["snapshot_id"] = corrupt_hash
            file_bytes["metadata.json"] = json.dumps(metadata, ensure_ascii=False).encode("utf-8")

    manifest = {
        "package_format": pkg.PACKAGE_FORMAT,
        "dataset_id": dataset_id,
        "snapshot_id": metadata["snapshot_id"],
        "data_classification": metadata["data_classification"],
        "privacy_use_limit": pkg.USE_LIMIT,
        "files": [
            {
                "name": name,
                "size": len(file_bytes[name]),
                "sha256": hashlib.sha256(file_bytes[name]).hexdigest(),
            }
            for name in pkg.PACKAGED_FILES
        ],
        "relationships": relationships,
    }
    manifest.update(manifest_update or {})
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in pkg.PACKAGED_FILES:
            archive.writestr(f"{dataset_id}/{name}", file_bytes[name])
        archive.writestr(f"{dataset_id}/{pkg.MANIFEST_NAME}", json.dumps(manifest))
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
        if add_symlink:
            info = zipfile.ZipInfo(f"{dataset_id}/link.txt")
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, b"/etc/passwd")
    return hashlib.sha256(zip_path.read_bytes()).hexdigest()


def _make_dbf_zip(dbf_dir: Path, zip_path: Path, *, top_folder: str = "", extra: dict[str, bytes] | None = None) -> Path:
    prefix = f"{top_folder}/" if top_folder else ""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        if top_folder:
            archive.writestr(prefix, b"")
        for file_path in sorted(dbf_dir.iterdir()):
            if file_path.is_file():
                archive.writestr(f"{prefix}{file_path.name}", file_path.read_bytes())
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    return zip_path


def _make_app(tmp_path: Path, **extra_config):
    training_data_root = tmp_path / "app_local_data"
    training_root = training_data_root / "datasets"
    private_root = tmp_path / "outside_private" / "datasets"
    cfg = {
        "TESTING": True,
        "SECRET_KEY": "test-only",
        "DATA_ROOT": training_data_root,
        "DATASETS_ROOT": training_root,
        "PRIVATE_DATASETS_ROOT": private_root,
    }
    cfg.update(extra_config)
    return create_app(cfg), training_root, private_root


def _csrf_token(client, *, host: str | None = None) -> str:
    headers = {"Host": host} if host else {}
    html = client.get("/datasets", headers=headers).get_data(as_text=True)
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "csrf_token hidden input missing from /datasets"
    return match.group(1)


def _unlock_agency(client, app, *, host: str | None = None) -> str:
    """Unlock local agency access for ``client`` using the per-server random console code; return CSRF token."""
    token = _csrf_token(client, host=host)
    headers = {"Host": host, "Origin": f"http://{host}"} if host else {}
    resp = client.post(
        "/datasets/agency-auth/unlock",
        headers=headers,
        data={"csrf_token": token, "access_code": app.extensions["cats_agency_access_code"]},
    )
    assert resp.status_code == 303, f"unlock failed: {resp.status_code}"
    return token


def _poll_until_done(client, status_url: str, timeout: float = 5.0) -> dict:
    deadline = time.monotonic() + timeout
    last = {}
    while time.monotonic() < deadline:
        resp = client.get(status_url)
        assert resp.status_code == 200
        last = resp.get_json()
        if last.get("status") in ("completed", "failed"):
            return last
        time.sleep(0.03)
    pytest.fail(f"Job did not complete within {timeout}s; last={last}")


# ---------------------------------------------------------------------------
# Flow 1: Receive Approved Training Dataset Package
# ---------------------------------------------------------------------------

def test_datasets_page_separates_both_intake_flows_and_states_os_account_boundary(tmp_path):
    app, _, private_root = _make_app(tmp_path)
    client = app.test_client()
    html = client.get("/datasets").get_data(as_text=True)
    assert "จัดการชุดข้อมูล" in html
    assert "รับชุดข้อมูลอบรมที่แจก" in html
    assert "นำเข้าข้อมูลของหน่วยงานตนเอง" in html
    assert AGENCY_RAW_LABEL in html
    # Unauthenticated client must not see the exact private filesystem path (may contain another user's OS account name).
    assert str(private_root) not in html
    assert "ไม่ตัดสิทธิ์ AI ที่ทำงานด้วยบัญชีผู้ใช้ระบบปฏิบัติการเดียวกัน" in html

    _unlock_agency(client, app)
    unlocked_html = client.get("/datasets").get_data(as_text=True)
    assert str(private_root) in unlocked_html

    doc = (Path(__file__).resolve().parent.parent / "docs" / "ui-guidelines.md").read_text(encoding="utf-8")
    assert "ไม่ได้ตัดสิทธิ์ระดับระบบปฏิบัติการของเครื่องมือ AI" in doc
    assert "เครื่องควบคุมหรือบัญชีผู้ใช้ระบบปฏิบัติการที่แยกต่างหาก" in doc


def test_flow1_receive_training_package_verifies_and_opens_in_explorer(tmp_path):
    pkg_zip = tmp_path / "train_pkg_01.zip"
    digest = _build_training_package(tmp_path / "holder", pkg_zip, "train_pkg_01")
    spaced_upper = " ".join(digest[i:i + 2] for i in range(0, 64, 2)).upper()

    app, training_root, _ = _make_app(tmp_path)
    client = app.test_client()
    token = _csrf_token(client)
    resp = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": spaced_upper,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "train_pkg_01.zip"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "train_pkg_01" in html
    assert "ผลตรวจโครงสร้างและจำนวนแถว (อัตโนมัติ)" in html
    assert "ผ่านทางเทคนิค" in html
    assert "เทียบยอดบัญชีและรายงานจากระบบเดิม" in html
    assert "ต้องให้คนยืนยัน" in html
    assert "ผ่าน 2/2" in html

    assert (training_root / "train_pkg_01" / "verification.json").is_file()
    verif = json.loads((training_root / "train_pkg_01" / "verification.json").read_text(encoding="utf-8"))
    assert verif["technical_status"] == "passed"
    assert not (training_root.parent / ".upload_tmp").exists()

    assert client.post("/datasets/select", data={"dataset_id": "train_pkg_01"}).status_code == 302
    assert client.get("/explore").status_code == 200


def test_flow1_corrupt_sqlite_matching_manifest_fails_and_is_not_published(tmp_path):
    """A training package whose SHA-256 and manifest match a corrupt SQLite must FAIL and never publish."""
    pkg_zip = tmp_path / "corrupt_pkg.zip"
    digest = _build_training_package(
        tmp_path / "holder",
        pkg_zip,
        "corrupt_pkg",
        replace_and_rehash={"audit.sqlite": b"not-a-valid-sqlite-database-at-all"},
    )

    app, training_root, _ = _make_app(tmp_path)
    client = app.test_client()
    token = _csrf_token(client)

    # HTML form submission
    resp = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "corrupt_pkg.zip"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "ไม่เผยแพร่" in resp.get_data(as_text=True)
    assert not (training_root / "corrupt_pkg").exists()
    assert client.post("/datasets/select", data={"dataset_id": "corrupt_pkg"}).status_code == 400

    # JSON async polling submission
    async_resp = client.post(
        "/datasets/receive-training",
        headers={"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": token},
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "corrupt_pkg.zip"),
        },
        content_type="multipart/form-data",
    )
    assert async_resp.status_code == 202
    final = _poll_until_done(client, async_resp.get_json()["status_url"])
    assert final["status"] == "failed"
    assert final["error"]
    assert not (training_root / "corrupt_pkg").exists()


def test_flow1_relationship_mismatch_fails_and_is_not_published(tmp_path):
    """A training package with valid SQLite but mismatched relationship counts must FAIL and never publish."""
    pkg_zip = tmp_path / "bad_rel.zip"
    digest = _build_training_package(
        tmp_path / "holder", pkg_zip, "bad_rel_pkg", mismatch_relationship=True
    )

    app, training_root, _ = _make_app(tmp_path)
    client = app.test_client()
    token = _csrf_token(client)

    resp = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "bad_rel.zip"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "ความสัมพันธ์" in resp.get_data(as_text=True)
    assert not (training_root / "bad_rel_pkg").exists()
    assert client.post("/datasets/select", data={"dataset_id": "bad_rel_pkg"}).status_code == 400


def test_flow1_rejects_wrong_sha256_extra_files_and_overwrite(tmp_path):
    pkg_zip = tmp_path / "train_pkg_02.zip"
    digest = _build_training_package(tmp_path / "holder", pkg_zip, "train_pkg_02")
    wrong_digest = ("0" if digest[0] != "0" else "1") + digest[1:]

    app, training_root, _ = _make_app(tmp_path)
    client = app.test_client()
    token = _csrf_token(client)

    bad = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": wrong_digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "train_pkg_02.zip"),
        },
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400
    assert "SHA-256" in bad.get_data(as_text=True)
    assert not (training_root / "train_pkg_02").exists()

    extra_zip = tmp_path / "extra.zip"
    extra_digest = _build_training_package(
        tmp_path / "holder2", extra_zip, "train_extra", extra={"train_extra/payload.exe": b"MZ"}
    )
    bad_extra = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": extra_digest,
            "package_zip": (io.BytesIO(extra_zip.read_bytes()), "extra.zip"),
        },
        content_type="multipart/form-data",
    )
    assert bad_extra.status_code == 400
    assert "ไฟล์เกินขอบเขต" in bad_extra.get_data(as_text=True)
    assert not (training_root / "train_extra").exists()

    sym_zip = tmp_path / "sym.zip"
    sym_digest = _build_training_package(tmp_path / "holder3", sym_zip, "train_sym", add_symlink=True)
    bad_sym = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": sym_digest,
            "package_zip": (io.BytesIO(sym_zip.read_bytes()), "sym.zip"),
        },
        content_type="multipart/form-data",
    )
    assert bad_sym.status_code == 400
    assert not (training_root / "train_sym").exists()

    ok = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "train_pkg_02.zip"),
        },
        content_type="multipart/form-data",
    )
    assert ok.status_code == 303
    before_meta = (training_root / "train_pkg_02" / "metadata.json").read_bytes()
    dup = client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "train_pkg_02.zip"),
        },
        content_type="multipart/form-data",
    )
    assert dup.status_code == 400
    assert "มี Dataset ID" in dup.get_data(as_text=True)
    assert (training_root / "train_pkg_02" / "metadata.json").read_bytes() == before_meta


def test_flow1_async_json_progress_polling(tmp_path):
    pkg_zip = tmp_path / "train_async.zip"
    digest = _build_training_package(tmp_path / "holder", pkg_zip, "train_async")
    app, _, _ = _make_app(tmp_path)
    client = app.test_client()
    token = _csrf_token(client)

    resp = client.post(
        "/datasets/receive-training",
        headers={"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": token},
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "train_async.zip"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 202
    payload = resp.get_json()
    final = _poll_until_done(client, payload["status_url"])
    assert final["status"] == "completed"
    assert final["percent"] == 100
    assert final["result"]["dataset_id"] == "train_async"
    assert final["result"]["technical_verification"]["technical_status"] == "passed"
    assert final["result"]["accounting_reconciliation"]["status"] == "pending_human_verification"
    raw_json = json.dumps(final, ensure_ascii=False)
    assert "สมาชิกสังเคราะห์" not in raw_json


# ---------------------------------------------------------------------------
# Flow 2: Import Own Agency DBF/FPT (Folder Path & Uploaded ZIP)
# ---------------------------------------------------------------------------

def test_flow2_agency_folder_import_labels_isolates_verifies_and_prevents_overwrite(tmp_path):
    dbf_dir = tmp_path / "agency_source_copy"
    write_synthetic_dbf(dbf_dir, with_memo=True)
    before_dbf = (dbf_dir / "SAMPLE.DBF").read_bytes()
    before_fpt = (dbf_dir / "SAMPLE.FPT").read_bytes()

    app, training_root, private_root = _make_app(tmp_path)
    client = app.test_client()
    token = _unlock_agency(client, app)

    resp = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": f'"{dbf_dir}"',
            "dataset_id": "coop_2569_q4",
            "display_name": "ชุดข้อมูลหน่วยงานทดสอบ 2569",
            "encoding": "cp874",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    assert (private_root / "coop_2569_q4" / "audit.sqlite").is_file()
    assert (private_root / "coop_2569_q4" / "verification.json").is_file()
    assert not (training_root / "coop_2569_q4").exists()

    assert (dbf_dir / "SAMPLE.DBF").read_bytes() == before_dbf
    assert (dbf_dir / "SAMPLE.FPT").read_bytes() == before_fpt

    metadata = json.loads((private_root / "coop_2569_q4" / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["data_classification"] == AGENCY_RAW_CLASSIFICATION
    assert metadata["privacy_label"] == AGENCY_RAW_LABEL
    assert metadata["storage_scope"] == "private_outside_workspace"
    assert metadata["tables"] == {"SAMPLE": 2}

    assert AGENCY_RAW_LABEL in html
    assert "ผลตรวจโครงสร้างและจำนวนแถว (อัตโนมัติ)" in html
    assert "ผ่านทางเทคนิค" in html
    assert "เทียบยอดบัญชีและรายงานจากระบบเดิม" in html
    assert "ต้องให้คนยืนยัน" in html
    assert "นอก Git / นอกพื้นที่ทำงาน AI" in html

    assert client.post("/datasets/select", data={"dataset_id": "coop_2569_q4"}).status_code == 302
    explore_html = client.get("/explore?table=SAMPLE").get_data(as_text=True)
    assert AGENCY_RAW_LABEL in explore_html
    assert "ผ่านการตรวจทางเทคนิค" in explore_html
    assert "ตัวอย่าง" in explore_html
    assert "บันทึกสังเคราะห์" in explore_html

    dup = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "coop_2569_q4",
            "display_name": "ทับชุดเดิม",
            "encoding": "cp874",
        },
    )
    assert dup.status_code == 400
    assert "มี Dataset ID" in dup.get_data(as_text=True)


def test_flow2_agency_import_verifier_failure_fails_and_does_not_publish(tmp_path, monkeypatch):
    """If technical verifier returns failed on staged agency import, nothing is published."""
    dbf_dir = tmp_path / "agency_source"
    write_synthetic_dbf(dbf_dir, with_memo=True)

    def _failing_verify(dataset_id: str, output_root, write: bool = True):
        return {
            "dataset_id": dataset_id,
            "technical_status": "failed",
            "checked_at": "2026-12-13T00:00:00+00:00",
            "checks": [
                {"id": "sqlite_integrity", "status": "failed", "message": "simulated integrity failure"}
            ],
        }

    monkeypatch.setattr(dataset_intake, "verify_dataset", _failing_verify)
    app, _, private_root = _make_app(tmp_path)
    client = app.test_client()
    token = _unlock_agency(client, app)

    resp = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "unverified_agency",
            "display_name": "ไม่ควรเผยแพร่",
            "encoding": "cp874",
        },
    )
    assert resp.status_code == 400
    html = resp.get_data(as_text=True)
    assert "ตัวตรวจรับทางเทคนิคไม่ผ่าน" in html
    assert "sqlite_integrity" in html
    assert not (private_root / "unverified_agency").exists()
    assert not any(p.name.startswith(".unverified_agency") for p in private_root.iterdir())
    assert client.post("/datasets/select", data={"dataset_id": "unverified_agency"}).status_code == 400


@pytest.mark.parametrize("top_folder", ["", "coop_export"])
def test_flow2_agency_dbf_zip_import_flat_and_single_folder(tmp_path, top_folder):
    dbf_dir = tmp_path / "dbf_src"
    write_synthetic_dbf(dbf_dir, with_memo=True)
    zip_path = tmp_path / "agency.zip"
    _make_dbf_zip(dbf_dir, zip_path, top_folder=top_folder)

    app, training_root, private_root = _make_app(tmp_path)
    client = app.test_client()
    token = _unlock_agency(client, app)
    dataset_id = "agency_zip_flat" if not top_folder else "agency_zip_nested"

    resp = client.post(
        "/datasets/import-agency",
        headers={"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": token},
        data={
            "csrf_token": token,
            "source_mode": "zip",
            "ack_agency_use": "yes",
            "dataset_id": dataset_id,
            "display_name": "ทดสอบ ZIP หน่วยงาน",
            "encoding": "cp874",
            "dbf_zip": (io.BytesIO(zip_path.read_bytes()), "agency.zip"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 202
    final = _poll_until_done(client, resp.get_json()["status_url"])
    assert final["status"] == "completed"
    assert final["result"]["data_classification"] == AGENCY_RAW_CLASSIFICATION
    assert final["result"]["privacy_label"] == AGENCY_RAW_LABEL
    assert final["result"]["technical_verification"]["technical_status"] == "passed"
    assert final["result"]["accounting_reconciliation"]["status"] == "pending_human_verification"

    assert (private_root / dataset_id / "audit.sqlite").is_file()
    assert not (training_root / dataset_id).exists()
    assert not (private_root / ".staging").exists()
    assert not (private_root / ".upload_tmp").exists()


def test_flow2_cross_root_id_collision_is_refused(tmp_path):
    pkg_zip = tmp_path / "shared_id.zip"
    digest = _build_training_package(tmp_path / "holder", pkg_zip, "shared_id")
    dbf_dir = tmp_path / "dbf_src"
    write_synthetic_dbf(dbf_dir)

    app, _, private_root = _make_app(tmp_path)
    client = app.test_client()
    token = _unlock_agency(client, app)

    assert client.post(
        "/datasets/receive-training",
        data={
            "csrf_token": token,
            "expected_sha256": digest,
            "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "shared_id.zip"),
        },
        content_type="multipart/form-data",
    ).status_code == 303

    collision = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "shared_id",
            "display_name": "ชื่อชนกับชุดอบรม",
            "encoding": "cp874",
        },
    )
    assert collision.status_code == 400
    assert "มี Dataset ID" in collision.get_data(as_text=True)
    assert not (private_root / "shared_id").exists()


# ---------------------------------------------------------------------------
# Review Item 2: Source Folder Outside Workspace/Git & Symlink Refusal
# ---------------------------------------------------------------------------

def test_flow2_rejects_source_folder_inside_workspace_git_or_symlinks(tmp_path):
    fake_workspace = tmp_path / "repo_workspace"
    ws_source = fake_workspace / "real_coop_copy"
    write_synthetic_dbf(ws_source)

    git_dir = tmp_path / "other_git_repo"
    (git_dir / ".git").mkdir(parents=True)
    git_source = git_dir / "dbf_copy"
    write_synthetic_dbf(git_source)

    outside_real = tmp_path / "outside_real"
    write_synthetic_dbf(outside_real, with_memo=True)

    symlink_folder = tmp_path / "link_to_outside"
    symlink_folder.symlink_to(outside_real, target_is_directory=True)

    file_symlink_dir = tmp_path / "dir_with_symlink_dbf"
    file_symlink_dir.mkdir()
    (file_symlink_dir / "SAMPLE.DBF").symlink_to(outside_real / "SAMPLE.DBF")
    (file_symlink_dir / "SAMPLE.FPT").write_bytes((outside_real / "SAMPLE.FPT").read_bytes())

    app, _, private_root = _make_app(tmp_path, WORKSPACE_ROOT=fake_workspace)
    client = app.test_client()
    token = _unlock_agency(client, app)

    cases = [
        (ws_source, "ws_src_blocked", "พื้นที่ทำงาน AI"),
        (git_source, "git_src_blocked", ".git"),
        (symlink_folder, "sym_dir_blocked", "symbolic link"),
        (file_symlink_dir, "sym_file_blocked", "symbolic link"),
    ]
    for folder, dataset_id, expected_phrase in cases:
        resp = client.post(
            "/datasets/import-agency",
            data={
                "csrf_token": token,
                "source_mode": "folder",
                "ack_agency_use": "yes",
                "source_folder": str(folder),
                "dataset_id": dataset_id,
                "display_name": "ไม่ควรอ่าน",
                "encoding": "cp874",
            },
        )
        assert resp.status_code == 400, f"expected 400 for {dataset_id}"
        assert expected_phrase in resp.get_data(as_text=True)
        assert not (private_root / dataset_id).exists()


# ---------------------------------------------------------------------------
# Review Item 3: Cross-Origin & CSRF Protection (HTML + JS Modes)
# ---------------------------------------------------------------------------

def test_intake_post_rejects_cross_origin_and_missing_csrf_in_html_and_js_modes(tmp_path):
    dbf_dir = tmp_path / "dbf_src"
    write_synthetic_dbf(dbf_dir)
    pkg_zip = tmp_path / "pkg.zip"
    digest = _build_training_package(tmp_path / "holder", pkg_zip, "csrf_pkg")

    app, training_root, private_root = _make_app(tmp_path)
    client = app.test_client()
    token = _csrf_token(client)

    # 1. Cross-Origin header rejected on both HTML form and JS fetch modes (even with valid token!)
    for headers in (
        {"Origin": "https://evil.example"},
        {"Origin": "http://127.0.0.1:9999"},
        {"Origin": "null"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Referer": "https://evil.example/phish"},
    ):
        for js_mode in (False, True):
            req_headers = dict(headers)
            if js_mode:
                req_headers.update({"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": token})
            r1 = client.post(
                "/datasets/import-agency",
                headers=req_headers,
                data={
                    "csrf_token": token,
                    "source_mode": "folder",
                    "ack_agency_use": "yes",
                    "source_folder": str(dbf_dir),
                    "dataset_id": "evil_agency",
                    "display_name": "cross origin",
                    "encoding": "cp874",
                },
            )
            assert r1.status_code == 403, f"expected 403 for headers={headers} js={js_mode}"
            r2 = client.post(
                "/datasets/receive-training",
                headers=req_headers,
                data={
                    "csrf_token": token,
                    "expected_sha256": digest,
                    "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "pkg.zip"),
                },
                content_type="multipart/form-data",
            )
            assert r2.status_code == 403, f"expected 403 for headers={headers} js={js_mode}"

    # 2. Missing or forged CSRF token rejected in both HTML form and JS fetch modes
    for bad_token in ("", "forged-token-value"):
        for js_mode in (False, True):
            req_headers = {"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": bad_token} if js_mode else {}
            r_agency = client.post(
                "/datasets/import-agency",
                headers=req_headers,
                data={
                    "csrf_token": bad_token,
                    "source_mode": "folder",
                    "ack_agency_use": "yes",
                    "source_folder": str(dbf_dir),
                    "dataset_id": "no_csrf_agency",
                    "display_name": "no csrf",
                    "encoding": "cp874",
                },
            )
            assert r_agency.status_code == 403
            r_train = client.post(
                "/datasets/receive-training",
                headers=req_headers,
                data={
                    "csrf_token": bad_token,
                    "expected_sha256": digest,
                    "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "pkg.zip"),
                },
                content_type="multipart/form-data",
            )
            assert r_train.status_code == 403

    # 3. Cross-origin on /datasets/select and /datasets/clear also rejected
    assert client.post("/datasets/select", headers={"Origin": "https://evil.example"}, data={"dataset_id": "x"}).status_code == 403
    assert client.post("/datasets/clear", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403

    assert not (training_root / "csrf_pkg").exists()
    assert not (private_root / "evil_agency").exists()
    assert not (private_root / "no_csrf_agency").exists()


def test_trusted_hosts_blocks_dns_rebinding_and_allows_local_hosts_with_ports(tmp_path):
    """Reject untrusted Host headers on GET and POST (DNS rebinding) while allowing 127.0.0.1:<port> and localhost:<port>."""
    dbf_dir = tmp_path / "dbf_src"
    write_synthetic_dbf(dbf_dir, with_memo=True)
    pkg_zip = tmp_path / "pkg.zip"
    digest = _build_training_package(tmp_path / "holder", pkg_zip, "rebind_pkg")

    app, training_root, private_root = _make_app(tmp_path)
    client = app.test_client()
    # Obtain a valid session CSRF token from a legitimate localhost visit to simulate a worst-case attacker.
    valid_token = _csrf_token(client)

    # 1. Untrusted Host headers must be rejected immediately on GET and POST without writing files.
    for bad_host in ("evil.example", "evil.example:8080", "127.0.0.1.evil.example", "localhost.evil.example", "sub.localhost"):
        assert client.get("/", headers={"Host": bad_host}).status_code == 400
        get_ds = client.get("/datasets", headers={"Host": bad_host})
        assert get_ds.status_code == 400
        assert "csrf_token" not in get_ds.get_data(as_text=True)

        bad_origin = f"http://{bad_host}"
        for js_mode in (False, True):
            req_headers = {"Host": bad_host, "Origin": bad_origin}
            if js_mode:
                req_headers.update({"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": valid_token})

            r_agency = client.post(
                "/datasets/import-agency",
                headers=req_headers,
                data={
                    "csrf_token": valid_token,
                    "source_mode": "folder",
                    "ack_agency_use": "yes",
                    "source_folder": str(dbf_dir),
                    "dataset_id": "rebind_agency",
                    "display_name": "DNS rebinding attempt",
                    "encoding": "cp874",
                },
            )
            assert r_agency.status_code == 400, f"expected 400 for Host={bad_host} js={js_mode}"

            r_train = client.post(
                "/datasets/receive-training",
                headers=req_headers,
                data={
                    "csrf_token": valid_token,
                    "expected_sha256": digest,
                    "package_zip": (io.BytesIO(pkg_zip.read_bytes()), "pkg.zip"),
                },
                content_type="multipart/form-data",
            )
            assert r_train.status_code == 400, f"expected 400 for Host={bad_host} js={js_mode}"

    assert not (private_root / "rebind_agency").exists()
    assert not (training_root / "rebind_pkg").exists()
    assert not (training_root.parent / ".upload_tmp").exists()
    assert not (private_root / ".upload_tmp").exists()

    # 2. Legitimate local hosts on custom ports (127.0.0.1:<port> and localhost:<port>) work normally.
    for host, dataset_id in (("127.0.0.1:8080", "local_ip_8080"), ("127.0.0.1:9090", "local_ip_9090"), ("localhost:5055", "local_name_5055")):
        local_client = app.test_client()
        tok = _unlock_agency(local_client, app, host=host)
        post_resp = local_client.post(
            "/datasets/import-agency",
            headers={"Host": host, "Origin": f"http://{host}"},
            data={
                "csrf_token": tok,
                "source_mode": "folder",
                "ack_agency_use": "yes",
                "source_folder": str(dbf_dir),
                "dataset_id": dataset_id,
                "display_name": f"ทดสอบ {host}",
                "encoding": "cp874",
            },
        )
        assert post_resp.status_code == 303, f"expected 303 for Host={host}, got {post_resp.status_code}"
        assert (private_root / dataset_id / "audit.sqlite").is_file()


# ---------------------------------------------------------------------------
# Local User Authentication: Two-Client Isolation Across All 5 Surfaces
# ---------------------------------------------------------------------------

def test_two_clients_agency_data_isolation_across_all_surfaces(tmp_path):
    """Authorized Client A can import/list/select/explore/run module/export/view job;
    fresh Client B cannot unlock with CSRF token and sees zero agency names, IDs, job details, or row values.
    """
    dbf_dir = tmp_path / "agency_real_like"
    write_synthetic_dbf(dbf_dir, with_memo=True)

    app, _, private_root = _make_app(tmp_path)
    server_code = app.extensions["cats_agency_access_code"]
    assert len(server_code) >= 20
    client_a = app.test_client()
    client_b = app.test_client()

    # The local access code must never be handed out by the web page.
    initial_html = client_a.get("/datasets").get_data(as_text=True)
    assert server_code not in initial_html
    assert "CATS_NEXT_AGENCY_ACCESS_CODE" not in initial_html

    # Client B cannot unlock using the page's CSRF token or a wrong/blank passcode.
    token_b = _csrf_token(client_b)
    for bad_code in ("", "wrong-code", token_b):
        resp = client_b.post(
            "/datasets/agency-auth/unlock",
            data={"csrf_token": token_b, "access_code": bad_code},
        )
        assert resp.status_code == 403

    # Client A unlocks with the out-of-band console code and imports an agency dataset (async job).
    token_a = _unlock_agency(client_a, app)
    async_resp = client_a.post(
        "/datasets/import-agency",
        headers={"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": token_a},
        data={
            "csrf_token": token_a,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "coop_secret_2569",
            "display_name": "สหกรณ์ลับสังเคราะห์ 2569",
            "encoding": "cp874",
        },
    )
    assert async_resp.status_code == 202
    job_info = async_resp.get_json()
    job_id = job_info["job_id"]
    final = _poll_until_done(client_a, job_info["status_url"])
    assert final["status"] == "completed"
    assert (private_root / "coop_secret_2569" / "audit.sqlite").is_file()

    # --- Client A (authorized) works across all 5 surfaces ---
    assert "สหกรณ์ลับสังเคราะห์ 2569" in client_a.get("/datasets").get_data(as_text=True)
    assert "1 ชุดพร้อมใช้" in client_a.get("/").get_data(as_text=True)
    assert client_a.post("/datasets/select", data={"dataset_id": "coop_secret_2569"}).status_code == 302
    exp_a = client_a.get("/explore?table=SAMPLE")
    assert exp_a.status_code == 200
    assert "no-store" in exp_a.headers.get("Cache-Control", "")
    assert "บันทึกสังเคราะห์" in exp_a.get_data(as_text=True)
    mod_a = client_a.get("/audit/sample/completeness/?table=SAMPLE&field=AMOUNT")
    assert mod_a.status_code == 200
    assert "completed_with_exception" in mod_a.get_data(as_text=True)
    csv_a = client_a.get("/audit/sample/completeness/export?table=SAMPLE&field=AMOUNT&format=csv")
    assert csv_a.status_code == 200
    assert "no-store" in csv_a.headers.get("Cache-Control", "")
    assert "coop_secret_2569" in csv_a.get_data(as_text=True)
    xlsx_a = client_a.get("/audit/sample/completeness/export?table=SAMPLE&field=AMOUNT&format=xlsx")
    assert xlsx_a.status_code == 200
    assert len(xlsx_a.data) > 100
    assert client_a.get(f"/datasets?job={job_id}").status_code == 200

    # --- Client B (fresh unauthorized client) sees ZERO agency names, IDs, job details, or row values ---
    forbidden_leaks = (
        "coop_secret_2569",
        "สหกรณ์ลับสังเคราะห์ 2569",
        "A001",
        "A003",
        "บันทึกสังเคราะห์",
        server_code,
    )

    # 1. Dataset lists (/ and /datasets)
    home_b = client_b.get("/").get_data(as_text=True)
    assert "0 ชุดพร้อมใช้" in home_b
    ds_b = client_b.get("/datasets").get_data(as_text=True)
    assert "data-agency-auth-locked" in ds_b
    for leak in forbidden_leaks:
        assert leak not in home_b
        assert leak not in ds_b

    # 2. Selecting the agency dataset is refused without leaking its name
    sel_b = client_b.post("/datasets/select", data={"dataset_id": "coop_secret_2569"})
    assert sel_b.status_code in (400, 403)
    for leak in forbidden_leaks:
        assert leak not in sel_b.get_data(as_text=True)

    # 3 & 4. Explorer, module, and CSV/XLSX exports (even if session somehow held the agency dataset_id)
    with client_b.session_transaction() as sess:
        sess["dataset_id"] = "coop_secret_2569"

    exp_b = client_b.get("/explore?table=SAMPLE").get_data(as_text=True)
    assert "ยังไม่ได้เลือกชุดข้อมูล" in exp_b
    mod_b = client_b.get("/audit/sample/completeness/?table=SAMPLE&field=AMOUNT").get_data(as_text=True)
    assert "completed_with_exception" not in mod_b
    csv_b = client_b.get("/audit/sample/completeness/export?table=SAMPLE&field=AMOUNT&format=csv")
    assert csv_b.status_code == 400
    xlsx_b = client_b.get("/audit/sample/completeness/export?table=SAMPLE&field=AMOUNT&format=xlsx")
    assert xlsx_b.status_code == 400
    for body in (exp_b, mod_b, csv_b.get_data(as_text=True), xlsx_b.get_data(as_text=True)):
        for leak in forbidden_leaks:
            assert leak not in body

    # 5. Job status JSON, job query page, and agency import POST
    job_json_b = client_b.get(f"/datasets/jobs/{job_id}")
    assert job_json_b.status_code == 403
    for leak in forbidden_leaks:
        assert leak not in job_json_b.get_data(as_text=True)

    job_page_b = client_b.get(f"/datasets?job={job_id}")
    assert job_page_b.status_code == 403
    for leak in forbidden_leaks:
        assert leak not in job_page_b.get_data(as_text=True)

    imp_b = client_b.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token_b,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "unauth_import_attempt",
            "display_name": "ไม่ได้รับอนุญาต",
            "encoding": "cp874",
        },
    )
    assert imp_b.status_code == 403
    assert not (private_root / "unauth_import_attempt").exists()

    # --- Client A locks access -> immediately loses access to agency dataset & job status ---
    lock_a = client_a.post("/datasets/agency-auth/lock", data={"csrf_token": token_a})
    assert lock_a.status_code == 303
    assert "coop_secret_2569" not in client_a.get("/datasets").get_data(as_text=True)
    assert "ยังไม่ได้เลือกชุดข้อมูล" in client_a.get("/explore?table=SAMPLE").get_data(as_text=True)
    assert client_a.get("/audit/sample/completeness/export?table=SAMPLE&field=AMOUNT&format=csv").status_code == 400
    assert client_a.get(f"/datasets/jobs/{job_id}").status_code == 403


def test_env_var_cannot_set_weak_or_fixed_agency_access_code(tmp_path, monkeypatch):
    """Environment variables must never allow setting a short or fixed agency access code."""
    monkeypatch.setenv("CATS_NEXT_AGENCY_ACCESS_CODE", "1234")
    app1, _, _ = _make_app(tmp_path)
    app2, _, _ = _make_app(tmp_path)

    code1 = app1.extensions["cats_agency_access_code"]
    code2 = app2.extensions["cats_agency_access_code"]
    assert code1 != "1234" and code2 != "1234"
    assert len(code1) >= 20 and len(code2) >= 20
    assert code1 != code2

    client = app1.test_client()
    token = _csrf_token(client)
    resp = client.post(
        "/datasets/agency-auth/unlock",
        data={"csrf_token": token, "access_code": "1234"},
    )
    assert resp.status_code == 403

    # Also ensure the removed env var option is gone from docs and templates.
    repo_root = Path(__file__).resolve().parent.parent
    assert "CATS_NEXT_AGENCY_ACCESS_CODE" not in (repo_root / "docs" / "ui-guidelines.md").read_text(encoding="utf-8")
    assert "CATS_NEXT_AGENCY_ACCESS_CODE" not in (repo_root / "templates" / "datasets.html").read_text(encoding="utf-8")


def test_old_session_and_old_code_rejected_after_server_restart(tmp_path):
    """After server restart, previous session cookies and previous access codes cannot access agency data."""
    dbf_dir = tmp_path / "agency_restart_src"
    write_synthetic_dbf(dbf_dir, with_memo=True)

    # First server start: unlock, import, select, and capture the session cookie.
    app1, _, private_root = _make_app(tmp_path, SECRET_KEY="same-key-to-test-boot-nonce")
    client1 = app1.test_client()
    token1 = _unlock_agency(client1, app1)
    assert client1.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token1,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "coop_restart_01",
            "display_name": "ชุดทดสอบรีสตาร์ต",
            "encoding": "cp874",
        },
    ).status_code == 303
    assert client1.post("/datasets/select", data={"dataset_id": "coop_restart_01"}).status_code == 302
    assert (private_root / "coop_restart_01" / "audit.sqlite").is_file()
    old_cookie = client1.get_cookie("session")
    assert old_cookie is not None
    old_code = app1.extensions["cats_agency_access_code"]

    # Second server start (simulated restart on the same storage, even with the same SECRET_KEY):
    app2, _, _ = _make_app(tmp_path, SECRET_KEY="same-key-to-test-boot-nonce")
    assert app2.extensions["cats_agency_access_code"] != old_code
    client2 = app2.test_client()
    client2.set_cookie("session", old_cookie.value)

    # Replaying the old session cookie must NOT grant access to agency datasets, Explorer, export, or import.
    ds2 = client2.get("/datasets").get_data(as_text=True)
    assert "data-agency-auth-locked" in ds2
    assert "coop_restart_01" not in ds2
    assert "ชุดทดสอบรีสตาร์ต" not in ds2

    exp2 = client2.get("/explore?table=SAMPLE").get_data(as_text=True)
    assert "ยังไม่ได้เลือกชุดข้อมูล" in exp2
    assert "บันทึกสังเคราะห์" not in exp2

    assert client2.get("/audit/sample/completeness/export?table=SAMPLE&field=AMOUNT&format=csv").status_code == 400

    token2 = _csrf_token(client2)
    assert client2.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token2,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(dbf_dir),
            "dataset_id": "coop_restart_02",
            "display_name": "ไม่ควรผ่านด้วย session เก่า",
            "encoding": "cp874",
        },
    ).status_code == 403

    # Old access code from app1 must also fail on app2.
    assert client2.post(
        "/datasets/agency-auth/unlock",
        data={"csrf_token": token2, "access_code": old_code},
    ).status_code == 403

    # Fresh code from app2 unlocks cleanly.
    _unlock_agency(client2, app2)
    assert "coop_restart_01" in client2.get("/datasets").get_data(as_text=True)


# ---------------------------------------------------------------------------
# ZIP Security, Size, Out-of-Scope & Path Traversal Refusal BEFORE Extraction
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "members,match",
    [
        ({"../escape.dbf": b"x"}, "path"),
        ({"sub/../../escape.dbf": b"x"}, "path"),
        ({"/abs/SAMPLE.DBF": b"x"}, "root"),
        ({r"C:\evil\SAMPLE.DBF": b"x"}, "root"),
        ({r"..\evil.dbf": b"x"}, "path"),
        ({"SAMPLE.DBF": b"x", "README.txt": b"hi"}, "เกินขอบเขต"),
        ({"SAMPLE.DBF": b"x", "tool.exe": b"MZ"}, "เกินขอบเขต"),
        ({"a/b/SAMPLE.DBF": b"x"}, "ซ้อน"),
        ({"a/SAMPLE.DBF": b"x", "b/OTHER.DBF": b"x"}, "มากกว่า 1"),
        ({"SAMPLE.DBF": b"x", "sample.dbf": b"y"}, "ซ้ำ"),
        ({"ONLY_MEMO.FPT": b"x"}, "ไม่พบไฟล์ .DBF"),
    ],
)
def test_dbf_zip_preflight_rejects_bad_paths_and_out_of_scope_files_before_extract(tmp_path, members, match):
    bad_zip = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad_zip, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    target = tmp_path / "extract_target"
    target.mkdir()
    with pytest.raises(IntakeError, match=match):
        extract_dbf_zip_safely(bad_zip, target, IntakeLimits())
    assert list(target.iterdir()) == []


def test_dbf_zip_preflight_rejects_symlink_encrypted_oversized_and_too_many_files(tmp_path):
    target = tmp_path / "extract"
    target.mkdir()

    sym_zip = tmp_path / "sym.zip"
    with zipfile.ZipFile(sym_zip, "w") as archive:
        info = zipfile.ZipInfo("SAMPLE.DBF")
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, b"/etc/passwd")
    with pytest.raises(IntakeError, match="symbolic link"):
        extract_dbf_zip_safely(sym_zip, target, IntakeLimits())
    assert list(target.iterdir()) == []

    enc_zip = tmp_path / "enc.zip"
    with zipfile.ZipFile(enc_zip, "w") as archive:
        archive.writestr("SAMPLE.DBF", b"secret")
    raw = bytearray(enc_zip.read_bytes())
    raw[6] |= 0x01
    cd_pos = raw.index(b"PK\x01\x02")
    raw[cd_pos + 8] |= 0x01
    enc_zip.write_bytes(bytes(raw))
    with pytest.raises(IntakeError, match="เข้ารหัส"):
        extract_dbf_zip_safely(enc_zip, target, IntakeLimits())
    assert list(target.iterdir()) == []

    bomb_zip = tmp_path / "bomb.zip"
    with zipfile.ZipFile(bomb_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("SAMPLE.DBF", b"\0" * 50_000)
    tiny_limits = IntakeLimits(max_agency_zip_bytes=100_000, max_zip_uncompressed_bytes=10_000, max_zip_member_bytes=10_000)
    with pytest.raises(IntakeError, match="ขนาด"):
        extract_dbf_zip_safely(bomb_zip, target, tiny_limits)
    assert list(target.iterdir()) == []

    many_zip = tmp_path / "many.zip"
    with zipfile.ZipFile(many_zip, "w") as archive:
        for i in range(5):
            archive.writestr(f"T{i}.DBF", b"x")
    with pytest.raises(IntakeError, match="จำนวนรายการ"):
        extract_dbf_zip_safely(many_zip, target, IntakeLimits(max_zip_files=3))
    assert list(target.iterdir()) == []

    app, _, _ = _make_app(tmp_path, MAX_AGENCY_ZIP_BYTES=1024, MAX_CONTENT_LENGTH=1024 * 1024)
    client = app.test_client()
    token = _unlock_agency(client, app)
    big_bytes = b"PK\x03\x04" + (b"A" * 4096)
    resp = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "zip",
            "ack_agency_use": "yes",
            "dataset_id": "too_big",
            "display_name": "ไฟล์ใหญ่เกินกำหนด",
            "encoding": "cp874",
            "dbf_zip": (io.BytesIO(big_bytes), "big.zip"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "ขนาดเกินกำหนด" in resp.get_data(as_text=True)


# ---------------------------------------------------------------------------
# Destination Workspace / Git Isolation & Sanitized Error Guarantees
# ---------------------------------------------------------------------------

def test_agency_storage_inside_workspace_or_git_repo_is_refused(tmp_path):
    fake_workspace = tmp_path / "workspace"
    fake_workspace.mkdir()
    with pytest.raises(IntakeError, match="นอกโฟลเดอร์ Git และพื้นที่ทำงาน AI"):
        ensure_outside_workspace_and_git(fake_workspace / "local_data" / "private", workspace_root=fake_workspace)

    git_repo = tmp_path / "some_git_repo"
    (git_repo / ".git").mkdir(parents=True)
    with pytest.raises(IntakeError, match=".git"):
        ensure_outside_workspace_and_git(git_repo / "agency_out", workspace_root=fake_workspace)

    dbf_dir = tmp_path / "dbf_src"
    write_synthetic_dbf(dbf_dir)
    zip_path = tmp_path / "agency.zip"
    _make_dbf_zip(dbf_dir, zip_path)
    app, _, _ = _make_app(
        tmp_path,
        WORKSPACE_ROOT=fake_workspace,
        PRIVATE_DATASETS_ROOT=fake_workspace / "inside_private",
    )
    client = app.test_client()
    token = _unlock_agency(client, app)
    resp = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "zip",
            "ack_agency_use": "yes",
            "dataset_id": "blocked_inside_repo",
            "display_name": "ไม่ควรบันทึกใน repo",
            "encoding": "cp874",
            "dbf_zip": (io.BytesIO(zip_path.read_bytes()), "agency.zip"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "นอกโฟลเดอร์ Git และพื้นที่ทำงาน AI" in resp.get_data(as_text=True)
    assert not (fake_workspace / "inside_private").exists()


def test_failed_import_never_leaks_record_values_in_html_or_json(tmp_path):
    bad_dir = tmp_path / "bad_dbf"
    write_synthetic_dbf(bad_dir, bad_numeric=True, with_memo=True)
    app, _, private_root = _make_app(tmp_path)
    client = app.test_client()
    token = _unlock_agency(client, app)

    html_resp = client.post(
        "/datasets/import-agency",
        data={
            "csrf_token": token,
            "source_mode": "folder",
            "ack_agency_use": "yes",
            "source_folder": str(bad_dir),
            "dataset_id": "bad_agency_01",
            "display_name": "ทดสอบผิดพลาด",
            "encoding": "cp874",
        },
    )
    assert html_resp.status_code == 400
    html = html_resp.get_data(as_text=True)
    assert "นำเข้าไม่สำเร็จ" in html
    result_section = html[html.index('id="intake-result"'):html.index("</section>", html.index('id="intake-result"'))]
    for secret_value in ("ตัวอย่าง", "A001", "not-a-number", "บันทึกสังเคราะห์"):
        assert secret_value not in result_section
    assert not (private_root / "bad_agency_01").exists()

    zip_path = tmp_path / "bad_agency.zip"
    _make_dbf_zip(bad_dir, zip_path)
    async_resp = client.post(
        "/datasets/import-agency",
        headers={"X-Requested-With": "fetch", "Accept": "application/json", "X-CSRF-Token": token},
        data={
            "csrf_token": token,
            "source_mode": "zip",
            "ack_agency_use": "yes",
            "dataset_id": "bad_agency_02",
            "display_name": "ทดสอบผิดพลาด ZIP",
            "encoding": "cp874",
            "dbf_zip": (io.BytesIO(zip_path.read_bytes()), "bad_agency.zip"),
        },
        content_type="multipart/form-data",
    )
    assert async_resp.status_code == 202
    final = _poll_until_done(client, async_resp.get_json()["status_url"])
    assert final["status"] == "failed"
    assert final["error"]
    raw_json = json.dumps(final, ensure_ascii=False)
    for secret_value in ("ตัวอย่าง", "A001", "not-a-number", "บันทึกสังเคราะห์"):
        assert secret_value not in raw_json
    assert not (private_root / "bad_agency_02").exists()
    assert not (private_root / ".staging").exists()
    assert not (private_root / ".upload_tmp").exists()
