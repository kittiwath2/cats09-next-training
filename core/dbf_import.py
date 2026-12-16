"""DBF/FPT import from the /datasets page: two modes, a confirm step, and post-import checks.

Modes (both read a stable copy of DBF/FPT files and never modify it):

1. ``agency_raw`` — the agency's own data for audit. Values are kept as in the source; the Dataset is
   stored in the private folder outside Git and the AI workspace and is visible only after the local
   unlock (same rules as ``core.dataset_intake``).
2. ``masked_policy`` — a policy-transformed copy made with ``importers.foxpro.privacy_import`` in trial
   mode. It gets a new Dataset ID, is labelled ``pseudonymized_trial_not_approved`` ("awaiting review")
   and is never an approval to distribute. The privacy tools exist only in the main repository; when they
   are absent (training snapshot) this mode reports that it is unavailable.

Every run goes through the shared technical verifier, then compares, as counts and statuses only:
schema (source DBF header vs SQLite), active/deleted/imported rows, snapshot hashes, relationships from
the Data Dictionary, and totals of numeric fields that can be compared (source values seen by the importer
vs values stored in SQLite). Fields the policy transforms are reported as not comparable. Totals are a
technical import check, not a certification of accounting formulas. Nothing returned here contains a
record value, a total, a source path or an access code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
from typing import Any, Callable

from core.dataset_intake import (
    AGENCY_RAW_CLASSIFICATION,
    AGENCY_RAW_LABEL,
    AGENCY_RAW_USE_LIMIT,
    ALLOWED_ENCODINGS,
    IntakeError,
    IntakeLimits,
    _read_import_log_tables,
    _summarize_verification,
    _validate_agency_source_folder,
    ensure_outside_workspace_and_git,
    extract_dbf_zip_safely,
)
from core.dataset_manager import DatasetManager
from importers.foxpro.importer import DBF, import_dataset
from importers.foxpro.validator import quote_identifier, validate_dataset_id
from importers.foxpro.verify import PASSED as VERIFY_PASSED, verify_dataset


MODES = ("agency_raw", "masked_policy")
MASKED_CLASSIFICATION = "pseudonymized_trial_not_approved"
MASKED_STATUS_LABEL = "รอตรวจ — การนำเข้าสำเร็จไม่ใช่การอนุมัติให้แจก"
POLICY_USE_LIMIT = "controlled_local_training_only"
NUMERIC_TYPES = ("N", "F", "Y", "I", "B")   # B = Visual FoxPro double (stored as round-trip TEXT)
SOURCE_HASH_SUFFIXES = (".dbf", ".fpt", ".dbt")   # DBF tables and the memo files the importer reads
TOKEN_ACTIONS = {"token", "fake_name", "fake_address", "fake_phone", "password_token"}
PLAN_TTL_SECONDS = 30 * 60
MAX_PLANS = 20
SOURCE_CHANGED = "ไฟล์ต้นทางเปลี่ยนหลังขั้นตรวจก่อนนำเข้า (hash ของ DBF/memo ไม่ตรง) กรุณาเริ่มใหม่ด้วยสำเนาที่นิ่งแล้ว"
NUMERIC_UNVERIFIED = "ผลรวมฟิลด์ตัวเลขยืนยันไม่ได้ เพราะค่าต้นทางแปลงเป็นตัวเลขไม่ได้"
TOTALS_DISCLAIMER = "ผลรวมนี้เป็นการตรวจการนำเข้าเชิงเทคนิค ไม่ใช่การรับรองสูตรบัญชีหรือยอดบัญชี"


# --------------------------------------------------------------------------------------------------
# Optional main-repository tools (privacy policy import); absent in the training snapshot.
# --------------------------------------------------------------------------------------------------

def _privacy_tools():
    try:
        from importers.foxpro.privacy_import import privacy_import_dataset
        from importers.foxpro.privacy_policy import schema_fingerprint
        from scripts.inspect_foxpro_schema import inspect_directory
    except ImportError:
        return None
    return privacy_import_dataset, schema_fingerprint, inspect_directory


def masked_mode_available() -> bool:
    return _privacy_tools() is not None


def policy_digest(policy: dict) -> str:
    """Digest exactly as the privacy importer records it in ``privacy_policy_sha256``."""
    return hashlib.sha256(json.dumps(policy, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def list_policies(policies_root: Path | str) -> list[dict[str, Any]]:
    """Policy files offered for mode 2: name, status, digest, table count. Never paths or field details."""
    root = Path(policies_root)
    if root.is_symlink() or not root.is_dir():
        return []
    entries = []
    for path in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
        if path.suffix.lower() != ".json" or path.is_symlink() or not path.is_file():
            continue
        entry: dict[str, Any] = {"name": path.name, "usable": False}
        try:
            policy = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            entries.append({**entry, "problem": "อ่านไฟล์ไม่ได้หรือไม่ใช่ JSON"})
            continue
        if not isinstance(policy, dict) or not isinstance(policy.get("tables"), list) \
                or policy.get("use_limit") != POLICY_USE_LIMIT:
            entries.append({**entry, "problem": "ไม่ใช่ policy แปลงข้อมูลสำหรับชุดอบรม"})
            continue
        entries.append({
            **entry,
            "usable": True,
            "status": str(policy.get("status", "")),
            "reviewed": bool(str(policy.get("reviewed_by", "")).strip()),
            "digest": policy_digest(policy),
            "table_count": len(policy["tables"]),
        })
    return entries


def load_policy(policies_root: Path | str, name: str) -> tuple[dict, str]:
    if not isinstance(name, str) or not name or Path(name).name != name:
        raise IntakeError("กรุณาเลือก policy จากรายการ")
    offered = {e["name"]: e for e in list_policies(policies_root) if e.get("usable")}
    if name not in offered:
        raise IntakeError("ไม่พบ policy ที่เลือกในโฟลเดอร์ policy หรือไฟล์ไม่ใช่ policy ที่ใช้ได้")
    policy = json.loads((Path(policies_root) / name).read_text(encoding="utf-8"))
    return policy, policy_digest(policy)


def policy_rules(policy: dict | None) -> dict[tuple[str, str], dict]:
    rules: dict[tuple[str, str], dict] = {}
    for table in (policy or {}).get("tables", []):
        for item in table.get("fields", []):
            rules[(str(table.get("table", "")).casefold(), str(item.get("name", "")).casefold())] = item
    return rules


# --------------------------------------------------------------------------------------------------
# Source schema (DBF headers only)
# --------------------------------------------------------------------------------------------------

def read_source_schema(source: Path, encoding: str | None) -> list[dict[str, Any]]:
    """Table, field list and header record count of every DBF in ``source``. Reads headers only."""
    if DBF is None:
        raise IntakeError("ยังไม่ได้ติดตั้ง dbfread ใน .venv ของโปรเจกต์")
    tables = []
    for path in sorted((p for p in source.iterdir() if p.is_file() and p.suffix.lower() == ".dbf"),
                       key=lambda p: p.name.casefold()):
        try:
            table = DBF(str(path), encoding=encoding, ignore_missing_memofile=True, load=False,
                        char_decode_errors="strict")
            fields = [(f.name, f.type, int(f.length), int(f.decimal_count)) for f in table.fields]
            records = int(table.header.numrecords)
        except Exception as exc:  # noqa: BLE001 — dbfread header errors; message never carries values
            raise IntakeError("อ่านส่วนหัวไฟล์ DBF ไม่ได้ (ไม่แสดงชื่อพาธหรือค่าข้อมูล)") from exc
        tables.append({"table": path.stem, "fields": fields, "header_records": records,
                       "has_memo": any(f[1] in ("M", "G", "P") for f in fields)})
    if not tables:
        raise IntakeError("ไม่พบไฟล์ .DBF ในแหล่งข้อมูลที่ระบุ")
    return tables


def schema_signature(schema: list[dict[str, Any]]) -> str:
    canonical = [[t["table"].casefold(), [list(f) for f in t["fields"]], t["header_records"]] for t in schema]
    return hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()


def source_files_digest(source: Path) -> tuple[str, int]:
    """SHA-256 over the content of every DBF and memo file (FPT/DBT) in ``source``; detects any content
    change, including one that keeps size and modification time. Returns (digest, file count)."""
    combined = hashlib.sha256()
    files = sorted((p for p in source.iterdir() if p.is_file() and p.suffix.lower() in SOURCE_HASH_SUFFIXES),
                   key=lambda p: p.name.casefold())
    try:
        for path in files:
            file_hash = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    file_hash.update(chunk)
            combined.update(path.name.casefold().encode("utf-8") + b"\0" + file_hash.digest())
    except OSError as exc:
        raise IntakeError("อ่านไฟล์ต้นทางเพื่อคำนวณ hash ไม่ได้ (ไม่แสดงชื่อพาธ)") from exc
    return combined.hexdigest(), len(files)


# --------------------------------------------------------------------------------------------------
# Numeric totals: source values as the importer reads them vs values stored in SQLite
# --------------------------------------------------------------------------------------------------

class NumericTotals:
    """Observe numeric source values during import (in memory, aggregate only)."""

    def __init__(self, schema: list[dict[str, Any]], rules: dict[tuple[str, str], dict] | None = None):
        self._lock = threading.Lock()
        self.fields: dict[tuple[str, str], dict[str, Any]] = {}
        self.skipped: dict[tuple[str, str], dict[str, Any]] = {}
        for table in schema:
            for name, dbf_type, _length, _dec in table["fields"]:
                if dbf_type not in NUMERIC_TYPES:
                    continue
                key = (table["table"].casefold(), name.casefold())
                info = {"table": table["table"], "field": name, "dbf_type": dbf_type}
                rule = (rules or {}).get(key)
                if rules is not None and (rule is None or rule.get("action") != "keep"):
                    self.skipped[key] = {**info, "action": (rule or {}).get("action", "not_in_policy")}
                    continue
                self.fields[key] = {**info, "sum": Decimal(0), "count": 0, "unconvertible": 0}

    def __call__(self, table: str, field_name: str, value: object) -> None:
        entry = self.fields.get((table.casefold(), field_name.casefold()))
        if entry is None or value is None:
            return
        number = _as_decimal(value)
        if number is None:
            entry["unconvertible"] += 1
            return
        if entry["dbf_type"] == "Y":
            number = number.quantize(Decimal("0.0001"))   # as the importer stores currency
        entry["sum"] += number
        entry["count"] += 1

    def passthrough(self, table: str, field_name: str, value: object) -> object:
        self(table, field_name, value)
        return value


def _as_decimal(value: object) -> Decimal | None:
    """Exact Decimal for a numeric source value; None if it cannot be compared as a number.

    Decimal/int are exact. A float (DBF ``B`` double) uses ``repr`` — the round-trip text the importer
    writes to SQLite — so both sides sum the same decimal strings. bool, bytes (dBase ``B`` memo), text and
    non-finite floats are not convertible."""
    if isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        number = Decimal(repr(value))
        return number if number.is_finite() else None
    return None


def _stored_decimal(value: object) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, bytes):
        try:
            value = value.decode("ascii")
        except UnicodeDecodeError:
            return None
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def _sqlite_tables(conn: sqlite3.Connection) -> dict[str, str]:
    return {row[0].casefold(): row[0] for row in
            conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}


def _sqlite_columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in conn.execute(f"PRAGMA table_info({quote_identifier(table)})")]


def compare_numeric_totals(observer: NumericTotals, db_path: Path) -> list[dict[str, Any]]:
    """Status per numeric field; totals themselves are never returned."""
    results = []
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.execute("PRAGMA query_only=ON")
        tables = _sqlite_tables(conn)
        by_table: dict[str, list[tuple[str, str]]] = {}
        for key in observer.fields:
            by_table.setdefault(key[0], []).append(key)
        for table_cf, keys in sorted(by_table.items()):
            real_table = tables.get(table_cf)
            columns = {c.casefold(): c for c in _sqlite_columns(conn, real_table)} if real_table else {}
            present = [k for k in keys if k[1] in columns]
            totals = {k: [Decimal(0), 0, 0] for k in present}
            if present:
                select = ", ".join(quote_identifier(columns[k[1]]) for k in present)
                for row in conn.execute(f"SELECT {select} FROM {quote_identifier(real_table)}"):
                    for key, value in zip(present, row):
                        if value is None:
                            continue
                        number = _stored_decimal(value)
                        if number is None:
                            totals[key][2] += 1
                        else:
                            totals[key][0] += number
                            totals[key][1] += 1
            for key in keys:
                source = observer.fields[key]
                base = {k: source[k] for k in ("table", "field", "dbf_type")}
                if key not in totals:
                    results.append({**base, "status": "mismatched", "reason": "ไม่พบฟิลด์ใน SQLite"})
                    continue
                total, count, unconvertible = totals[key]
                if source["unconvertible"]:
                    # Values the importer read are not numbers (e.g. dBase B memo): report, never guess.
                    results.append({**base, "status": "not_comparable", "basis": "value",
                                    "reason": f"ค่าต้นทางแปลงเป็นตัวเลขไม่ได้ {source['unconvertible']:,} ค่า"})
                    continue
                same = unconvertible == 0 and count == source["count"] and total == source["sum"]
                results.append({**base, "status": "matched" if same else "mismatched",
                                "non_null_rows": count,
                                "reason": None if same else (
                                    "ค่าใน SQLite แปลงเป็นตัวเลขไม่ได้" if unconvertible
                                    else "ผลรวมหรือจำนวนค่าที่ไม่ว่างไม่ตรงกัน")})
    for key, info in sorted(observer.skipped.items()):
        results.append({**{k: info[k] for k in ("table", "field", "dbf_type")}, "status": "not_comparable",
                        "basis": "policy", "reason": f"policy แปลงค่า ({info['action']})"})
    return results


# --------------------------------------------------------------------------------------------------
# Schema, row counts and relationships
# --------------------------------------------------------------------------------------------------

def compare_schema(schema: list[dict[str, Any]], db_path: Path, import_log: dict) -> list[dict[str, Any]]:
    logged = {str(t.get("table", "")).casefold(): t for t in import_log.get("tables", []) if isinstance(t, dict)}
    results = []
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        tables = _sqlite_tables(conn)
        for table in schema:
            name_cf = table["table"].casefold()
            source_fields = [f[0].casefold() for f in table["fields"]]
            real = tables.get(name_cf)
            sqlite_fields = [c.casefold() for c in _sqlite_columns(conn, real)] if real else []
            log_fields = [(str(f.get("name", "")).casefold(), f.get("dbf_type"), f.get("length"), f.get("decimal_count"))
                          for f in (logged.get(name_cf) or {}).get("fields", [])]
            header_match = log_fields == [(f[0].casefold(), f[1], f[2], f[3]) for f in table["fields"]]
            status = "matched" if real and sqlite_fields == source_fields and header_match else "mismatched"
            results.append({"table": table["table"], "source_fields": len(source_fields),
                            "sqlite_fields": len(sqlite_fields), "types_match_import_log": header_match,
                            "status": status})
        extra = sorted(set(tables) - {t["table"].casefold() for t in schema})
        for name in extra:
            results.append({"table": tables[name], "source_fields": 0, "sqlite_fields": None,
                            "types_match_import_log": False, "status": "mismatched"})
    return results


def row_counts(schema: list[dict[str, Any]], dataset_dir: Path) -> list[dict[str, Any]]:
    headers = {t["table"].casefold(): t["header_records"] for t in schema}
    rows = []
    for entry in _read_import_log_tables(dataset_dir):
        header = headers.get(entry["table"].casefold())
        active, deleted, imported = entry.get("active"), entry.get("deleted"), entry.get("imported")
        ok = (isinstance(active, int) and isinstance(deleted, int) and header == active + deleted
              and imported == active and not entry.get("skipped") and not entry.get("failed"))
        rows.append({**entry, "header_records": header, "status": "matched" if ok else "mismatched"})
    return rows


def load_dictionary_relationships(path: Path | str | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    entries = []
    for rel in data.get("relationships", []) if isinstance(data, dict) else []:
        try:
            child, parent = rel["child"], rel["parent"]
            entries.append({"child": {"table": str(child["table"]), "field": str(child["field"])},
                            "parent": {"table": str(parent["table"]), "field": str(parent["field"])},
                            "dictionary_status": str(rel.get("status", ""))})
        except (KeyError, TypeError):
            continue
    return entries


def _key(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def relationship_checks(db_path: Path, relationships: list[dict[str, Any]],
                        rules: dict[tuple[str, str], dict] | None) -> list[dict[str, Any]]:
    """Count matched/unmatched keys for each dictionary relationship that applies to this Dataset."""
    results = []
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.execute("PRAGMA query_only=ON")
        tables = _sqlite_tables(conn)
        columns = {cf: {c.casefold(): c for c in _sqlite_columns(conn, real)} for cf, real in tables.items()}
        for rel in relationships:
            c, p = rel["child"], rel["parent"]
            label = f"{c['table']}.{c['field']} → {p['table']}.{p['field']}"
            base = {"label": label, "dictionary_status": rel.get("dictionary_status", "")}
            ct, pt = c["table"].casefold(), p["table"].casefold()
            cf, pf = c["field"].casefold(), p["field"].casefold()
            if ct not in tables or pt not in tables or cf not in columns[ct] or pf not in columns[pt]:
                results.append({**base, "status": "not_applicable", "reason": "ไม่มีตาราง/ฟิลด์นี้ในชุดข้อมูล"})
                continue
            if rules is not None:
                left, right = rules.get((ct, cf)) or {}, rules.get((pt, pf)) or {}
                actions = (left.get("action"), right.get("action"))
                same_token = (actions[0] in TOKEN_ACTIONS and actions[0] == actions[1]
                              and left.get("domain") and left.get("domain") == right.get("domain"))
                if not (actions == ("keep", "keep") or same_token):
                    results.append({**base, "status": "not_comparable",
                                    "reason": f"policy แปลงค่าไม่สอดคล้องกัน ({actions[0]} / {actions[1]})"})
                    continue
            parent_keys = {k for (v,) in conn.execute(
                f"SELECT {quote_identifier(columns[pt][pf])} FROM {quote_identifier(tables[pt])}")
                if (k := _key(v)) is not None}
            child_rows = child_keys = matched = 0
            for (v,) in conn.execute(f"SELECT {quote_identifier(columns[ct][cf])} FROM {quote_identifier(tables[ct])}"):
                child_rows += 1
                k = _key(v)
                if k is None:
                    continue
                child_keys += 1
                matched += k in parent_keys
            results.append({**base, "status": "counted", "child_rows": child_rows, "child_keys": child_keys,
                            "matched": matched, "unmatched": child_keys - matched})
    return results


# --------------------------------------------------------------------------------------------------
# Plans (preview → confirm) and the import run
# --------------------------------------------------------------------------------------------------

@dataclass
class ImportPlan:
    plan_id: str
    owner: str
    mode: str
    source_kind: str
    source_dir: Path
    cleanup_dir: Path | None
    dataset_id: str
    display_name: str
    encoding: str
    policy_name: str | None
    policy_digest: str | None
    signature: str
    source_digest: str
    summary: dict[str, Any]
    created: float = field(default_factory=time.monotonic)

    def cleanup(self) -> None:
        if self.cleanup_dir is not None:
            shutil.rmtree(self.cleanup_dir, ignore_errors=True)


class ImportPlanStore:
    """Server-side plans; the browser only holds an opaque ID tied to its session owner token."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._plans: dict[str, ImportPlan] = {}

    def _expire(self) -> list[ImportPlan]:
        now = time.monotonic()
        old = [p for p in self._plans.values() if now - p.created > PLAN_TTL_SECONDS]
        for plan in old:
            self._plans.pop(plan.plan_id, None)
        while len(self._plans) >= MAX_PLANS:
            oldest = min(self._plans.values(), key=lambda p: p.created)
            old.append(self._plans.pop(oldest.plan_id))
        return old

    def add(self, plan: ImportPlan) -> None:
        with self._lock:
            stale = self._expire()
            self._plans[plan.plan_id] = plan
        for p in stale:
            p.cleanup()

    def take(self, plan_id: str, owner: str) -> ImportPlan | None:
        with self._lock:
            stale = self._expire()
            plan = self._plans.get(plan_id)
            if plan is None or not secrets.compare_digest(plan.owner, owner):
                plan = None
            else:
                self._plans.pop(plan_id)
        for p in stale:
            p.cleanup()
        return plan

    def peek(self, plan_id: str, owner: str) -> ImportPlan | None:
        with self._lock:
            plan = self._plans.get(plan_id)
            return plan if plan is not None and secrets.compare_digest(plan.owner, owner) else None


