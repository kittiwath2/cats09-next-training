"""Delete a private agency Dataset that this app manages, from the /datasets page.

Only folders directly inside the private agency root are eligible, and only when they hold this app's
metadata for the same Dataset ID with private storage. Training datasets (the workspace ``local_data``
root), agency source copies (DBF/FPT/ZIP chosen by the user) and a Dataset whose import is running are
never touched. A per-ID lock file in the private root (``.<id>.cats-next-lock``) keeps imports and
deletions of the same ID apart, also across two app processes sharing the private root.

The folder is first renamed to ``.deleting-<id>-<random>`` next to a marker file that proves the app made
it (so it disappears from the list at once, and a failed rename leaves the Dataset intact), then removed.
Only that folder is removed; a partial removal is reported as it is and can be retried for that folder
alone. Similar-looking folders, import staging and foreign locks are only listed for the user to check.
Messages carry the Dataset ID and folder names only, never a source path or record value.

Deleting a folder does not undo access that already happened: an AI tool or anything else that ran under
the same OS account while the data was present may already have read it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import time
from typing import Any, Iterable

from core.dataset_intake import (
    AGENCY_RAW_CLASSIFICATION,
    IntakeError,
    ensure_outside_workspace_and_git,
)
from core.dataset_manager import DATASET_ID_PATTERN, PRIVATE_CLASSIFICATION


DELETING_PREFIX = ".deleting-"
IMPORT_LOCK_SUFFIX = ".cats-next-lock"
PRIVATE_SCOPE = "private_outside_workspace"
PRIVATE_CLASSIFICATIONS = {AGENCY_RAW_CLASSIFICATION, PRIVATE_CLASSIFICATION}


class DeletionError(Exception):
    """Deletion refused or failed before anything was removed; ``status`` is the HTTP status to use."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


class DeletionIncomplete(Exception):
    """The Dataset was taken out of use but some files could not be removed."""


def _is_link(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", None)       # Windows junctions (Python 3.12+)
    return path.is_symlink() or bool(is_junction and is_junction())


def _check_tree(folder: Path) -> None:
    """Refuse links, junctions and special files anywhere inside the Dataset folder."""
    for current, dirs, files in os.walk(folder, followlinks=False):
        for name in dirs + files:
            entry = Path(current) / name
            if _is_link(entry):
                raise DeletionError("พบลิงก์ (symlink/junction) ในโฟลเดอร์ Dataset ระบบไม่ลบให้ "
                                    "เพื่อไม่ให้ลบไฟล์นอกพื้นที่ส่วนตัว กรุณาตรวจและลบด้วยตนเอง")
            mode = entry.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise DeletionError("พบไฟล์ชนิดพิเศษในโฟลเดอร์ Dataset ระบบไม่ลบให้ กรุณาตรวจด้วยตนเอง")


def _remove(path: Path) -> list[str]:
    """rmtree that never follows links; returns the names of entries it could not remove."""
    failed: list[str] = []

    def _onexc(_func: Any, failed_path: str, _exc: BaseException) -> None:
        failed.append(Path(failed_path).name)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_onexc)
    else:  # pragma: no cover — Python < 3.12
        shutil.rmtree(path, onerror=lambda f, p, e: _onexc(f, p, e[1]))
    return failed


# --------------------------------------------------------------------------------------------------
# Ownership proof for deletion leftovers
#
# Before renaming a Dataset to its trash name the app writes a sibling marker file
# ``.deleting-<id>-<8 hex>.cats-next-deletion`` with the same names inside. Only a trash folder whose name
# has exactly that form AND whose marker matches is treated as the app's own; it can be removed again
# ("retry"). Anything else that merely looks similar (e.g. ``.deleting-personal_notes``) and import
# staging folders are never removed by the app: they are listed for the user to check by hand.
# --------------------------------------------------------------------------------------------------

DELETION_MARKER_SUFFIX = ".cats-next-deletion"
DELETION_MARKER_FORMAT = "cats-next-deletion/1"
_TRASH_NAME = re.compile(r"^\.deleting-([a-z][a-z0-9_-]{0,63})-([0-9a-f]{8})$")
_STAGING_NAME = re.compile(r"^\.([a-z][a-z0-9_-]{0,63})\.staging-")


def _marker_path(trash: Path) -> Path:
    return trash.with_name(trash.name + DELETION_MARKER_SUFFIX)


def _write_marker(trash: Path, dataset_id: str) -> Path:
    marker = _marker_path(trash)
    payload = json.dumps({"format": DELETION_MARKER_FORMAT, "dataset_id": dataset_id, "trash": trash.name})
    fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(payload)
    return marker


