"""Replace this placeholder only after an auditor confirms the rule and source fields.

The module ID and version in every AuditResult come from this folder's manifest.json,
so each copy of the template reports its own identity without editing this file.
"""

import json
from pathlib import Path

from core.reporting import AuditResult


_MANIFEST = json.loads((Path(__file__).resolve().parent / "manifest.json").read_text(encoding="utf-8"))
MODULE_ID = _MANIFEST["id"]
MODULE_VERSION = _MANIFEST["version"]


def run(context):
    return AuditResult(
        module_id=MODULE_ID,
        module_version=MODULE_VERSION,
        dataset_id=context.dataset.dataset_id,
        snapshot_id=context.dataset.snapshot_id,
        objective="ระบุวัตถุประสงค์ที่ยืนยันแล้ว",
        rule="ยังไม่มีเกณฑ์ตรวจสอบที่ยืนยันแล้ว",
        scope="ยังไม่กำหนด",
        status="insufficient_data",
        in_scope_count=0,
        tested_count=0,
        exception_count=0,
        untestable_count=0,
        limitations=("Template ยังไม่พร้อมใช้เป็นเกณฑ์สอบบัญชี",),
    )