def prepare_plan(
    *,
    owner: str,
    mode: str,
    source_kind: str,
    source_folder: str | None,
    zip_path: Path | None,
    dataset_id: str,
    display_name: str,
    encoding: str,
    policy_name: str | None,
    training_datasets_root: Path,
    private_datasets_root: Path,
    policies_root: Path,
    workspace_root: Path | None,
    limits: IntakeLimits,
) -> ImportPlan:
    """Validate everything that can be checked before import and return a plan to confirm."""
    if mode not in MODES:
        raise IntakeError("กรุณาเลือกโหมดนำเข้า (ข้อมูลหน่วยงาน หรือชุดข้อมูลปกปิดตามนโยบาย)")
    if mode == "masked_policy" and not masked_mode_available():
        raise IntakeError("โหมดชุดข้อมูลปกปิดตามนโยบายใช้ได้เฉพาะ repo หลักที่มีเครื่องมือแปลงข้อมูล")
    safe_private = ensure_outside_workspace_and_git(private_datasets_root, workspace_root=workspace_root,
                                                    training_root=training_datasets_root)
    dataset_id = dataset_id.strip()
    display_name = display_name.strip()
    encoding = (encoding or "cp874").strip().lower()
    if encoding not in ALLOWED_ENCODINGS:
        raise IntakeError("รหัสภาษาที่เลือกไม่รองรับ (รองรับเฉพาะ cp874 หรือ auto)")
    validate_dataset_id(dataset_id)
    if not display_name:
        raise IntakeError("กรุณาระบุชื่อที่แสดงของชุดข้อมูล (ห้ามใส่ข้อมูลส่วนบุคคล)")
    if len(display_name) > 120:
        raise IntakeError("ชื่อที่แสดงต้องยาวไม่เกิน 120 ตัวอักษร")
    manager = DatasetManager(training_datasets_root, private_root=safe_private)
    if manager.exists_anywhere(dataset_id):
        raise IntakeError(f"มี Dataset ID '{dataset_id}' อยู่ในระบบแล้ว กรุณาตั้ง ID ใหม่เพื่อไม่เขียนทับชุดเดิม")
    policy = digest = None
    if mode == "masked_policy":
        policy, digest = load_policy(policies_root, policy_name or "")

    cleanup_dir: Path | None = None
    try:
        if source_kind == "folder":
            source = _validate_agency_source_folder(source_folder or "", workspace_root=workspace_root,
                                                    training_root=training_datasets_root, private_root=safe_private)
        elif source_kind == "zip":
            if zip_path is None:
                raise IntakeError("กรุณาเลือกไฟล์ ZIP ของ DBF/FPT")
            staging = safe_private / ".staging"
            staging.mkdir(parents=True, exist_ok=True)
            cleanup_dir = Path(tempfile.mkdtemp(prefix="plan-", dir=staging))
            extract_dbf_zip_safely(zip_path, cleanup_dir, limits)
            source = cleanup_dir
        else:
            raise IntakeError("กรุณาเลือกแหล่งข้อมูล (พาธโฟลเดอร์ DBF/FPT หรืออัปโหลดไฟล์ ZIP)")
        schema = read_source_schema(source, None if encoding == "auto" else encoding)
        source_digest, hashed_files = source_files_digest(source)
        summary: dict[str, Any] = {
            "mode": mode,
            "source_kind": source_kind,
            "dataset_id": dataset_id,
            "display_name": display_name,
            "encoding": encoding,
            "table_count": len(schema),
            "field_count": sum(len(t["fields"]) for t in schema),
            "header_records": sum(t["header_records"] for t in schema),
            "memo_tables": sum(1 for t in schema if t["has_memo"]),
            "numeric_fields": sum(1 for t in schema for f in t["fields"] if f[1] in NUMERIC_TYPES),
            "destination": "private" if mode == "agency_raw" else "training_local_data",
            "hashed_files": hashed_files,
        }
        if mode == "masked_policy":
            _, fingerprint, inspect_directory = _privacy_tools()
            try:
                matches = policy.get("source_schema_fingerprint") == fingerprint(inspect_directory(source))
            except Exception as exc:  # noqa: BLE001 — header inspector errors carry no values
                raise IntakeError("ตรวจโครงสร้าง DBF เทียบกับ policy ไม่ได้") from exc
            if not matches:
                raise IntakeError("โครงสร้าง DBF ไม่ตรงกับ policy ที่เลือก (schema fingerprint ต่างกัน) — ไม่นำเข้า")
            rules = policy_rules(policy)
            summary.update(
                policy_name=policy_name, policy_digest=digest, policy_status=str(policy.get("status", "")),
                policy_reviewed=bool(str(policy.get("reviewed_by", "")).strip()),
                kept_numeric_fields=sum(1 for t in schema for f in t["fields"]
                                        if f[1] in NUMERIC_TYPES
                                        and (rules.get((t["table"].casefold(), f[0].casefold())) or {}).get("action") == "keep"),
            )
    except BaseException:
        if cleanup_dir is not None:
            shutil.rmtree(cleanup_dir, ignore_errors=True)
        raise
    return ImportPlan(plan_id=secrets.token_urlsafe(16), owner=owner, mode=mode, source_kind=source_kind,
                      source_dir=source, cleanup_dir=cleanup_dir, dataset_id=dataset_id, display_name=display_name,
                      encoding=encoding, policy_name=policy_name if mode == "masked_policy" else None,
                      policy_digest=digest, signature=schema_signature(schema), source_digest=source_digest,
                      summary=summary)