def _proven_trash_id(entry: Path) -> str | None:
    """Dataset ID if ``entry`` is a trash folder this app created (name form + matching marker)."""
    match = _TRASH_NAME.fullmatch(entry.name)
    if not match or _is_link(entry) or not entry.is_dir():
        return None
    marker = _marker_path(entry)
    try:
        if _is_link(marker) or not marker.is_file():
            return None
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None
    if (isinstance(data, dict) and data.get("format") == DELETION_MARKER_FORMAT
            and data.get("trash") == entry.name and data.get("dataset_id") == match.group(1)):
        return match.group(1)
    return None


def import_lock_path(private_root: Path, dataset_id: str) -> Path:
    return Path(private_root) / f".{dataset_id}{IMPORT_LOCK_SUFFIX}"


def acquire_id_lock(private_root: Path, dataset_id: str, purpose: str) -> Path | None:
    """Cross-process lock for one Dataset ID in the shared private root (imports and deletions).

    Returns the lock path, or None when another app process (or this one) already holds it."""
    root = Path(private_root)
    root.mkdir(parents=True, exist_ok=True)
    lock = import_lock_path(root, dataset_id)
    try:
        fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return None
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"purpose": purpose, "pid": os.getpid(), "started_at": time.time()}))
    return lock


def release_id_lock(lock: Path | None) -> None:
    if lock is not None:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass


def scan_leftovers(private_root: Path, held_locks: Iterable[str] = ()) -> dict[str, list[dict[str, str]]]:
    """Leftovers in the private root, split by whether the app can prove they are its own.

    ``retryable``: trash folders of earlier deletions by this app (marker matches) — may be removed again.
    ``manual``: similar-looking folders, import staging and lock files not held by this process — never
    removed by the app; the user checks them (they may belong to another running app or to the user)."""
    root = Path(private_root)
    result: dict[str, list[dict[str, str]]] = {"retryable": [], "manual": []}
    if not root.is_dir() or _is_link(root):
        return result
    held = set(held_locks)
    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        name = entry.name
        if name.endswith(DELETION_MARKER_SUFFIX):
            continue
        if name.startswith(DELETING_PREFIX):
            dataset_id = _proven_trash_id(entry)
            if dataset_id is not None:
                result["retryable"].append({"name": name, "dataset_id": dataset_id})
            else:
                result["manual"].append({"name": name, "kind": "ชื่อคล้ายโฟลเดอร์ลบค้าง แต่พิสูจน์ไม่ได้ว่าแอปสร้าง"})
        elif _STAGING_NAME.match(name):
            result["manual"].append({"name": name, "kind": "staging ของงานนำเข้า (อาจเป็นงานของแอปอีกตัวที่กำลังทำ)"})
        elif name.endswith(IMPORT_LOCK_SUFFIX) and name not in held:
            result["manual"].append({"name": name, "kind": "ล็อกงานนำเข้า/ลบ (อาจเป็นแอปอีกตัวกำลังทำงาน หรือค้างจากแอปที่ปิดผิดปกติ)"})
    return result


def retry_trash(private_root: Path, trash_name: str, *, training_root: Path, workspace_root: Path | None) -> None:
    """Remove one earlier deletion leftover again; only a trash folder proven to be this app's own."""
    try:
        safe_root = ensure_outside_workspace_and_git(private_root, workspace_root=workspace_root,
                                                     training_root=training_root)
    except IntakeError as exc:
        raise DeletionError(str(exc)) from exc
    if not isinstance(trash_name, str) or not _TRASH_NAME.fullmatch(trash_name):
        raise DeletionError("ชื่อโฟลเดอร์ที่ค้างไม่ถูกต้อง")
    trash = safe_root / trash_name
    if _proven_trash_id(trash) is None:
        raise DeletionError("พิสูจน์ไม่ได้ว่าโฟลเดอร์นี้เป็นของแอป ระบบไม่ลบให้ กรุณาตรวจและจัดการด้วยตนเอง")
    _check_tree(trash)
    _remove(trash)
    if trash.exists() or trash.is_symlink():
        raise DeletionIncomplete(f"ยังลบโฟลเดอร์ {trash_name} ไม่ครบ ปิดโปรแกรมที่อาจเปิดไฟล์อยู่ แล้วลองใหม่ "
                                 "หรือลบด้วยตนเอง")
    _marker_path(trash).unlink(missing_ok=True)


