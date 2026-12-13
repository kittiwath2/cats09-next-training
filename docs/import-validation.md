# ตรวจรับ Dataset หลัง Import (Technical Verification)

`importers/foxpro/verify.py` ตรวจว่า Dataset ที่นำเข้าแล้วมีโครงสร้างและจำนวนรายการสอดคล้องกันทางเทคนิค แล้วบันทึกผลเป็น `verification.json` ในโฟลเดอร์ Dataset

> **`technical_status = passed` หมายถึงผ่านการตรวจโครงสร้างและจำนวนรายการเท่านั้น** ไม่ใช่การกระทบยอดบัญชี/ยอดควบคุม และไม่ใช่การอนุมัติให้ใช้ Dataset ในงานตรวจสอบจริง (`accounting_reconciliation` ในรายงานเป็น `not_performed` เสมอ)

## วิธีใช้

จาก root โปรเจกต์ หลัง import สำเร็จ:

```text
.venv\Scripts\python.exe -m importers.foxpro.verify --dataset-id demo_01 --output-root local_data\datasets
```

macOS/Linux ใช้ `.venv/bin/python`. ตัวเลือก `--no-write` แสดงผลโดยไม่เขียน `verification.json`

| Exit code | ความหมาย |
|---|---|
| 0 | ทุกข้อ `passed` และเขียน `verification.json` แล้ว |
| 1 | มีข้ออย่างน้อยหนึ่งข้อ `failed`/`skipped` (ยังเขียน `verification.json` ที่ระบุ `technical_status=failed`) |
| 2 | ตรวจไม่ได้เลย: Dataset ID ผิดรูปแบบ, ไม่มีโฟลเดอร์ หรือเขียนผลไม่ได้ (ไม่มีไฟล์ผล) |

เรียกจาก Python: `from importers.foxpro.verify import verify_dataset; report = verify_dataset("demo_01", "local_data/datasets", write=True)`

## รายการตรวจ

| id | ตรวจอะไร |
|---|---|
| `required_files` | มี `audit.sqlite`, `metadata.json`, `import_log.json` เป็นไฟล์จริง ไม่ใช่ symlink |
| `metadata` | JSON อ่านได้; `dataset_id` ตรงชื่อโฟลเดอร์; `status=ready`; `snapshot_id` ไม่ว่าง; `tables` เป็นชื่อ→จำนวนไม่ติดลบ |
| `dataset_manager` | `DatasetManager.get()` ส่วนกลางรับ Dataset นี้เป็น ready |
| `import_log` | JSON อ่านได้; `dataset_id` ตรง; `status=completed`; `errors` ว่าง; `importer_version`/`imported_at` ตรง metadata; ตารางไม่ซ้ำ |
| `reconciliation` | ทุกตาราง: `source_total = active + deleted`, `active = imported + skipped + failed` และ `skipped = failed = 0` (นโยบาย importer ไม่ publish ชุดที่นำเข้าไม่ครบ) |
| `snapshot_hash` | SHA-256 ของ Dataset ID + ไบต์ `audit.sqlite` (ฟังก์ชัน `_sha256_file` ตัวเดียวกับ importer) เท่ากับ `metadata.snapshot_id` |
| `sqlite_integrity` | `PRAGMA integrity_check` = `ok` |
| `table_names` | ชื่อตารางใน SQLite = `metadata.tables` = ตารางใน `import_log` |
| `row_counts` | `COUNT(*)` ทุกตาราง = `metadata.tables[t]` = `import_log.imported` |
| `snapshot_unchanged` | hash ก่อนและหลังการตรวจ SQL เท่ากัน |

`metadata.json`/`import_log.json` ที่เป็น symlink ถูกปฏิเสธโดยไม่อ่านไฟล์ปลายทาง; โฟลเดอร์ Dataset ที่เป็น symlink → exit 2; `verification.json` เดิมที่เป็น symlink ถูกแทนที่ตัว link ไม่เขียนทับไฟล์ปลายทาง. SQLite ที่เปิดไม่ได้หรือ `integrity_check` ไม่ผ่าน → `sqlite_integrity=failed` และ `table_names`/`row_counts`=`skipped`; หาก integrity ผ่านแต่นับแถวไม่ได้ → `table_names`/`row_counts`=`failed` (แต่ละ id ปรากฏครั้งเดียว)

ข้อที่ขึ้นกับข้ออื่นจะเป็น `skipped` (เช่น ไม่มี `audit.sqlite` หรือ Dataset Manager ไม่รับ) และนับเป็นไม่ผ่าน

## การอ่านข้อมูลแบบ read-only

- SQLite เปิดผ่าน `AuditContext` ส่วนกลางเท่านั้น (`mode=ro` + `PRAGMA query_only`); ไม่มีทางเปิด SQLite แยก หาก Dataset Manager ไม่รับชุดนั้น จะไม่เปิด SQLite เลย
- ชื่อตารางที่ใช้ใน `COUNT(*)` ผ่าน `quote_table()` ซึ่งตรวจกับ schema ก่อน
- ไฟล์เดียวที่เขียนคือ `verification.json`: เขียนไฟล์ชั่วคราวในโฟลเดอร์เดียวกัน, `fsync`, แล้ว `os.replace` (atomic) ไม่มีไฟล์ค้างเมื่อผิดพลาด

## รูปแบบ `verification.json` (schema_version 1)

```json
{
  "schema_version": "1",
  "verifier_version": "0.1.0",
  "dataset_id": "demo_01",
  "snapshot_id": "<จาก metadata>",
  "computed_snapshot_hash": "<hash ที่คำนวณได้>",
  "checked_at": "2026-12-10T01:00:00+00:00",
  "technical_status": "passed | failed",
  "scope": "Technical structure and row-count checks only. ...",
  "accounting_reconciliation": "not_performed",
  "checks": [{"id": "row_counts", "status": "passed | failed | skipped", "message": "...", "details": {}}]
}
```

`details` มีเฉพาะชื่อตาราง จำนวนแถว และชื่อปัญหา **ไม่มีค่าข้อมูลจาก record และไม่มี path แบบ absolute**; เนื้อหา JSON ที่เสียก็ไม่ถูกคัดลอกลงรายงาน. หน้า Data Explorer ถือว่าผลตรวจ **เก่า** เมื่อ `snapshot_id` หรือ `dataset_id` ในไฟล์ไม่ตรงกับ metadata ปัจจุบัน

## ข้อจำกัด

1. ตรวจความสอดคล้องภายในระหว่าง SQLite, metadata และ import log เท่านั้น ไม่ได้อ่าน DBF ต้นทางซ้ำ; ความถูกต้องเทียบต้นทางอาศัยการกระทบยอดตอน import
2. ไม่ตรวจยอดเงิน ยอดควบคุม หรือความหมายทางธุรกิจ; ต้องมียอดควบคุมที่ผู้สอบบัญชียืนยันจากข้อมูลจริง
3. Hash ตรวจไบต์ของไฟล์ SQLite ทั้งไฟล์ หากมีการเปิดไฟล์ด้วยเครื่องมืออื่นแบบเขียน (แม้ไม่เปลี่ยนข้อมูล) hash อาจเปลี่ยนและทำให้ไม่ผ่าน ต้อง import ใหม่
4. ทดสอบด้วยข้อมูลสังเคราะห์บน macOS แล้ว; **ยังไม่ได้ทดสอบบน Windows เป้าหมายหรือไฟล์ Mem + Loan 1.9 จริง**

ทดสอบ: `python -m pytest -q tests/test_foxpro_verify.py`
