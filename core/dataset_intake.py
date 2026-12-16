"""Safe local intake workflows for /datasets: training packages and own-agency FoxPro imports.

Two strictly separated workflows:
1. Receive an approved training SQLite Dataset package (.zip + announced SHA-256), validate
   checksum, manifest, and exact 4-file scope before placing into the app's training datasets
   folder, then run the technical verifier and relationship recount automatically.
2. Import an agency's own FoxPro DBF/FPT files (from a local folder path or uploaded ZIP) using
   the existing FoxPro importer into private storage OUTSIDE Git and the AI workspace, labeled
   as unmasked real data for this machine only, then run the technical verifier automatically.

All progress updates, summaries, and error messages report only file/table names, counts, and
technical status — never record values.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import threading
from typing import Any, Callable
from uuid import uuid4
import zipfile

import config
from core.dataset_manager import DATASET_ID_PATTERN, DatasetManager
from importers.foxpro.importer import SOURCE_SUFFIXES, import_dataset
from importers.foxpro.validator import ImportValidationError, validate_dataset_id
from importers.foxpro.verify import PASSED as VERIFY_PASSED, VerificationError, verify_dataset
from scripts.dataset_package import (
    APPROVED_CLASSIFICATION,
    MANIFEST_NAME,
    PACKAGED_FILES,
    PackageError,
    check_relationships,
    install_package,
    normalise_sha256,
    sha256_file,
)


AGENCY_RAW_CLASSIFICATION = "agency_unmasked_local_only"
AGENCY_RAW_LABEL = "ข้อมูลจริงที่ยังไม่ผ่านการปกปิด—ใช้เฉพาะเครื่องนี้"
AGENCY_RAW_USE_LIMIT = "local_machine_only_no_external_ai"
# Before an import that keeps source values, the user confirms permission and the stop-AI/delete steps.
# This is a reminder to the user: it does not certify safety or approve distribution of the data.
AGENCY_ACK_FIELD = "ack_agency_use"
AGENCY_ACK_REQUIRED = (
    "กรุณาติ๊กยืนยันว่าได้รับอนุญาตให้ใช้สำเนาข้อมูลนี้ และรับทราบขั้นตอนหยุดเครื่องมือ AI และลบไฟล์หลังตรวจ "
    "ก่อนเริ่มนำเข้า"
)
IMPORT_BUSY = "มีงานนำเข้าหรือลบ Dataset ID นี้กำลังทำอยู่ กรุณารอให้จบก่อน"
IMPORT_BUSY_ELSEWHERE = (
    "Dataset ID นี้ถูกล็อกโดยงานนำเข้าหรือลบอื่น (อาจเป็นแอปอีกตัวที่ใช้พื้นที่ส่วนตัวเดียวกัน) "
    "ถ้าแน่ใจว่าไม่มีแอปตัวอื่นทำงานอยู่ ให้ปิดแอปทุกตัว แล้วลบไฟล์ล็อกตามรายการโฟลเดอร์ค้างในหน้าชุดข้อมูล"
)
ACCOUNTING_PENDING_TITLE = "เทียบยอดบัญชีและรายงานจากระบบเดิม"
ACCOUNTING_PENDING_MESSAGE = (
    "ยังไม่ดำเนินการอัตโนมัติ — ผลตรวจด้านซ้ายยืนยันเฉพาะโครงสร้างและจำนวนแถว "
    "ผู้สอบบัญชีหรือผู้ถือข้อมูลต้องเทียบยอดควบคุมและรายงานจากระบบเดิมด้วยตนเองก่อนนำไปใช้งาน"
)

ALLOWED_ENCODINGS = ("cp874", "auto")
_CHUNK_BYTES = 1024 * 1024
_DRIVE_PREFIX = re.compile(r"^[A-Za-z]:")
_MAX_STORED_JOBS = 50


class IntakeError(ValueError):
    """Sanitized intake error whose message never contains source record values."""


@dataclass(frozen=True)
class IntakeLimits:
    max_training_zip_bytes: int = config.MAX_TRAINING_ZIP_BYTES
    max_agency_zip_bytes: int = config.MAX_AGENCY_ZIP_BYTES
    max_zip_files: int = config.MAX_ZIP_FILES
    max_zip_member_bytes: int = config.MAX_ZIP_MEMBER_BYTES
    max_zip_uncompressed_bytes: int = config.MAX_ZIP_UNCOMPRESSED_BYTES


def _inside(path: Path, root: Path) -> bool:
    return path == root or path.is_relative_to(root)


def _has_git_ancestor(path: Path) -> bool:
    """Return True if ``path`` or any ancestor directory contains a ``.git`` entry."""
    current = path
    while True:
        if (current / ".git").exists():
            return True
        if current.parent == current:
            return False
        current = current.parent


def ensure_outside_workspace_and_git(
    target_root: Path | str,
    *,
    workspace_root: Path | str | None = None,
    training_root: Path | str | None = None,
) -> Path:
    """Ensure private agency storage is strictly outside Git, the repo/AI workspace, and training root."""
    resolved = Path(target_root).expanduser().resolve()
    repo_root = Path(workspace_root if workspace_root is not None else config.BASE_DIR).resolve()
    if _inside(resolved, repo_root):
        raise IntakeError(
            "ปฏิเสธการบันทึกข้อมูลหน่วยงาน: โฟลเดอร์เก็บข้อมูลต้องอยู่นอกโฟลเดอร์ Git และพื้นที่ทำงาน AI"
        )
    if training_root is not None:
        train_resolved = Path(training_root).resolve()
        if _inside(resolved, train_resolved) or _inside(train_resolved, resolved):
            raise IntakeError(
                "ปฏิเสธการบันทึกข้อมูลหน่วยงาน: ต้องแยกโฟลเดอร์เก็บข้อมูลหน่วยงานออกจากโฟลเดอร์ชุดอบรม"
            )
    if _has_git_ancestor(resolved):
        raise IntakeError(
            "ปฏิเสธการบันทึกข้อมูลหน่วยงาน: พบโฟลเดอร์ .git ในเส้นทางที่เก็บข้อมูล ต้องเก็บนอก Git เท่านั้น"
        )
    return resolved


def _check_zip_entry_security(info: zipfile.ZipInfo) -> list[str]:
    """Validate one ZipInfo for traversal, drive letters, symlinks, special modes, and encryption.

    Returns normalized path parts (empty list for directory entries after validation).
    """
    raw_name = info.filename
    if not raw_name or "\x00" in raw_name:
        raise IntakeError("พบชื่อไฟล์ว่างหรืออักขระต้องห้ามในไฟล์ ZIP")
    if info.flag_bits & 0x1:
        raise IntakeError("ไม่รองรับไฟล์ ZIP ที่เข้ารหัสผ่าน โปรดถอดรหัสบนเครื่องก่อนนำเข้า")
    mode = (info.external_attr >> 16) & 0o170000
    if mode == stat.S_IFLNK:
        raise IntakeError("ปฏิเสธไฟล์ ZIP: ไม่อนุญาตให้มี symbolic link ภายในไฟล์ ZIP")
    if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
        raise IntakeError("ปฏิเสธไฟล์ ZIP: พบไฟล์ระบบชนิดพิเศษที่ไม่รองรับ")
    if raw_name.startswith(("/", "\\")) or _DRIVE_PREFIX.match(raw_name):
        raise IntakeError("ปฏิเสธไฟล์ ZIP: พบ path อ้างอิงจาก root หรือไดรฟ์ที่อาจออกนอกโฟลเดอร์ปลายทาง")

    trimmed = raw_name.rstrip("/\\")
    if not trimmed:
        raise IntakeError("ปฏิเสธไฟล์ ZIP: พบรายการโฟลเดอร์ที่ไม่ถูกต้อง")
    parts = re.split(r"[\\/]+", trimmed)
    for part in parts:
        if part in ("", ".", "..") or ":" in part:
            raise IntakeError("ปฏิเสธไฟล์ ZIP: พบ path ที่พยายามออกนอกโฟลเดอร์ปลายทาง (path traversal)")
    return parts


def _preflight_training_zip(zip_path: Path, limits: IntakeLimits) -> str:
    """Inspect a training package ZIP before extraction for size, traversal, symlinks, and exact 4-file scope."""
    if zip_path.is_symlink() or not zip_path.is_file():
        raise IntakeError("ไม่พบไฟล์ ZIP ของชุดข้อมูลอบรม")
    compressed_size = zip_path.stat().st_size
    if compressed_size == 0:
        raise IntakeError("ไฟล์ ZIP ว่างเปล่า")
    if compressed_size > limits.max_training_zip_bytes:
        limit_mb = limits.max_training_zip_bytes // (1024 * 1024)
        raise IntakeError(f"ไฟล์ ZIP มีขนาดเกินกำหนด (สูงสุด {limit_mb} MB)")

    try:
        archive = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as exc:
        raise IntakeError("ไฟล์ที่อัปโหลดไม่ใช่ไฟล์ ZIP ที่สมบูรณ์") from exc

    with archive:
        infos = archive.infolist()
        if not infos:
            raise IntakeError("ไฟล์ ZIP ไม่มีไฟล์อยู่ภายใน")
        if len(infos) > limits.max_zip_files:
            raise IntakeError(f"ไฟล์ ZIP มีจำนวนรายการเกินกำหนด (สูงสุด {limits.max_zip_files} รายการ)")

        total_uncompressed = 0
        prefixes: set[str] = set()
        seen_members: list[str] = []
        for info in infos:
            if "\\" in info.filename:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: พบรูปแบบ path ที่ไม่ถูกต้องในแพ็กเกจชุดอบรม")
            parts = _check_zip_entry_security(info)
            if info.is_dir():
                raise IntakeError("ปฏิเสธไฟล์ ZIP: แพ็กเกจชุดอบรมต้องมีเฉพาะไฟล์ประกอบ 4 ไฟล์ตามมาตรฐาน")
            if len(parts) != 2:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: โครงสร้างโฟลเดอร์ไม่ตรงตามรูปแบบแพ็กเกจชุดอบรม")
            if info.file_size < 0 or info.file_size > limits.max_zip_member_bytes:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: พบไฟล์ย่อยที่มีขนาดหลังแตกเกินกำหนด")
            total_uncompressed += info.file_size
            if total_uncompressed > limits.max_zip_uncompressed_bytes:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: ขนาดไฟล์รวมหลังแตกเกินกำหนด")
            prefixes.add(parts[0])
            seen_members.append(f"{parts[0]}/{parts[1]}")

        if len(prefixes) != 1:
            raise IntakeError("ปฏิเสธไฟล์ ZIP: แพ็กเกจชุดอบรมต้องมีโฟลเดอร์ Dataset เพียง 1 ชุด")
        dataset_id = prefixes.pop()
        if not DATASET_ID_PATTERN.fullmatch(dataset_id):
            raise IntakeError("ปฏิเสธไฟล์ ZIP: Dataset ID ในแพ็กเกจไม่ถูกต้องตามรูปแบบ")
        wanted = sorted(f"{dataset_id}/{name}" for name in (*PACKAGED_FILES, MANIFEST_NAME))
        if sorted(seen_members) != wanted:
            raise IntakeError(
                "ปฏิเสธไฟล์ ZIP: พบไฟล์เกินขอบเขตหรือไฟล์ประกอบไม่ครบ "
                "(อนุญาตเฉพาะ audit.sqlite, import_log.json, metadata.json และ package-manifest.json)"
            )
        return dataset_id


def extract_dbf_zip_safely(
    zip_path: Path,
    target_dir: Path,
    limits: IntakeLimits,
    *,
    progress_callback: Callable[[int, str], None] | None = None,
) -> dict[str, int]:
    """Validate a DBF/FPT ZIP completely BEFORE extracting any byte, then extract via byte-counted streaming."""
    if zip_path.is_symlink() or not zip_path.is_file():
        raise IntakeError("ไม่พบไฟล์ ZIP ที่อัปโหลด")
    compressed_size = zip_path.stat().st_size
    if compressed_size == 0:
        raise IntakeError("ไฟล์ ZIP ว่างเปล่า")
    if compressed_size > limits.max_agency_zip_bytes:
        limit_mb = limits.max_agency_zip_bytes // (1024 * 1024)
        raise IntakeError(f"ไฟล์ ZIP มีขนาดเกินกำหนด (สูงสุด {limit_mb} MB)")

    try:
        archive = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as exc:
        raise IntakeError("ไฟล์ที่อัปโหลดไม่ใช่ไฟล์ ZIP ที่สมบูรณ์") from exc

    target_resolved = target_dir.resolve()
    with archive:
        infos = archive.infolist()
        if not infos:
            raise IntakeError("ไฟล์ ZIP ไม่มีไฟล์อยู่ภายใน")
        if len(infos) > limits.max_zip_files:
            raise IntakeError(f"ไฟล์ ZIP มีจำนวนรายการเกินกำหนด (สูงสุด {limits.max_zip_files} รายการ)")

        file_entries: list[tuple[zipfile.ZipInfo, list[str]]] = []
        top_folders: set[str] = set()
        has_root_files = False
        declared_total = 0

        for info in infos:
            parts = _check_zip_entry_security(info)
            if info.is_dir():
                if len(parts) > 1:
                    raise IntakeError("ปฏิเสธไฟล์ ZIP: ไม่อนุญาตให้มีโฟลเดอร์ซ้อนหลายชั้น")
                top_folders.add(parts[0])
                continue
            if len(parts) == 1:
                has_root_files = True
            elif len(parts) == 2:
                top_folders.add(parts[0])
            else:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: ไม่อนุญาตให้มีโฟลเดอร์ย่อยซ้อนเกิน 1 ชั้น")

            filename = parts[-1]
            suffix = Path(filename).suffix.lower()
            if suffix not in SOURCE_SUFFIXES:
                raise IntakeError(
                    "ปฏิเสธไฟล์ ZIP: พบไฟล์เกินขอบเขตที่อนุญาต "
                    "(รองรับเฉพาะไฟล์ FoxPro .dbf, .fpt, .dbt, .cdx, .dbc เท่านั้น)"
                )
            if info.file_size < 0 or info.file_size > limits.max_zip_member_bytes:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: พบไฟล์ที่มีขนาดหลังแตกเกินกำหนด")
            declared_total += info.file_size
            if declared_total > limits.max_zip_uncompressed_bytes:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: ขนาดไฟล์รวมหลังแตกเกินกำหนด")
            file_entries.append((info, parts))

        if not file_entries:
            raise IntakeError("ไม่พบไฟล์ DBF/FPT ภายในไฟล์ ZIP")
        if has_root_files and top_folders:
            raise IntakeError("ปฏิเสธไฟล์ ZIP: โครงสร้างไฟล์ปะปนระหว่างชั้นนอกกับโฟลเดอร์ย่อย")
        if len(top_folders) > 1:
            raise IntakeError("ปฏิเสธไฟล์ ZIP: พบโฟลเดอร์ระดับบนมากกว่า 1 โฟลเดอร์")

        seen_folded: set[str] = set()
        dbf_count = 0
        for _, parts in file_entries:
            filename = parts[-1]
            folded = filename.casefold()
            if folded in seen_folded:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: พบชื่อไฟล์ซ้ำกันเมื่อไม่แยกตัวพิมพ์เล็ก-ใหญ่")
            seen_folded.add(folded)
            if Path(filename).suffix.lower() == ".dbf":
                dbf_count += 1
        if dbf_count == 0:
            raise IntakeError("ปฏิเสธไฟล์ ZIP: ไม่พบไฟล์ .DBF ภายในไฟล์ ZIP")

        # Pre-flight passed completely. Extract via strict byte-counted streaming copy.
        extracted_total = 0
        total_files = len(file_entries)
        for index, (info, parts) in enumerate(file_entries, start=1):
            filename = parts[-1]
            destination = (target_resolved / filename).resolve()
            if destination.parent != target_resolved:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: พบเส้นทางที่ออกนอกโฟลเดอร์ปลายทาง")
            written_member = 0
            with archive.open(info, "r") as src, destination.open("xb") as dst:
                while chunk := src.read(_CHUNK_BYTES):
                    written_member += len(chunk)
                    extracted_total += len(chunk)
                    if written_member > info.file_size or written_member > limits.max_zip_member_bytes:
                        raise IntakeError("ปฏิเสธไฟล์ ZIP: ขนาดไฟล์จริงหลังแตกไม่ตรงหรือเกินขนาดที่อนุญาต")
                    if extracted_total > limits.max_zip_uncompressed_bytes:
                        raise IntakeError("ปฏิเสธไฟล์ ZIP: ขนาดรวมจริงหลังแตกเกินกำหนด")
                    dst.write(chunk)
            if written_member != info.file_size:
                raise IntakeError("ปฏิเสธไฟล์ ZIP: ขนาดไฟล์จริงหลังแตกไม่ตรงกับหัวไฟล์ ZIP")
            if progress_callback is not None:
                pct = 15 + int((index / total_files) * 20)
                progress_callback(pct, f"แตกไฟล์ตรวจสอบแล้ว {index}/{total_files} ไฟล์")

        return {
            "file_count": total_files,
            "dbf_count": dbf_count,
            "extracted_bytes": extracted_total,
        }


def _clean_user_path(raw: str) -> str:
    text = raw.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ('"', "'"):
        text = text[1:-1].strip()
    return text


def _validate_agency_source_folder(
    raw_folder: str,
    *,
    workspace_root: Path | None,
    training_root: Path,
    private_root: Path,
) -> Path:
    """Validate an agency DBF/FPT source folder BEFORE reading any file.

    Refuses folders inside Git or the repo/AI workspace, symlinked source folders,
    and any symlinked FoxPro source file (.dbf/.fpt/.dbt/.cdx/.dbc).
    """
    cleaned = _clean_user_path(raw_folder)
    if not cleaned or "\x00" in cleaned:
        raise IntakeError("กรุณาระบุพาธโฟลเดอร์ DBF/FPT บนเครื่องนี้")

    candidate = Path(cleaned).expanduser()
    repo_root = Path(workspace_root if workspace_root is not None else config.BASE_DIR).resolve()
    train_resolved = training_root.resolve()

    # Check the lexical/absolute path before resolving symlinks so a symlink inside the workspace is also rejected.
    raw_abs = Path(os.path.abspath(candidate))
    if _inside(raw_abs, repo_root):
        raise IntakeError(
            "ปฏิเสธโฟลเดอร์ต้นทาง: ห้ามนำเข้าข้อมูลจริงจากโฟลเดอร์ที่อยู่ใน repo/พื้นที่ทำงาน AI "
            "กรุณาย้ายสำเนา DBF/FPT ไว้นอกโฟลเดอร์โปรเจกต์ก่อนนำเข้า"
        )
    if candidate.is_symlink():
        raise IntakeError("ปฏิเสธโฟลเดอร์ต้นทาง: ไม่อนุญาตให้ใช้ symbolic link เป็นโฟลเดอร์ต้นทาง DBF/FPT")
    if not candidate.exists() or not candidate.is_dir():
        raise IntakeError("ไม่พบโฟลเดอร์ DBF/FPT ตามพาธที่ระบุบนเครื่องนี้")

    resolved_source = candidate.resolve()
    if _inside(resolved_source, repo_root):
        raise IntakeError(
            "ปฏิเสธโฟลเดอร์ต้นทาง: ห้ามนำเข้าข้อมูลจริงจากโฟลเดอร์ที่อยู่ใน repo/พื้นที่ทำงาน AI "
            "กรุณาย้ายสำเนา DBF/FPT ไว้นอกโฟลเดอร์โปรเจกต์ก่อนนำเข้า"
        )
    if _has_git_ancestor(resolved_source):
        raise IntakeError(
            "ปฏิเสธโฟลเดอร์ต้นทาง: พบโฟลเดอร์ .git ในเส้นทางต้นทาง ห้ามเก็บข้อมูลจริงไว้ใน Git repository"
        )
    if _inside(resolved_source, train_resolved) or _inside(train_resolved, resolved_source):
        raise IntakeError("ปฏิเสธโฟลเดอร์ต้นทาง: โฟลเดอร์ต้นทางต้องแยกจากโฟลเดอร์ชุดข้อมูลอบรม")
    if _inside(private_root, resolved_source) or _inside(resolved_source, private_root):
        raise IntakeError("โฟลเดอร์ต้นทางต้องแยกจากโฟลเดอร์เก็บชุดข้อมูลปลายทาง")

    dbf_count = 0
    for entry in resolved_source.iterdir():
        suffix = entry.suffix.lower()
        if suffix not in SOURCE_SUFFIXES:
            continue
        if entry.is_symlink():
            raise IntakeError("ปฏิเสธโฟลเดอร์ต้นทาง: พบ symbolic link ในไฟล์ต้นทาง DBF/FPT")
        if entry.is_file():
            if not _inside(entry.resolve(), resolved_source):
                raise IntakeError("ปฏิเสธโฟลเดอร์ต้นทาง: พบไฟล์ต้นทางที่ชี้ไปนอกโฟลเดอร์ที่ระบุ")
            if suffix == ".dbf":
                dbf_count += 1
    if dbf_count == 0:
        raise IntakeError("ไม่พบไฟล์ .DBF ในโฟลเดอร์ที่ระบุ")
    return resolved_source


def _read_import_log_tables(dataset_dir: Path) -> list[dict[str, Any]]:
    log_path = dataset_dir / "import_log.json"
    if not log_path.is_file() or log_path.is_symlink():
        return []
    try:
        data = json.loads(log_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    entries = data.get("tables")
    if not isinstance(entries, list):
        return []
    summary = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("table"), str):
            continue
        summary.append(
            {
                "table": entry["table"],
                "source_total": entry.get("source_total"),
                "active": entry.get("active"),
                "deleted": entry.get("deleted"),
                "imported": entry.get("imported"),
                "skipped": entry.get("skipped"),
                "failed": entry.get("failed"),
            }
        )
    return summary


def _summarize_verification(report: dict[str, Any]) -> dict[str, Any]:
    checks = []
    for item in report.get("checks", []):
        if isinstance(item, dict):
            checks.append(
                {
                    "id": str(item.get("id", "")),
                    "status": str(item.get("status", "")),
                    "message": str(item.get("message", "")),
                }
            )
    passed_count = sum(1 for c in checks if c["status"] == VERIFY_PASSED)
    return {
        "technical_status": report.get("technical_status", "failed"),
        "checked_at": report.get("checked_at"),
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "checks": checks,
        "scope": report.get("scope", ""),
    }


def _sanitize_error(exc: Exception) -> str:
    """Translate exceptions to safe Thai messages without ever exposing record values."""
    if isinstance(exc, IntakeError):
        return str(exc)
    if isinstance(exc, PackageError):
        msg = str(exc)
        mapping = {
            "SHA-256 must be 64 hexadecimal characters": "รูปแบบ SHA-256 ไม่ถูกต้อง ต้องเป็นตัวอักษรเลขฐานสิบหก 64 ตัว",
            "package SHA-256 does not match the announced value; do not use this file": (
                "ค่า SHA-256 ของไฟล์ ZIP ไม่ตรงกับค่าที่ประกาศ ปฏิเสธการติดตั้งและไม่ได้เพิ่มไฟล์ใดเข้าระบบ"
            ),
            "package is not a readable zip file": "ไฟล์ที่อัปโหลดไม่ใช่ไฟล์ ZIP ที่อ่านได้",
            "package is not an approved training Dataset": "แพ็กเกจนี้ไม่ใช่ชุดข้อมูลอบรมที่ผ่านการอนุมัติ",
            "a Dataset with this ID already exists; remove it or use a clean clone": (
                "มี Dataset ID นี้อยู่ในระบบแล้ว ไม่สามารถเขียนทับ Dataset เดิมได้"
            ),
            "a Dataset with this ID appeared during install": (
                "พบ Dataset ID ซ้ำระหว่างติดตั้ง ระบบยกเลิกโดยไม่เขียนทับชุดเดิม"
            ),
        }
        if msg in mapping:
            return mapping[msg]
        if msg.startswith("technical verifier did not pass"):
            return f"ตรวจรับทางเทคนิคไม่ผ่าน (ไม่เผยแพร่ชุดข้อมูลเข้าสู่ระบบ): {msg}"
        if msg.startswith("technical verifier could not run"):
            return "ไม่สามารถรันตัวตรวจรับทางเทคนิคบนแพ็กเกจได้ (ไม่เผยแพร่ชุดข้อมูลเข้าสู่ระบบ)"
        if msg.startswith("required relationship counts differ"):
            return "จำนวนความสัมพันธ์ในชุดข้อมูลไม่ตรงกับค่าที่ระบุในแพ็กเกจ (ไม่เผยแพร่ชุดข้อมูลเข้าสู่ระบบ)"
        if msg.startswith("required relationships cannot be counted"):
            return "ไม่สามารถนับความสัมพันธ์ตามแพ็กเกจได้ (ไม่เผยแพร่ชุดข้อมูลเข้าสู่ระบบ)"
        return f"ปฏิเสธแพ็กเกจชุดข้อมูลอบรม: {msg}"
    if isinstance(exc, ImportValidationError):
        msg = str(exc)
        if "already exists" in msg:
            return "มี Dataset ID นี้อยู่ในระบบแล้ว กรุณาตั้ง Dataset ID ใหม่เพื่อไม่เขียนทับชุดเดิม"
        if "another import of this dataset ID is in progress" in msg:
            return "กำลังมีการนำเข้า Dataset ID นี้อยู่แล้ว กรุณารอสักครู่หรือใช้ชื่อ ID อื่น"
        if "no DBF files found" in msg:
            return "ไม่พบไฟล์ .DBF ในแหล่งข้อมูลที่ระบุ"
        if "dataset ID must start with" in msg:
            return "รูปแบบ Dataset ID ไม่ถูกต้อง ต้องขึ้นต้นด้วยตัวพิมพ์เล็ก a-z และยาว 2–64 ตัวอักษร (a-z, 0-9, _, -)"
        if "display name must not be blank" in msg:
            return "กรุณาระบุชื่อที่แสดงของชุดข้อมูล (ห้ามใส่ข้อมูลส่วนบุคคล)"
        if "source files changed during import" in msg:
            return "ไฟล์ต้นทางมีการเปลี่ยนแปลงระหว่างนำเข้า ระบบยกเลิกการบันทึก กรุณาใช้สำเนาไฟล์ที่นิ่งแล้ว"
        if "output root must be outside the source copy" in msg:
            return "โฟลเดอร์ปลายทางต้องอยู่นอกโฟลเดอร์ไฟล์ต้นทาง"
        if "numeric field contains overflow marker" in msg:
            return "นำเข้าไม่สำเร็จ: พบเครื่องหมายตัวเลขล้น (*) ในฟิลด์ตัวเลข (ไม่แสดงค่าจากรายการข้อมูล)"
        if "invalid numeric field" in msg:
            return "นำเข้าไม่สำเร็จ: พบค่าที่ไม่ใช่ตัวเลขในฟิลด์ชนิดตัวเลข (ไม่แสดงค่าจากรายการข้อมูล)"
        if "memo pointer did not resolve" in msg:
            return "นำเข้าไม่สำเร็จ: พบตัวชี้ memo ที่อ่านจากไฟล์ .FPT ไม่ได้ (ไม่แสดงค่าจากรายการข้อมูล)"
        if "shorter than header record count" in msg:
            return "นำเข้าไม่สำเร็จ: ขนาดไฟล์ DBF สั้นกว่าจำนวนแถวที่ระบุใน header"
        if "import failed in table " in msg:
            # importer.py already omits all record values and paths; preserve only table/ordinal/error class.
            return f"นำเข้าไม่สำเร็จ ({msg}; ไม่แสดงค่าจากรายการข้อมูล)"
        return f"นำเข้าไม่สำเร็จ: {msg} (ไม่แสดงค่าจากรายการข้อมูล)"
    if isinstance(exc, VerificationError):
        return f"ไม่สามารถรันตัวตรวจรับทางเทคนิคได้: {exc}"
    return f"ดำเนินการไม่สำเร็จ ({type(exc).__name__}; ระบบซ่อนรายละเอียดข้อมูลเพื่อป้องกันการเปิดเผยค่าจาก record)"


def install_training_package_flow(
    zip_path: Path,
    expected_sha256: str,
    *,
    training_datasets_root: Path,
    training_data_root: Path,
    private_datasets_root: Path | None,
    limits: IntakeLimits | None = None,
    update_progress: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Flow 1: Receive an approved training SQLite Dataset package and run technical verifier automatically."""
    limits = limits or IntakeLimits()
    notify = update_progress or (lambda _pct, _label: None)

    notify(10, "กำลังตรวจสอบรูปแบบ SHA-256 และความถูกต้องของไฟล์ ZIP ก่อนแตกไฟล์")
    expected = normalise_sha256(expected_sha256)
    actual_sha256 = sha256_file(zip_path)
    if actual_sha256 != expected:
        raise IntakeError(
            "ค่า SHA-256 ของไฟล์ ZIP ไม่ตรงกับค่าที่ประกาศ ปฏิเสธการติดตั้งและไม่ได้เพิ่มไฟล์ใดเข้าระบบ"
        )

    dataset_id = _preflight_training_zip(zip_path, limits)
    manager = DatasetManager(training_datasets_root, private_root=private_datasets_root)
    if manager.exists_anywhere(dataset_id):
        raise IntakeError(
            f"มี Dataset ID '{dataset_id}' อยู่ในระบบแล้ว ไม่สามารถเขียนทับ Dataset เดิมได้"
        )

    notify(40, f"กำลังตรวจสอบไฟล์ประกอบ รันตัวตรวจรับทางเทคนิค และตรวจความสัมพันธ์ก่อนเผยแพร่ '{dataset_id}'")
    summary = install_package(
        zip_path,
        expected,
        training_datasets_root,
        data_root=training_data_root,
    )

    dataset_dir = training_datasets_root / dataset_id
    notify(85, f"กำลังยืนยันผลตรวจรับทางเทคนิคและความสัมพันธ์ของ '{dataset_id}'")
    verif_path = dataset_dir / "verification.json"
    if verif_path.is_file() and not verif_path.is_symlink():
        try:
            verification_report = json.loads(verif_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            verification_report = verify_dataset(dataset_id, training_datasets_root, write=True)
    else:
        verification_report = verify_dataset(dataset_id, training_datasets_root, write=True)

    relationships = summary.get("relationships")
    if not isinstance(relationships, list):
        relationships = check_relationships(dataset_id, training_datasets_root)

    rel_passed = sum(1 for r in relationships if r.get("status") == "passed")
    tech_ok = (
        summary.get("technical_status") == VERIFY_PASSED
        and verification_report.get("technical_status") == VERIFY_PASSED
    )
    rels_ok = bool(relationships) and rel_passed == len(relationships)
    if not tech_ok or not rels_ok:
        shutil.rmtree(dataset_dir, ignore_errors=True)
        if not tech_ok:
            failed_checks = [
                str(c.get("id", "")) for c in verification_report.get("checks", [])
                if isinstance(c, dict) and c.get("status") != VERIFY_PASSED
            ]
            detail = f" ({', '.join(failed_checks)})" if failed_checks else ""
            raise IntakeError(f"ตัวตรวจรับทางเทคนิคไม่ผ่าน{detail} — ระบบไม่เผยแพร่ชุดข้อมูลนี้")
        raise IntakeError(
            f"ผลตรวจความสัมพันธ์ไม่ครบตามแพ็กเกจ ({rel_passed}/{len(relationships)}) — ระบบไม่เผยแพร่ชุดข้อมูลนี้"
        )

    dataset_info = manager.get(dataset_id)
    notify(100, "รับชุดข้อมูลอบรมและตรวจรับทางเทคนิคเสร็จสิ้น")

    return {
        "flow": "training_package",
        "dataset_id": dataset_id,
        "display_name": dataset_info.display_name if dataset_info else dataset_id,
        "snapshot_id": summary["snapshot_id"],
        "table_count": summary["table_count"],
        "row_count": summary["row_count"],
        "data_classification": APPROVED_CLASSIFICATION,
        "privacy_label": "ชุดข้อมูลอบรมที่แปลงตัวระบุแล้ว (ไม่ใช่นิรนาม) — ใช้เฉพาะเครื่องอบรมที่อนุญาต ห้ามส่งให้บริการ AI ภายนอก",
        "storage_scope": "workspace_training",
        "storage_location": str(dataset_dir),
        "tables": _read_import_log_tables(dataset_dir),
        "technical_verification": _summarize_verification(verification_report),
        "relationships": {
            "passed": rel_passed,
            "total": len(relationships),
            "entries": [
                {
                    "label": f"{r['child']['table']}.{r['child']['field']} → {r['parent']['table']}.{r['parent']['field']}",
                    "status": r["status"],
                    "actual": r["actual"],
                    "expected": r["expected"],
                }
                for r in relationships
            ],
        },
        "accounting_reconciliation": {
            "status": "pending_human_verification",
            "title": ACCOUNTING_PENDING_TITLE,
            "message": ACCOUNTING_PENDING_MESSAGE,
        },
    }


def import_agency_dataset_flow(
    *,
    source_mode: str,
    dataset_id: str,
    display_name: str,
    encoding: str,
    source_folder: str | None = None,
    zip_path: Path | None = None,
    training_datasets_root: Path,
    private_datasets_root: Path,
    workspace_root: Path | None = None,
    limits: IntakeLimits | None = None,
    update_progress: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Flow 2: Import own-agency FoxPro DBF/FPT (folder or ZIP) outside Git/AI workspace."""
    limits = limits or IntakeLimits()
    notify = update_progress or (lambda _pct, _label: None)

    notify(5, "กำลังตรวจสิทธิ์ที่เก็บข้อมูลนอก Git และพื้นที่ทำงาน AI")
    safe_private_root = ensure_outside_workspace_and_git(
        private_datasets_root,
        workspace_root=workspace_root,
        training_root=training_datasets_root,
    )

    dataset_id_clean = dataset_id.strip()
    display_name_clean = display_name.strip()
    encoding_clean = (encoding or "cp874").strip().lower()
    if encoding_clean not in ALLOWED_ENCODINGS:
        raise IntakeError("รหัสภาษาที่เลือกไม่รองรับ (รองรับเฉพาะ cp874 หรือ auto)")
    validate_dataset_id(dataset_id_clean)
    if not display_name_clean:
        raise IntakeError("กรุณาระบุชื่อที่แสดงของชุดข้อมูล (ห้ามใส่ข้อมูลส่วนบุคคล)")
    if len(display_name_clean) > 120:
        raise IntakeError("ชื่อที่แสดงต้องยาวไม่เกิน 120 ตัวอักษร")

    manager = DatasetManager(training_datasets_root, private_root=safe_private_root)
    if manager.exists_anywhere(dataset_id_clean):
        raise IntakeError(
            f"มี Dataset ID '{dataset_id_clean}' อยู่ในระบบแล้ว กรุณาตั้ง ID ใหม่เพื่อไม่เขียนทับชุดเดิม"
        )

    staging_root = safe_private_root / ".staging"
    extracted_dir: Path | None = None
    verify_stage_root: Path | None = None
    lock_path: Path | None = None
    try:
        if source_mode == "folder":
            import_source = _validate_agency_source_folder(
                source_folder or "",
                workspace_root=workspace_root,
                training_root=training_datasets_root,
                private_root=safe_private_root,
            )
            notify(25, "ตรวจโฟลเดอร์ DBF/FPT ผ่านแล้ว กำลังเตรียมนำเข้าแบบอ่านต้นทางอย่างเดียว")
        elif source_mode == "zip":
            if zip_path is None:
                raise IntakeError("กรุณาเลือกไฟล์ ZIP ของ DBF/FPT")
            notify(12, "กำลังตรวจสอบขนาด ชื่อไฟล์ และความปลอดภัยของไฟล์ ZIP ก่อนแตกไฟล์")
            safe_private_root.mkdir(parents=True, exist_ok=True)
            staging_root.mkdir(parents=True, exist_ok=True)
            extracted_dir = Path(tempfile.mkdtemp(prefix=f"dbf-{dataset_id_clean}-", dir=staging_root))
            extract_dbf_zip_safely(
                zip_path,
                extracted_dir,
                limits,
                progress_callback=notify,
            )
            import_source = extracted_dir
        else:
            raise IntakeError("กรุณาเลือกวิธีนำเข้า (พาธโฟลเดอร์ DBF/FPT หรืออัปโหลดไฟล์ ZIP)")

        def _on_importer_progress(event: dict[str, Any]) -> None:
            table_total = max(1, int(event.get("table_total", 1)))
            table_index = int(event.get("table_index", 1))
            table_name = str(event.get("table", ""))
            phase = event.get("phase")
            if phase == "importing_table":
                pct = 35 + int(((table_index - 1) / table_total) * 45)
                notify(pct, f"กำลังนำเข้าตาราง {table_index}/{table_total}: {table_name}")
            elif phase == "table_done":
                pct = 35 + int((table_index / table_total) * 45)
                rows = int(event.get("rows_imported", 0))
                notify(pct, f"นำเข้าตาราง {table_index}/{table_total} ({table_name}) สำเร็จ {rows:,} แถว")

        safe_private_root.mkdir(parents=True, exist_ok=True)
        destination = safe_private_root / dataset_id_clean
        candidate_lock = safe_private_root / f".{dataset_id_clean}.lock"
        try:
            lock_fd = os.open(candidate_lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise IntakeError(
                f"กำลังมีการนำเข้า Dataset ID '{dataset_id_clean}' อยู่แล้ว กรุณารอสักครู่หรือใช้ชื่อ ID อื่น"
            ) from exc
        os.close(lock_fd)
        lock_path = candidate_lock

        if manager.exists_anywhere(dataset_id_clean) or destination.exists() or destination.is_symlink():
            raise IntakeError(
                f"มี Dataset ID '{dataset_id_clean}' อยู่ในระบบแล้ว กรุณาตั้ง ID ใหม่เพื่อไม่เขียนทับชุดเดิม"
            )

        # Hidden staging directory: leading dot fails DATASET_ID_PATTERN so unverified datasets never appear.
        verify_stage_root = Path(tempfile.mkdtemp(prefix=f".{dataset_id_clean}.staging-", dir=safe_private_root))

        notify(35, "กำลังนำเข้าข้อมูลด้วย FoxPro Importer ไปยังพื้นที่ชั่วคราวนอก Git/พื้นที่ทำงาน AI")
        staged_dataset = import_dataset(
            source=import_source,
            dataset_id=dataset_id_clean,
            display_name=display_name_clean,
            output_root=verify_stage_root,
            encoding=None if encoding_clean == "auto" else encoding_clean,
            source_system="mem-loan-1.9",
            data_classification=AGENCY_RAW_CLASSIFICATION,
            metadata_extra={
                "privacy_label": AGENCY_RAW_LABEL,
                "privacy_use_limit": AGENCY_RAW_USE_LIMIT,
                "storage_scope": "private_outside_workspace",
                "intake_source_type": "local_folder" if source_mode == "folder" else "dbf_zip",
                "accounting_reconciliation": "pending_human_verification",
            },
            progress_callback=_on_importer_progress,
        )

        notify(85, f"กำลังรันตัวตรวจรับทางเทคนิค (โครงสร้างและจำนวนแถว) ก่อนเผยแพร่ '{dataset_id_clean}'")
        verification_report = verify_dataset(dataset_id_clean, verify_stage_root, write=True)
        if verification_report.get("technical_status") != VERIFY_PASSED:
            failed_checks = [
                str(c.get("id", "")) for c in verification_report.get("checks", [])
                if isinstance(c, dict) and c.get("status") != VERIFY_PASSED
            ]
            detail = f" ({', '.join(failed_checks)})" if failed_checks else ""
            raise IntakeError(
                f"ตัวตรวจรับทางเทคนิคไม่ผ่าน{detail} — ระบบไม่เผยแพร่ชุดข้อมูลนี้ให้เลือกใช้งาน"
            )

        if manager.exists_anywhere(dataset_id_clean) or destination.exists() or destination.is_symlink():
            raise IntakeError(
                f"พบ Dataset ID '{dataset_id_clean}' ซ้ำระหว่างนำเข้า ระบบยกเลิกโดยไม่เขียนทับชุดเดิม"
            )
        os.rename(staged_dataset, destination)

        metadata = json.loads((destination / "metadata.json").read_text(encoding="utf-8"))
        tables_dict = metadata.get("tables") if isinstance(metadata.get("tables"), dict) else {}
        notify(100, "นำเข้าและตรวจโครงสร้าง/จำนวนแถวผ่านแล้ว")

        return {
            "flow": "agency_import",
            "source_mode": source_mode,
            "dataset_id": dataset_id_clean,
            "display_name": display_name_clean,
            "snapshot_id": metadata.get("snapshot_id", ""),
            "table_count": len(tables_dict),
            "row_count": sum(v for v in tables_dict.values() if isinstance(v, int)),
            "data_classification": AGENCY_RAW_CLASSIFICATION,
            "privacy_label": AGENCY_RAW_LABEL,
            "storage_scope": "private_outside_workspace",
            "storage_location": str(destination),
            "tables": _read_import_log_tables(destination),
            "technical_verification": _summarize_verification(verification_report),
            "accounting_reconciliation": {
                "status": "pending_human_verification",
                "title": ACCOUNTING_PENDING_TITLE,
                "message": ACCOUNTING_PENDING_MESSAGE,
            },
        }
    finally:
        if extracted_dir is not None:
            shutil.rmtree(extracted_dir, ignore_errors=True)
        if verify_stage_root is not None:
            shutil.rmtree(verify_stage_root, ignore_errors=True)
        if lock_path is not None:
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass
        if staging_root.is_dir():
            try:
                if not any(staging_root.iterdir()):
                    staging_root.rmdir()
            except OSError:
                pass


@dataclass
class IntakeJob:
    job_id: str
    flow: str
    requires_agency_auth: bool = False
    status: str = "queued"
    percent: int = 0
    step_label: str = "กำลังเตรียมดำเนินการ"
    steps: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "flow": self.flow,
            "requires_agency_auth": self.requires_agency_auth,
            "status": self.status,
            "percent": self.percent,
            "step_label": self.step_label,
            "steps": list(self.steps),
            "created_at": self.created_at,
            "finished_at": self.finished_at,
            "result": self.result,
            "error": self.error,
        }


class DatasetIntakeJobStore:
    """Thread-safe in-memory job store for live progress polling and No-JS result rendering."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, IntakeJob] = {}
        self._order: list[str] = []

    def create(self, flow: str, *, requires_agency_auth: bool | None = None) -> IntakeJob:
        is_agency = (flow == "agency_import") if requires_agency_auth is None else bool(requires_agency_auth)
        job = IntakeJob(job_id=uuid4().hex[:16], flow=flow, requires_agency_auth=is_agency)
        with self._lock:
            self._jobs[job.job_id] = job
            self._order.append(job.job_id)
            while len(self._order) > _MAX_STORED_JOBS:
                oldest = self._order.pop(0)
                self._jobs.pop(oldest, None)
        return job

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.to_dict() if job is not None else None

    def update(self, job_id: str, percent: int, label: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = "running"
            job.percent = max(0, min(100, int(percent)))
            job.step_label = label
            if not job.steps or job.steps[-1] != label:
                job.steps.append(label)

    def complete(self, job_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = "completed"
            job.percent = 100
            job.result = result
            job.error = None
            job.finished_at = datetime.now(timezone.utc).isoformat()

    def fail(self, job_id: str, exc: Exception) -> None:
        message = _sanitize_error(exc)
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = "failed"
            job.error = message
            job.step_label = "ดำเนินการไม่สำเร็จ"
            job.steps.append("ดำเนินการไม่สำเร็จ")
            job.finished_at = datetime.now(timezone.utc).isoformat()

    def run_job(
        self,
        flow: str,
        worker: Callable[[Callable[[int, str], None]], dict[str, Any]],
        *,
        background: bool = False,
        cleanup: Callable[[], None] | None = None,
        requires_agency_auth: bool | None = None,
    ) -> IntakeJob:
        job = self.create(flow, requires_agency_auth=requires_agency_auth)

        def _execute() -> None:
            try:
                self.update(job.job_id, 2, "เริ่มดำเนินการ")
                result = worker(lambda pct, label: self.update(job.job_id, pct, label))
                self.complete(job.job_id, result)
            except Exception as exc:  # noqa: BLE001 — sanitized before storing
                self.fail(job.job_id, exc)
            finally:
                if cleanup is not None:
                    try:
                        cleanup()
                    except OSError:
                        pass

        if background:
            thread = threading.Thread(target=_execute, name=f"cats-intake-{job.job_id}", daemon=True)
            thread.start()
        else:
            _execute()
        return job