def delete_private_dataset(
    dataset_id: str,
    confirm_dataset_id: str,
    *,
    private_root: Path,
    training_root: Path,
    workspace_root: Path | None,
) -> dict[str, Any]:
    """Delete one private agency Dataset folder. The caller holds the Dataset ID lock.

    Raises DeletionError (nothing removed) or DeletionIncomplete (out of use, some files remain)."""
    dataset_id = (dataset_id or "").strip()
    if not DATASET_ID_PATTERN.fullmatch(dataset_id):
        raise DeletionError("Dataset ID ไม่ถูกต้อง")
    if (confirm_dataset_id or "").strip() != dataset_id:
        raise DeletionError("พิมพ์ Dataset ID ยืนยันไม่ตรงกับชุดที่จะลบ ระบบยังไม่ลบอะไร")
    try:
        safe_root = ensure_outside_workspace_and_git(private_root, workspace_root=workspace_root,
                                                     training_root=training_root)
    except IntakeError as exc:
        raise DeletionError(str(exc)) from exc

    training_candidate = Path(training_root) / dataset_id
    target = safe_root / dataset_id
    if not (target.exists() or target.is_symlink()):
        if training_candidate.exists() or training_candidate.is_symlink():
            raise DeletionError("ชุดนี้อยู่ในโฟลเดอร์ชุดอบรม เมนูนี้ลบได้เฉพาะ Dataset ข้อมูลหน่วยงานในพื้นที่ส่วนตัว",
                                status=403)
        raise DeletionError("ไม่พบ Dataset ข้อมูลหน่วยงานนี้ในพื้นที่ส่วนตัว", status=404)
    if _is_link(target) or not target.is_dir():
        raise DeletionError("Dataset ID นี้ชี้ไปที่ลิงก์หรือไม่ใช่โฟลเดอร์ ระบบไม่ลบให้ กรุณาตรวจด้วยตนเอง")
    if target.resolve().parent != safe_root:
        raise DeletionError("โฟลเดอร์ Dataset อยู่นอกพื้นที่ส่วนตัว ระบบไม่ลบให้")

    metadata_path = target / "metadata.json"
    try:
        if _is_link(metadata_path):
            raise ValueError
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        raise DeletionError("ไม่พบ metadata ของระบบในโฟลเดอร์นี้ ระบบลบเฉพาะ Dataset ที่ตนสร้าง") from None
    if not isinstance(metadata, dict) or metadata.get("dataset_id") != dataset_id or not (
        metadata.get("storage_scope") == PRIVATE_SCOPE
        or metadata.get("data_classification") in PRIVATE_CLASSIFICATIONS
    ):
        raise DeletionError("โฟลเดอร์นี้ไม่ใช่ Dataset ข้อมูลหน่วยงานที่ระบบจัดการ ระบบไม่ลบให้")
    _check_tree(target)

    trash = safe_root / f"{DELETING_PREFIX}{dataset_id}-{secrets.token_hex(4)}"
    try:
        marker = _write_marker(trash, dataset_id)      # proof of ownership, written before the rename
    except OSError as exc:
        raise DeletionError("ลบไม่สำเร็จ: เขียนไฟล์บันทึกการลบในพื้นที่ส่วนตัวไม่ได้ Dataset ยังอยู่ครบ",
                            status=500) from exc
    try:
        os.rename(target, trash)
    except OSError as exc:
        marker.unlink(missing_ok=True)
        raise DeletionError("ลบไม่สำเร็จ: เปลี่ยนชื่อโฟลเดอร์ไม่ได้ ไฟล์อาจถูกเปิดอยู่ (เช่น Excel หรือโปรแกรมอื่น) "
                            "Dataset ยังอยู่ครบ ปิดโปรแกรมที่เปิดไฟล์แล้วลองใหม่", status=409) from exc

    # Only this deletion's own trash folder is removed; nothing else in the private root is touched.
    _remove(trash)
    if trash.exists() or trash.is_symlink():
        raise DeletionIncomplete(
            f"นำ Dataset {dataset_id} ออกจากรายการแล้ว แต่ลบไฟล์ไม่ครบ: เหลือโฟลเดอร์ {trash.name} "
            "ในพื้นที่ส่วนตัว (Dataset ไม่ได้อยู่ครบแล้ว) ปิดโปรแกรมที่อาจเปิดไฟล์อยู่ แล้วกด \"ลบซ้ำ\" "
            "ที่รายการโฟลเดอร์ค้าง หรือลบด้วยตนเอง"
        )
    marker.unlink(missing_ok=True)
    return {"dataset_id": dataset_id}
