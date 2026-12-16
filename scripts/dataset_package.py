"""Receive and check an approved training Dataset package delivered outside Git.

The data holder builds one package per approved Dataset with a tool that stays in the main
repository, and sends the same file to every team through a restricted channel.
The SHA-256 of the package travels by a separate message. On each machine::

    .venv\\Scripts\\python.exe -m scripts.dataset_package install --package <file.zip> --sha256 <64 hex>
    .venv\\Scripts\\python.exe -m importers.foxpro.verify --dataset-id <id>
    .venv\\Scripts\\python.exe -m scripts.dataset_package check-relationships --dataset-id <id>

``install`` refuses a package whose SHA-256 differs from the announced value before it opens
the archive, accepts only the four expected files, checks every file against the package
manifest, runs the technical verifier and the relationship recount in a hidden staging folder,
and publishes the Dataset only when all of them pass. It never overwrites an existing Dataset. ``check-relationships`` recounts the
relationships the data holder listed and compares them with the counts recorded at packaging.

Output names tables, fields, counts and pass/fail only; no record value is printed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile
import time
from typing import Any
import zipfile

import config
from core.data_access import DatasetUnavailableError, MissingSchemaError, get_audit_context
from core.dataset_manager import DATASET_ID_PATTERN, DatasetManager
from importers.foxpro.verify import PASSED as VERIFY_PASSED, VerificationError, verify_dataset


PACKAGE_FORMAT = "cats-next-dataset-package/1"
MANIFEST_NAME = "package-manifest.json"
PACKAGED_FILES = ("audit.sqlite", "import_log.json", "metadata.json")
APPROVED_CLASSIFICATION = "pseudonymized_training_not_anonymous"
USE_LIMIT = "controlled_local_training_only"
COUNT_KEYS = ("child_rows", "child_keys", "matched", "unmatched")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_CHUNK = 1024 * 1024


class PackageError(ValueError):
    """The package or Dataset cannot be accepted; the message names the problem, never a value."""


class OutputOutsideDataRoot(PackageError):
    """The requested folder is not inside the app's data root (local_data)."""


def _inside(path: Path, root: Path) -> bool:
    return path == root or path.is_relative_to(root)


