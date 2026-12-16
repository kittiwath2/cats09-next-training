# ส่วนกลางที่ใช้ร่วมกัน (ฉบับอบรม)

**ใช้ร่วมกันได้** ในเอกสารนี้หมายถึงมี interface ให้โมดูลตรวจสอบหลายตัวเรียกใช้ และทดสอบด้วยข้อมูลสังเคราะห์แล้ว ไม่ได้หมายถึงได้รับอนุมัติให้ใช้ตรวจจริง. การทดสอบกับแพ็กเกจ Dataset อบรมบน Windows บันทึกใน [Acceptance ฉบับอบรม](acceptance.md)

## ส่วนกลาง

| ส่วนประกอบ | ไฟล์ / interface หลัก | ใช้อย่างไร | ข้อจำกัด |
|---|---|---|---|
| Dataset Manager | `core/dataset_manager.py` · `DatasetManager(root).list_ready()` / `.get(dataset_id)` | ทุกหน้าและโมดูลใช้ Dataset ID และ snapshot เดียวกัน; แสดงเฉพาะชุดที่ metadata พร้อมและมี SQLite | — |
| Read-only Data Access | `core/data_access.py` · `get_audit_context(manager, dataset_id)`; `AuditContext.query()`, `.require_fields()`, `.table_names()`, `.field_names()`, `.quote_table()`, `.quote_field()` | ทางเข้าข้อมูลเดียวของโมดูล ไม่กำหนด path เอง; ตรวจชื่อตาราง/ฟิลด์จาก schema และ bind ค่า SQL | ปฏิเสธ UPDATE/INSERT/DELETE; ไม่ใช่ sandbox สำหรับโค้ดที่ไม่ผ่าน review |
| Dynamic Module Registry | `core/module_registry.py` · `manifest.json`; หน้า `/modules` | เพิ่มเมนูและ route จากโฟลเดอร์โมดูลโดยไม่แก้เมนูหลัก; แยกหมวดและตรวจระบบต้นทางที่รองรับ | ต้อง restart แอปหลังเพิ่มโมดูล |
| Audit Result Standard | `core/reporting.py` · `AuditResult` | ทุกโมดูลส่ง status, counts, rule, scope, limitation, Dataset/Snapshot และตัวระบุรายการรูปแบบเดียวกัน | ยังไม่มีการจัดเก็บผลรันถาวร |
| Result Export | `core/export.py` · `ResultItems`, `ExportLimits`, `build_export()`, `download_response()` | ส่ง `AuditResult` และรายการผลเป็น CSV/XLSX พร้อม metadata และป้องกันสูตร; ดู [คู่มือ Export](../../docs/result-export.md) | ตรวจการเปิดใน Excel บน Windows ตาม [คู่มือทดสอบ](testing.md) |
| FoxPro Importer | `importers/foxpro/importer.py` · `import_dataset()` | สร้าง SQLite Dataset รูปแบบเดียวกันให้ทุกโมดูลอ่าน (ตัวสร้าง Dataset สังเคราะห์ใช้ importer นี้) | ทีมอบรมไม่นำเข้า DBF เอง; Dataset อบรมมาเป็นแพ็กเกจ |
| Technical Dataset Verifier | `importers/foxpro/verify.py` · `python -m importers.foxpro.verify` / `verify_dataset()` | ตรวจไฟล์, snapshot hash, SQLite integrity, ตาราง/จำนวนแถว แล้วเขียน `verification.json`; ดู [Import Validation](../../docs/import-validation.md) | `passed` ไม่ใช่ยอดบัญชี |
| Dataset Package | `scripts/dataset_package.py` · `python -m scripts.dataset_package install` / `check-relationships` | ติดตั้งแพ็กเกจ Dataset อบรมลง `local_data/datasets/` หลังตรวจ SHA-256 และไฟล์ทุกไฟล์ แล้วนับความสัมพันธ์ที่ต้องใช้เทียบกับค่าที่บันทึกในแพ็กเกจ; ดู [รับและตรวจแพ็กเกจ](dataset-package.md) | ไม่เขียนทับ Dataset เดิม; ผลไม่ใช่ยอดบัญชี |
| Synthetic Dataset Generator | `scripts/create_synthetic_dataset.py` · `python -m scripts.create_synthetic_dataset` | สร้าง Dataset ปลอมทั้งหมด (`SYN_*`) ลง `local_data/datasets/` สำหรับ tests, ภาพประกอบ และกรณีสำรอง | โครงสร้างสาธิต ไม่ใช่ schema ของ Mem + Loan 1.9 |
| Data Explorer | `core/data_explorer.py`, route `/explore` | ดูสถานะตรวจรับ โครงสร้างตาราง และตัวอย่างข้อมูลแบบแบ่งหน้าโดยไม่แก้ SQLite; ดู [Data Explorer](../../docs/data-explorer.md) | — |
| UI Layout กลาง | `templates/base.html`, `static/` | หน้าโมดูลใช้ layout/navigation เดียวกัน; ดู [UI Guidelines](../../docs/ui-guidelines.md) | — |

เส้นทางรันโมดูล: `Dataset Manager → Read-only Data Access → Audit Module → AuditResult` โดย Registry ลงทะเบียนโมดูลและเมนู; ดู [architecture](../../docs/architecture.md)

## โมดูลที่มีอยู่

| โมดูล | ตำแหน่ง | ใช้ซ้ำอย่างไร | สถานะ |
|---|---|---|---|
| `sample-completeness` | `audit_modules/sample/` | ตัวอย่างการเลือกตาราง/ฟิลด์จาก schema, ใช้ Data Access, คืน `AuditResult` และ export | **ตัวอย่างทางเทคนิคเท่านั้น** ไม่ใช่เกณฑ์สอบบัญชี |
| Module Template | `module_template/` | คัดลอกไป `audit_modules/<category>/<python_folder>/` แล้วแก้ manifest/logic/tests | `enabled=false`; logic ตั้งต้นคืน `insufficient_data` |

**ยังไม่มีโมดูลตรวจสอบธุรกิจที่ได้รับอนุมัติ.** ต้องยืนยัน schema ความหมายฟิลด์ กฎ expected result และหลักฐานกับผู้สอบบัญชีก่อนระบุว่าโมดูลใดใช้ตรวจจริงได้

## เมื่อเพิ่มโมดูล

1. อ่าน [Module Development](../../docs/module-development.md) และคัดลอก `module_template/` ไปหมวดงานของทีม
2. ใช้ `DatasetManager` และ `get_audit_context()` ผ่านแอป; ไม่เปิด SQLite จาก path ที่โมดูลกำหนดเอง
3. ตรวจตาราง/ฟิลด์ด้วย `require_fields()` หรือ schema API ก่อน query และใช้ parameter binding สำหรับค่า
4. คืน `AuditResult` พร้อมข้อจำกัด และ `insufficient_data` เมื่อหลักฐานไม่พอ
5. เพิ่ม README และ tests (fixture เป็นข้อมูลสังเคราะห์ ไม่คัดค่าจากแพ็กเกจอบรม) แล้วส่ง PR ตาม [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) §7