def run_plan(
    plan: ImportPlan,
    *,
    training_datasets_root: Path,
    training_data_root: Path,
    private_datasets_root: Path,
    policies_root: Path,
    workspace_root: Path | None,
    dictionary_path: Path | None,
    update_progress: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Import, verify, check and publish one confirmed plan. Raises IntakeError and publishes nothing on failure."""
    notify = update_progress or (lambda _pct, _label: None)
    safe_private = ensure_outside_workspace_and_git(private_datasets_root, workspace_root=workspace_root,
                                                    training_root=training_datasets_root)
    manager = DatasetManager(training_datasets_root, private_root=safe_private)
    if manager.exists_anywhere(plan.dataset_id):
        raise IntakeError(f"มี Dataset ID '{plan.dataset_id}' อยู่ในระบบแล้ว กรุณาตั้ง ID ใหม่เพื่อไม่เขียนทับชุดเดิม")
    encoding = None if plan.encoding == "auto" else plan.encoding
    notify(5, "ตรวจว่าไฟล์ต้นทางยังเป็นชุดเดียวกับที่ยืนยัน")
    schema = read_source_schema(plan.source_dir, encoding)
    if schema_signature(schema) != plan.signature or source_files_digest(plan.source_dir)[0] != plan.source_digest:
        raise IntakeError(SOURCE_CHANGED)
    policy = None
    if plan.mode == "masked_policy":
        policy, digest = load_policy(policies_root, plan.policy_name or "")
        if digest != plan.policy_digest:
            raise IntakeError("policy ที่เลือกถูกแก้หลังขั้นตรวจก่อนนำเข้า กรุณาเริ่มใหม่")
    rules = policy_rules(policy) if policy is not None else None
    observer = NumericTotals(schema, rules)
    dest_root = safe_private if plan.mode == "agency_raw" else training_datasets_root
    dest_root.mkdir(parents=True, exist_ok=True)
    destination = dest_root / plan.dataset_id
    stage_root = Path(tempfile.mkdtemp(prefix=f".{plan.dataset_id}.staging-", dir=dest_root))

    def _on_progress(event: dict[str, Any]) -> None:
        total = max(1, int(event.get("table_total", 1)))
        index = int(event.get("table_index", 1))
        name = str(event.get("table", ""))
        if event.get("phase") == "importing_table":
            notify(10 + int(((index - 1) / total) * 55), f"กำลังนำเข้าตาราง {index}/{total}: {name}")
        elif event.get("phase") == "table_done":
            notify(10 + int((index / total) * 55),
                   f"นำเข้าตาราง {index}/{total} ({name}) {int(event.get('rows_imported', 0)):,} แถว")

    try:
        notify(10, "เริ่มนำเข้าด้วย FoxPro importer เดิม (อ่านต้นทางอย่างเดียว)")
        if plan.mode == "agency_raw":
            staged = import_dataset(
                source=plan.source_dir, dataset_id=plan.dataset_id, display_name=plan.display_name,
                output_root=stage_root, encoding=encoding, source_system="mem-loan-1.9",
                value_transform=observer.passthrough, data_classification=AGENCY_RAW_CLASSIFICATION,
                metadata_extra={
                    "privacy_label": AGENCY_RAW_LABEL,
                    "privacy_use_limit": AGENCY_RAW_USE_LIMIT,
                    "storage_scope": "private_outside_workspace",
                    "intake_source_type": "local_folder" if plan.source_kind == "folder" else "dbf_zip",
                    "intake_mode": "agency_raw",
                    "accounting_reconciliation": "pending_human_verification",
                },
                progress_callback=_on_progress,
            )
        else:
            privacy_import_dataset, _, inspect_directory = _privacy_tools()
            staged = privacy_import_dataset(
                plan.source_dir, inspect_directory(plan.source_dir), policy, dataset_id=plan.dataset_id,
                display_name=plan.display_name, output_root=stage_root, encoding=encoding,
                trial_local_review=True, local_data_root=training_data_root, value_observer=observer,
            )
        notify(70, "รันตัวตรวจรับทางเทคนิค (verifier เดิม)")
        report = verify_dataset(plan.dataset_id, stage_root, write=True)
        db_path = staged / "audit.sqlite"
        import_log = json.loads((staged / "import_log.json").read_text(encoding="utf-8"))
        notify(75, "เทียบโครงสร้างต้นทางกับ SQLite และจำนวนแถว")
        schema_rows = compare_schema(schema, db_path, import_log)
        count_rows = row_counts(schema, staged)
        notify(82, "เทียบผลรวมฟิลด์ตัวเลขที่เทียบได้")
        numeric_rows = compare_numeric_totals(observer, db_path)
        notify(88, "นับความสัมพันธ์ตาม Data Dictionary")
        rel_rows = relationship_checks(db_path, load_dictionary_relationships(dictionary_path), rules)
        transform = None
        if plan.mode == "masked_policy":
            try:
                from scripts.check_training_transform import check_dataset
                checked = check_dataset(staged, policy)
                transform = {"violations": len(checked["violations"]), "protected_fields": checked["protected_field_count"],
                             "kept_fields": checked["kept_field_count_not_checked_for_privacy"]}
            except ImportError:
                transform = None

        notify(92, "ตรวจ hash ของ DBF/memo ต้นทางว่ายังตรงกับขั้นยืนยัน")
        if source_files_digest(plan.source_dir)[0] != plan.source_digest:
            raise IntakeError(SOURCE_CHANGED + " — ระบบไม่เผยแพร่ชุดข้อมูลนี้")

        failures = []
        if report.get("technical_status") != VERIFY_PASSED:
            failures.append("verifier: " + ", ".join(str(c.get("id")) for c in report.get("checks", [])
                                                     if isinstance(c, dict) and c.get("status") != VERIFY_PASSED))
        bad_schema = [r["table"] for r in schema_rows if r["status"] != "matched"]
        if bad_schema:
            failures.append("โครงสร้างไม่ตรง: " + ", ".join(bad_schema))
        bad_counts = [r["table"] for r in count_rows if r["status"] != "matched"]
        if bad_counts:
            failures.append("จำนวนแถวไม่ตรง: " + ", ".join(bad_counts))
        bad_numeric = [f"{r['table']}.{r['field']}" for r in numeric_rows if r["status"] == "mismatched"]
        if bad_numeric:
            failures.append("ผลรวมฟิลด์ตัวเลขไม่ตรง: " + ", ".join(bad_numeric))
        # A numeric field whose source values could not be converted has no verified total. Mem + Loan
        # 1.9 is Visual FoxPro (B = double), so this signals an unexpected source: stop, do not publish.
        unverified = [f"{r['table']}.{r['field']}" for r in numeric_rows if r.get("basis") == "value"]
        if unverified:
            failures.append(NUMERIC_UNVERIFIED + ": " + ", ".join(unverified))
        if transform and transform["violations"]:
            failures.append(f"รูปแบบการแปลงไม่ตรง policy {transform['violations']} ฟิลด์")
        if failures:
            raise IntakeError("ผลตรวจหลังนำเข้าไม่ผ่าน — ระบบไม่เผยแพร่ชุดข้อมูลนี้ (" + "; ".join(failures) + ")")

        if manager.exists_anywhere(plan.dataset_id) or destination.exists() or destination.is_symlink():
            raise IntakeError(f"พบ Dataset ID '{plan.dataset_id}' ซ้ำระหว่างนำเข้า ระบบยกเลิกโดยไม่เขียนทับชุดเดิม")
        os.rename(staged, destination)
    finally:
        shutil.rmtree(stage_root, ignore_errors=True)

    metadata = json.loads((destination / "metadata.json").read_text(encoding="utf-8"))
    tables = metadata.get("tables") if isinstance(metadata.get("tables"), dict) else {}
    checks = {c.get("id"): c.get("status") for c in report.get("checks", []) if isinstance(c, dict)}
    notify(100, "นำเข้าและตรวจหลังนำเข้าเสร็จสิ้น")
    return {
        "flow": "dbf_import",
        "mode": plan.mode,
        "source_kind": plan.source_kind,
        "dataset_id": plan.dataset_id,
        "display_name": plan.display_name,
        "snapshot_id": metadata.get("snapshot_id", ""),
        "table_count": len(tables),
        "row_count": sum(v for v in tables.values() if isinstance(v, int)),
        "data_classification": metadata.get("data_classification"),
        "status_label": AGENCY_RAW_LABEL if plan.mode == "agency_raw" else MASKED_STATUS_LABEL,
        "storage_scope": "private_outside_workspace" if plan.mode == "agency_raw" else "workspace_training",
        "policy": ({"name": plan.policy_name, "digest": plan.policy_digest,
                    "status": str(policy.get("status", ""))} if policy is not None else None),
        "technical_verification": _summarize_verification(report),
        "schema": schema_rows,
        "row_counts": count_rows,
        "hashes": {"snapshot_id": metadata.get("snapshot_id", ""), "snapshot_hash": checks.get("snapshot_hash"),
                   "snapshot_unchanged": checks.get("snapshot_unchanged"), "source_unchanged_during_import": "passed",
                   "source_files_hashed": plan.summary.get("hashed_files", 0),
                   "policy_digest": plan.policy_digest},
        "relationships": {
            "counted": sum(1 for r in rel_rows if r["status"] == "counted"),
            "not_comparable": sum(1 for r in rel_rows if r["status"] == "not_comparable"),
            "not_applicable": sum(1 for r in rel_rows if r["status"] == "not_applicable"),
            "entries": [r for r in rel_rows if r["status"] != "not_applicable"],
        },
        "numeric_totals": {
            "matched": sum(1 for r in numeric_rows if r["status"] == "matched"),
            "mismatched": sum(1 for r in numeric_rows if r["status"] == "mismatched"),
            "not_comparable": sum(1 for r in numeric_rows if r.get("basis") == "policy"),
            "entries": numeric_rows,
            "disclaimer": TOTALS_DISCLAIMER,
        },
        "transform_check": transform,
    }
