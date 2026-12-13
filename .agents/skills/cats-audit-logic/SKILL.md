---
name: cats-audit-logic
description: >-
  Use this skill when writing or updating audit rules, SQL queries, AuditContext
  data access, AuditResult status mapping (including insufficient_data), or
  unit tests in a CATS Next module's audit_logic.py.
---

# CATS Audit Logic

เขียนกฎตรวจสอบใน `audit_logic.py` แบบกำหนดผลได้แน่นอน (deterministic) ผ่าน `AuditContext` แบบอ่านอย่างเดียว และรายงานผลตามสัญญา `AuditResult`

## เมื่อไรควรใช้

- ผู้ใช้ขอเขียนหรือปรับปรุงกฎตรวจสอบ คำสั่ง SQL การนับข้อยกเว้น หรือการคืนค่า `AuditResult` ใน `audit_logic.py`
- ผู้ใช้ขอเพิ่ม unit tests สำหรับกรณีปกติ ผิดปกติ ขอบเขต และข้อมูลไม่พอ (`insufficient_data`) ของโมดูล
- งานสร้างโครงโฟลเดอร์/manifest ให้ใช้ `cats-module-starter`; งานหน้า HTML/CSS ให้ใช้ `cats-module-ui`

## ขั้นตอนสั้น ๆ

1. **ยืนยันหลักฐานก่อนเขียนกฎ**: ระบุตาราง ฟิลด์ ชนิดข้อมูล และเงื่อนไขจากเอกสาร Data Dictionary ที่ยืนยันแล้วหรือโจทย์จากผู้สอบบัญชี หากฟิลด์หรือเงื่อนไขยังไม่ยืนยันให้ระบุ `รอยืนยัน` ใน `limitations` และคืน `insufficient_data`
2. **เข้าถึงข้อมูลผ่าน `AuditContext` เท่านั้น**:
   - ใช้ `context.require_fields({table: [fields...]})` ตรวจโครงสร้างก่อนคิวรี; เมื่อเกิด `MissingSchemaError` ให้คืน `AuditResult(..., status="insufficient_data")` พร้อมระบุสิ่งที่ขาดใน `limitations`
   - ตรวจ dynamic identifier ทุกตัวด้วย `context.quote_table()` / `context.quote_field()`
   - ส่งค่าเงื่อนไขทุกตัวด้วย parameterized SQL (`context.query(sql, params, limit=...)`)
3. **คำนวณอย่างแม่นยำและกำหนดผลได้แน่นอน**:
   - จำนวนเงินที่เก็บเป็น `TEXT` ให้แปลงด้วย `Decimal` (ห้ามใช้ `float`) และตรวจค่าที่ไม่ใช่ตัวเลขเป็น `untestable_count` พร้อมอธิบายใน `limitations`
   - อย่ารวบทุกฟิลด์ชื่อ `*DATE` เป็นรูปแบบเดียว ให้ตรวจตามรูปแบบที่ยืนยันของฟิลด์นั้นเท่านั้น
4. **สร้าง `AuditResult` ครบสัญญา**:
   - ดึง `module_id` และ `module_version` จาก `manifest.json` ของโฟลเดอร์โมดูล
   - ระบุ `dataset_id`, `snapshot_id`, `objective`, `rule`, `scope`, `in_scope_count`, `tested_count`, `exception_count`, `untestable_count`, `source_identifiers` (เช่น SQLite `rowid` พร้อมระบุว่าไม่ใช่ physical DBF record number) และ `limitations`
   - กฎสถานะ: ไม่มีข้อมูลในขอบเขตหรือตรวจไม่ได้เลย → `insufficient_data` (ห้ามคืน `completed_no_exception`); มีรายการเข้าเงื่อนไข → `completed_with_exception`; ตรวจครบและไม่พบข้อยกเว้น → `completed_no_exception`
5. **เขียนและรัน tests สังเคราะห์**: สร้าง SQLite สังเคราะห์ใน `tmp_path` ครอบคลุมกรณีปกติ, พบข้อยกเว้น, ขอบเขต/ค่าว่าง/รูปแบบผิด, และตารางว่างหรือฟิลด์หาย (`insufficient_data`) แล้วรัน `pytest` ทั้งสองโหมด

## ตัวอย่างคำสั่งจากผู้ใช้

- "ช่วยเขียน audit_logic.py ตรวจยอดเงินกู้ติดลบด้วย AuditContext และ Decimal พร้อม test สังเคราะห์"
- "ปรับกฎตรวจสอบให้คืน insufficient_data เมื่อตารางว่างหรือฟิลด์ที่ต้องใช้หายไป"
- "เพิ่ม unit tests กรณีปกติ ผิดปกติ และขอบเขตให้โมดูลของทีม 04"

## ข้อห้าม

- ห้ามเปิด `sqlite3.connect(...)` เองในโมดูล ห้ามกำหนดพาธไฟล์ Dataset เอง และห้ามเขียน/แก้ฐานข้อมูลต้นทาง
- ห้ามต่อสตริงค่าจากผู้ใช้ลงใน SQL โดยตรง (ต้องใช้ parameter binding และ `quote_table`/`quote_field` เสมอ)
- ห้ามเดาชื่อตาราง/ฟิลด์ ความหมายข้อมูล รูปแบบวันที่ หรือแต่งกฎสอบบัญชีขึ้นเองโดยไม่มีหลักฐาน
- ห้ามคืน `completed_no_exception` เมื่อตารางว่าง ข้อมูลไม่ครบ หรือตรวจรายการไม่ได้
- ห้ามใช้ `local_data/` หรือข้อมูลสหกรณ์จริงในโค้ดหรือ tests

## อ้างอิง

- [Module Development Guide](../../../docs/module-development.md)
- [Architecture](../../../docs/architecture.md)
- [Result Export](../../../docs/result-export.md)