def checked_data_path(path: Path | str, *, data_root: Path | str | None = None) -> Path:
    """Resolve ``path`` (following symlinks) and require it inside ``data_root`` (default ``config.DATA_ROOT``)."""
    allowed_root = Path(data_root if data_root is not None else config.DATA_ROOT).resolve()
    resolved = Path(path).resolve()
    if not _inside(resolved, allowed_root):
        raise OutputOutsideDataRoot("folder must be inside the app data folder (local_data)")
    return resolved


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def normalise_sha256(text: str) -> str:
    """Accept the hex digest as printed by the packager, certutil or Get-FileHash."""
    value = re.sub(r"\s+", "", str(text)).lower()
    if not _SHA256.fullmatch(value):
        raise PackageError("SHA-256 must be 64 hexadecimal characters")
    return value


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _key(value: Any) -> str | None:
    """Join key as compared on both sides: surrounding spaces ignored, empty means no key."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def relationship_counts(datasets_root: Path, dataset_id: str, child: dict, parent: dict) -> dict[str, int]:
    """Count child rows whose key is found in the parent field. Read-only, names checked against the schema."""
    context = get_audit_context(DatasetManager(datasets_root), dataset_id)
    child_table, child_field = context.quote_table(child["table"]), context.quote_field(child["table"], child["field"])
    parent_table, parent_field = context.quote_table(parent["table"]), context.quote_field(parent["table"], parent["field"])
    with context.connection() as connection:
        parent_keys = {
            key for (value,) in connection.execute(f"SELECT {parent_field} FROM {parent_table}")
            if (key := _key(value)) is not None
        }
        child_rows = child_keys = matched = 0
        for (value,) in connection.execute(f"SELECT {child_field} FROM {child_table}"):
            child_rows += 1
            key = _key(value)
            if key is None:
                continue
            child_keys += 1
            matched += key in parent_keys
    return {"child_rows": child_rows, "child_keys": child_keys, "matched": matched, "unmatched": child_keys - matched}


def validate_relationship(entry: Any) -> dict:
    """Return ``{"child": {table, field}, "parent": {table, field}}`` or raise PackageError."""
    if not isinstance(entry, dict):
        raise PackageError("each relationship must be an object with child and parent")
    result = {}
    for side in ("child", "parent"):
        ref = entry.get(side)
        if not isinstance(ref, dict) or not all(isinstance(ref.get(k), str) and ref[k].strip() for k in ("table", "field")):
            raise PackageError(f"relationship {side} needs non-empty table and field")
        result[side] = {"table": ref["table"], "field": ref["field"]}
    return result


def _label(rel: dict) -> str:
    return f"{rel['child']['table']}.{rel['child']['field']} → {rel['parent']['table']}.{rel['parent']['field']}"


def validate_manifest(manifest: Any) -> dict:
    """Check the package manifest shape; return it unchanged."""
    if not isinstance(manifest, dict):
        raise PackageError("package manifest is not a JSON object")
    if manifest.get("package_format") != PACKAGE_FORMAT:
        raise PackageError("package format is not supported")
    dataset_id = manifest.get("dataset_id")
    if not isinstance(dataset_id, str) or not DATASET_ID_PATTERN.fullmatch(dataset_id):
        raise PackageError("package manifest has an invalid dataset_id")
    if manifest.get("data_classification") != APPROVED_CLASSIFICATION or manifest.get("privacy_use_limit") != USE_LIMIT:
        raise PackageError("package is not an approved training Dataset")
    if not isinstance(manifest.get("snapshot_id"), str) or not _SHA256.fullmatch(manifest["snapshot_id"]):
        raise PackageError("package manifest has an invalid snapshot_id")
    files = manifest.get("files")
    if not isinstance(files, list) or len(files) != len(PACKAGED_FILES) \
            or not all(isinstance(entry, dict) and isinstance(entry.get("name"), str) for entry in files) \
            or sorted(entry["name"] for entry in files) != sorted(PACKAGED_FILES):
        raise PackageError("package manifest must list exactly " + ", ".join(PACKAGED_FILES))
    for entry in files:
        if not _is_count(entry.get("size")) or not isinstance(entry.get("sha256"), str) \
                or not _SHA256.fullmatch(entry["sha256"]):
            raise PackageError("package manifest has an invalid file size or SHA-256")
    relationships = manifest.get("relationships")
    if not isinstance(relationships, list) or not relationships:
        raise PackageError("package manifest lists no required relationships")
    for entry in relationships:
        validate_relationship(entry)
        expected = entry.get("expected")
        if not isinstance(expected, dict) or not all(_is_count(expected.get(k)) for k in COUNT_KEYS):
            raise PackageError("package manifest has invalid expected relationship counts")
    return manifest


def _copy_checked(source, destination: Path, size: int) -> str:
    """Copy at most ``size`` bytes; fail if the member is longer or shorter. Return its SHA-256."""
    digest = hashlib.sha256()
    written = 0
    with destination.open("xb") as out:
        while block := source.read(_CHUNK):
            written += len(block)
            if written > size:
                raise PackageError("a packaged file is larger than the manifest says")
            digest.update(block)
            out.write(block)
    if written != size:
        raise PackageError("a packaged file is smaller than the manifest says")
    return digest.hexdigest()


def install_package(
    package: Path | str,
    expected_sha256: str,
    datasets_root: Path | str | None = None,
    *,
    data_root: Path | str | None = None,
) -> dict:
    """Check the package, verify it in a hidden staging folder, then publish ``<datasets_root>/<dataset_id>``.

    The Dataset becomes selectable only after the SHA-256, the file list, every file against the
    manifest, the technical verifier and the required-relationship recount have all passed. On any
    failure nothing is left in ``datasets_root`` and PackageError is raised. Returns a summary
    (counts, technical status, relationship results) without record values.
    """
    expected = normalise_sha256(expected_sha256)
    package = Path(package)
    if package.is_symlink() or not package.is_file():
        raise PackageError("package file not found")
    if sha256_file(package) != expected:
        raise PackageError("package SHA-256 does not match the announced value; do not use this file")
    root = checked_data_path(datasets_root if datasets_root is not None else config.DATASETS_ROOT, data_root=data_root)
    try:
        archive = zipfile.ZipFile(package)
    except zipfile.BadZipFile as exc:
        raise PackageError("package is not a readable zip file") from exc
    with archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        prefixes = {name.split("/", 1)[0] for name in names}
        if len(prefixes) != 1:
            raise PackageError("package must hold exactly one Dataset folder")
        dataset_id = prefixes.pop()
        if not DATASET_ID_PATTERN.fullmatch(dataset_id):
            raise PackageError("package Dataset ID is invalid")
        wanted = sorted(f"{dataset_id}/{name}" for name in (*PACKAGED_FILES, MANIFEST_NAME))
        if sorted(names) != wanted:
            raise PackageError("package must contain only " + ", ".join((*PACKAGED_FILES, MANIFEST_NAME)))
        if any((info.external_attr >> 16) & 0o170000 == 0o120000 for info in infos):
            raise PackageError("package must not contain links")
        try:
            manifest = json.loads(archive.read(f"{dataset_id}/{MANIFEST_NAME}").decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise PackageError("package manifest is not valid JSON") from exc
        validate_manifest(manifest)
        if manifest["dataset_id"] != dataset_id:
            raise PackageError("package manifest dataset_id does not match the folder")
        root.mkdir(parents=True, exist_ok=True)
        destination = root / dataset_id
        if destination.exists() or destination.is_symlink():
            raise PackageError("a Dataset with this ID already exists; remove it or use a clean clone")
        sizes = {entry["name"]: entry for entry in manifest["files"]}
        # Hidden staging root: its name fails DATASET_ID_PATTERN, so the app never lists it.
        stage_root = Path(tempfile.mkdtemp(prefix=f".{dataset_id}.installing-", dir=root))
        work = stage_root / dataset_id
        work.mkdir()
        try:
            for name in PACKAGED_FILES:
                entry = sizes[name]
                with archive.open(f"{dataset_id}/{name}") as source:
                    if _copy_checked(source, work / name, entry["size"]) != entry["sha256"]:
                        raise PackageError(f"{name} does not match the package manifest")
            (work / MANIFEST_NAME).write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                              encoding="utf-8")
            try:
                metadata = json.loads((work / "metadata.json").read_text(encoding="utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise PackageError("metadata.json is not valid JSON") from exc
            if not isinstance(metadata, dict) or metadata.get("dataset_id") != dataset_id \
                    or metadata.get("snapshot_id") != manifest["snapshot_id"] \
                    or metadata.get("data_classification") != APPROVED_CLASSIFICATION:
                raise PackageError("metadata.json does not match the package manifest")
            try:
                report = verify_dataset(dataset_id, stage_root, write=True)
            except VerificationError as exc:
                raise PackageError("technical verifier could not run on the package") from exc
            if report.get("technical_status") != VERIFY_PASSED or report.get("computed_snapshot_hash") != manifest["snapshot_id"]:
                failed = [c["id"] for c in report.get("checks", []) if c.get("status") != VERIFY_PASSED]
                raise PackageError("technical verifier did not pass; Dataset not installed"
                                   + (f" (checks not passed: {', '.join(failed)})" if failed else ""))
            try:
                relationships = _recount(stage_root, dataset_id, manifest)
            except (ValueError, sqlite3.Error) as exc:
                raise PackageError("required relationships cannot be counted; Dataset not installed") from exc
            if any(result["status"] != "passed" for result in relationships):
                raise PackageError("required relationship counts differ from the package; Dataset not installed")
            if destination.exists() or destination.is_symlink():
                raise PackageError("a Dataset with this ID appeared during install")
            os.rename(work, destination)
        finally:
            shutil.rmtree(stage_root, ignore_errors=True)
    tables = metadata.get("tables") if isinstance(metadata.get("tables"), dict) else {}
    return {
        "dataset_id": dataset_id,
        "snapshot_id": manifest["snapshot_id"],
        "table_count": len(tables),
        "row_count": sum(v for v in tables.values() if _is_count(v)),
        "relationship_count": len(manifest["relationships"]),
        "technical_status": report["technical_status"],
        "relationships": relationships,
    }


def _recount(datasets_root: Path, dataset_id: str, manifest: dict) -> list[dict]:
    """Recount each relationship of a validated manifest against the Dataset under ``datasets_root``."""
    results = []
    for entry in manifest["relationships"]:
        rel = validate_relationship(entry)
        expected = {k: entry["expected"][k] for k in COUNT_KEYS}
        started = time.perf_counter()
        try:
            actual = relationship_counts(datasets_root, dataset_id, rel["child"], rel["parent"])
        except MissingSchemaError:
            actual = None
        results.append({
            **rel,
            "expected": expected,
            "actual": actual,
            "status": "passed" if actual == expected else "failed",
            "seconds": round(time.perf_counter() - started, 2),
        })
    return results


def check_relationships(dataset_id: str, datasets_root: Path | str | None = None) -> list[dict]:
    """Recount each relationship in the installed package manifest; return one result per relationship."""
    if not DATASET_ID_PATTERN.fullmatch(dataset_id):
        raise PackageError("Dataset ID is invalid")
    root = Path(datasets_root if datasets_root is not None else config.DATASETS_ROOT).resolve()
    manifest_path = root / dataset_id / MANIFEST_NAME
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise PackageError("this Dataset was not installed from a package (package-manifest.json missing)")
    try:
        manifest = validate_manifest(json.loads(manifest_path.read_text(encoding="utf-8")))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise PackageError("package-manifest.json is not valid JSON") from exc
    if manifest["dataset_id"] != dataset_id:
        raise PackageError("package-manifest.json belongs to another Dataset")
    return _recount(root, dataset_id, manifest)


def _install_main(args: argparse.Namespace) -> int:
    try:
        summary = install_package(args.package, args.sha256, args.output_root)
    except OutputOutsideDataRoot:
        print("ปฏิเสธ: ปลายทางต้องอยู่ในโฟลเดอร์ข้อมูลของแอป (local_data)", file=sys.stderr)
        return 1
    except PackageError as exc:
        print(f"ไม่ติดตั้ง: {exc}", file=sys.stderr)
        return 1
    except (OSError, zipfile.BadZipFile, KeyError, sqlite3.Error) as exc:
        print(f"ไม่ติดตั้ง: อ่านหรือเขียนแพ็กเกจไม่ได้ ({type(exc).__name__}); ไม่มีการวางไฟล์", file=sys.stderr)
        return 1
    print("SHA-256 ของแพ็กเกจตรงกับค่าที่ประกาศ และทุกไฟล์ตรงกับ package-manifest.json")
    passed = sum(r["status"] == "passed" for r in summary["relationships"])
    print(f"ตรวจก่อนเผยแพร่ในโฟลเดอร์ชั่วคราว: technical_status={summary['technical_status']}, "
          f"ความสัมพันธ์ผ่าน {passed}/{len(summary['relationships'])} รายการ")
    print(f"วาง Dataset '{summary['dataset_id']}' ในโฟลเดอร์ Dataset ของแอปแล้ว: "
          f"{summary['table_count']} ตาราง, {summary['row_count']} แถว, ความสัมพันธ์ที่ต้องตรวจ {summary['relationship_count']} รายการ")
    print(f"snapshot_id={summary['snapshot_id']}")
    print(f"ขั้นต่อไป: python -m importers.foxpro.verify --dataset-id {summary['dataset_id']}")
    return 0


def _relationships_main(args: argparse.Namespace) -> int:
    started = time.perf_counter()
    try:
        results = check_relationships(args.dataset_id, args.output_root)
    except (PackageError, DatasetUnavailableError) as exc:
        print(f"ตรวจไม่ได้: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        print(f"ตรวจไม่ได้: อ่าน Dataset ไม่ได้ ({type(exc).__name__})", file=sys.stderr)
        return 2
    for result in results:
        actual = result["actual"]
        shown = "ไม่พบตาราง/ฟิลด์" if actual is None else (
            f"แถว {actual['child_rows']}, มีคีย์ {actual['child_keys']}, พบคู่ {actual['matched']}, ไม่พบคู่ {actual['unmatched']}")
        print(f"[{result['status']:>6}] {_label(result)}: {shown} ({result['seconds']} วินาที)")
    failed = sum(r["status"] != "passed" for r in results)
    print(f"ความสัมพันธ์ผ่าน {len(results) - failed}/{len(results)} รายการ "
          f"(เทียบจำนวนกับที่ผู้ถือข้อมูลบันทึกตอนสร้างแพ็กเกจ; ไม่ใช่การตรวจยอดบัญชี) "
          f"ใช้เวลารวม {time.perf_counter() - started:.1f} วินาที")
    return 0 if failed == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install and check an approved training Dataset package (delivered outside Git)")
    sub = parser.add_subparsers(dest="command", required=True)
    install = sub.add_parser("install", help="check SHA-256 and contents, then place the Dataset in local_data/datasets")
    install.add_argument("--package", type=Path, required=True, help="the package .zip received through the restricted channel")
    install.add_argument("--sha256", required=True, help="SHA-256 announced separately by the Integration Lead")
    install.add_argument("--output-root", type=Path, default=None, help="defaults to the app's datasets folder")
    install.set_defaults(handler=_install_main)
    rels = sub.add_parser("check-relationships", help="recount required relationships and compare with the package")
    rels.add_argument("--dataset-id", required=True)
    rels.add_argument("--output-root", type=Path, default=None, help="defaults to the app's datasets folder")
    rels.set_defaults(handler=_relationships_main)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
