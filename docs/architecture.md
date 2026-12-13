# สถาปัตยกรรมและสัญญาเชื่อมงาน v0.1

เอกสารนี้เป็นข้อตกลงเริ่มต้นให้สองทีมทำงานคู่ขนานโดยลดการแก้ไฟล์ทับกัน Signature ที่ใช้จริงให้ทีม A เสนอใน PR แรกและทีม B ตรวจว่าใช้ได้ ก่อนตรึงสัญญา ณ สิ้นวันที่ 11 ธันวาคม 2569

```mermaid
flowchart LR
  DBF[DBF/FPT สำเนาที่อนุญาต] --> IMP[ทีม B: Import CLI + Validation]
  IMP --> SNAP[local_data/datasets/<id>/audit.sqlite + metadata + log]
  SNAP --> DM[ทีม A: Dataset Manager]
  DM --> DAL[ทีม A: Read-only Data Access]
  DAL --> MOD[ทีม A: Module Registry + ตัวอย่าง]
  MOD --> WEB[Local Web + Audit Result]
```

## ขอบเขตเจ้าของไฟล์

| ส่วน | เจ้าของหลัก | ผู้ตรวจร่วม |
|---|---|---|
| `app.py`, `config.py`, `core/`, `templates/`, `static/`, `module_template/`, `audit_modules/sample/`, Windows scripts | ทีม A | ทีม B ตรวจ interface ข้อมูล |
| `importers/foxpro/`, import CLI, import validation tests, metadata/import log specification | ทีม B | ทีม A ตรวจการลงทะเบียน Dataset |
| `docs/architecture.md`, integration tests, README/Getting Started | Integration Lead รวบรวม | A และ B |

หากต้องแก้ไฟล์ของอีกทีม ให้เปิด issue หรือ comment ใน PR เจ้าของไฟล์ก่อน และเสนอ contract change แบบระบุผลกระทบ

## สัญญาระหว่าง Importer กับ Dataset Manager

Importer รับ **สำเนา** ของโฟลเดอร์ DBF/FPT ที่นิ่งแล้ว, dataset ID ที่ตรวจรูปแบบแล้ว และโฟลเดอร์ output ที่กำหนดจาก config; ไม่เขียนกลับต้นทาง ใช้ temporary directory/ไฟล์ก่อน publish สำเร็จเท่านั้น

ผลส่งมอบเมื่อ import สำเร็จ:

```text
local_data/datasets/<dataset_id>/
  audit.sqlite
  metadata.json
  import_log.json
```

`metadata.json` ต้องมีอย่างน้อย `schema_version`, `dataset_id`, `display_name`, `source_system` (`mem-loan-1.9`), `importer_version`, `imported_at`, `status` (`ready`), `snapshot_id`, `tables` (ชื่อตารางและจำนวนแถว) และรหัสสหกรณ์/รอบบัญชี **เมื่อได้รับอนุญาตและตรวจสอบแล้ว**; ห้ามใส่ข้อมูลส่วนบุคคลหรือ path ที่อ่อนไหวเกินจำเป็น ตัวระบุ snapshot ต้องเปลี่ยนเมื่อ import ใหม่ (เช่น hash ของ manifest และเนื้อหาที่เหมาะสม) เพื่อผูกผลตรวจสอบกับชุดเดิม

`import_log.json` ต้องมีรายไฟล์/ตาราง: จำนวนต้นทาง, active, deleted, imported, skipped, failed; warning/error พร้อมเหตุผลและเวอร์ชัน importer โดยไม่เก็บค่าข้อมูลส่วนบุคคลในข้อความ log. เงื่อนไข reconciliation: `source_total = active + deleted` และ `active = imported + skipped + failed` ตามนโยบาย deleted ที่บันทึกชัดเจน; หากไลบรารีตีความ deleted ต่างกัน ให้ระบุและปรับสูตรก่อน accept

Import ผิดพลาดหรือยอดไม่ลงตัวต้องไม่ publish `status=ready`. Dataset Manager ต้องอ่านเฉพาะโฟลเดอร์ที่มี metadata ถูกต้อง, `status=ready`, SQLite อยู่จริง และ `snapshot_id` ไม่ว่าง; ไม่อนุมานว่าไฟล์ SQLite ที่พบเองพร้อมใช้

## Data Access และโมดูล

- ทีม A กำหนด interface เช่น `get_audit_context(dataset_id)` → `require_fields(required_schema)` และ `query(sql, params)` โดยเปิด SQLite read-only (`mode=ro` หรือเทียบเท่า), ปิด extension และปิด connection ถูกต้อง
- โมดูลอ่าน Dataset ID/Version จาก context ไม่รับ path และไม่สร้าง SQLite connection เอง
- ค่า SQL ใช้ parameter binding; ชื่อตาราง/ฟิลด์แบบ dynamic ต้องตรวจจาก schema หรือ allowlist
- `module_template/manifest.json` เป็น schema ตัวอย่าง ต้องตรวจ ID, category, route, entrypoint, source, enabled และชนกันของ ID/route ก่อนลงทะเบียน; module load ผิดพลาดต้องรายงานและให้ shell เปิดต่อได้
- หน้าหลักแสดงเฉพาะโมดูล enabled และระบุชัดเมื่อ Dataset ไม่รองรับ

## ผลตรวจสอบ

ผลลัพธ์ขั้นต่ำ: `module_id`, `module_version`, `dataset_id`, `snapshot_id`, `run_at`, parameters, objective, rule, scope, limitations, `in_scope_count`, `tested_count`, `exception_count`, `untestable_count`, source row identifiers, status (`completed_no_exception`, `completed_with_exception`, `insufficient_data`, `error`). ข้อมูลไม่พอห้ามแสดงเป็นไม่พบข้อผิดปกติ ผลตรวจสอบ/Export เก็บนอก SQLite ต้นทาง

## จุดเชื่อมที่ต้องพิสูจน์

1. ทีม B ส่ง fixture สังเคราะห์และ `metadata.json` ตัวอย่างให้ทีม A ภายใน 11 ธ.ค.
2. ทีม A ยืนยัน interface และตัวอ่าน metadata ให้ B ภายใน 11 ธ.ค.
3. ทั้งสองทีมใช้ dataset เดียวกันรัน smoke test: import → เลือก → query read-only → เปิด working example → สลับ dataset → ผลเปลี่ยนถูกต้อง

Schema ของ FoxPro, encoding, FPT, deleted records, Decimal และยอดควบคุมต้องอ้างอิงข้อมูลที่ได้รับอนุญาตจริง ไม่สมมติว่าใช้ได้ทุกสหกรณ์
