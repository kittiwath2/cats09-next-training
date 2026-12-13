# Module Development Guide

ดูรายการส่วนกลางที่เรียกใช้ซ้ำได้และสถานะโมดูลที่มีจริงใน [บัญชีโมดูลที่ใช้ร่วมกัน](../training/docs/shared-modules.md)

## ขั้นตอนสำหรับทีมอบรม

1. สร้าง branch จาก starter tag/main ตาม Integration Lead
2. คัดลอก `module_template/` ไป `audit_modules/<category>/<python_folder>/` โดยชื่อโฟลเดอร์เป็น Python identifier เช่น `interest_check`; ส่วน manifest ID ใช้ขีดกลางได้
3. ระบุ manifest `id`, `name`, `category`, `version`, `route`, `entrypoint`, `supported_sources`, `enabled`; ID/route ไม่ซ้ำ
4. เขียนกฎจากโจทย์ผู้สอบบัญชีและฟิลด์ที่ยืนยันแล้ว; ผ่าน shared Data Access เท่านั้น
5. แสดง objective, rule, scope, limitations, status, counts และ source row identifier; แยก `insufficient_data` จาก `completed_no_exception`
6. แก้ `routes.py`/`audit_logic.py` และ template ให้ใช้กฎที่ยืนยันแล้ว; ใช้ `current_app.extensions["cats_dataset_manager"]` และ `get_audit_context(manager, dataset_id)` เพื่อรับ read-only `AuditContext`
7. เพิ่ม tests ปกติ/ผิดปกติ/ขอบเขต/ข้อมูลไม่พอ และ README ตามรายการด้านล่าง; รัน `.venv/bin/python -m pytest -q` หรือ `.venv\Scripts\python.exe -m pytest -q` แล้วเปิด PR

## Shared API ที่ใช้ได้แล้ว

`AuditContext` มี `query(sql, params, limit=1000)`, `table_names()`, `field_names(table)`, `require_fields({table: [field, ...]})`, `quote_table(table)` และ `quote_field(table, field)`. `query` เปิด SQLite read-only ใหม่ในแต่ละครั้งและคืน `sqlite3.Row`; ค่า query ใช้ parameter binding เสมอ ส่วน identifier ต้องผ่าน `quote_table`/`quote_field` ซึ่งตรวจ schema ก่อน. ไม่สร้าง connection/path เองในโมดูล

`AuditResult` ใน `core.reporting` บังคับสถานะ `completed_no_exception`, `completed_with_exception`, `insufficient_data`, `error` และข้อมูลขั้นต่ำตาม [architecture](architecture.md). เมื่อข้อมูลไม่พอให้ใช้ `insufficient_data` ไม่ตีความว่าไม่พบข้อผิดปกติ

### หน้าเว็บ เมนู และ Dataset ที่ไม่รองรับ

- **ใช้ `render_module_template("index.html", ...)`** จาก `core.module_registry` แทน `render_template`: อ่าน template จากโฟลเดอร์ `templates/` ของโมดูลเองเท่านั้น ทุกทีมที่คัดลอกแม่แบบจึงใช้ `templates/index.html` ได้โดยไม่ชนกัน และใช้ `{{ module.name }}`/`{{ module.category_label }}` จาก manifest ได้. `render_template` ของ Flask ใช้ namespace กลาง: ถ้าสองโมดูลมีไฟล์ชื่อเดียวกันใน `template_folder` โมดูลหลังจะได้หน้าของโมดูลแรก — Registry แสดงคำเตือนในหน้า **สถานะโมดูล** (`/modules`)
- **เมนูจัดตามหมวด** (`category`) ตามลำดับใน brief: สมาชิก, หุ้น, เงินให้กู้, ค้ำประกัน, จัดหาสินค้ามาจำหน่าย, รวบรวม, แปรรูป, เงินรับฝาก, บริการ, ตัวอย่างทางเทคนิค; หมวดอื่นที่ตรงรูปแบบ ID แสดงต่อท้ายตามรหัส. โมดูลที่ Dataset ที่เลือกไม่รองรับแสดง "(ไม่รองรับ)"
- **ป้องกันการรันกับ Dataset ที่ไม่รองรับ**: Registry ตรวจทุก route ของโมดูล (รวม export) ก่อนเข้าโค้ดโมดูล ถ้าระบบต้นทางของ Dataset ที่เลือกไม่อยู่ใน `supported_sources` จะตอบ HTTP 409 พร้อมหน้าแจ้งเหตุผล; ถ้ายังไม่เลือก Dataset โมดูลจะเปิดได้และต้องแสดงคำแนะนำเอง
- **หน้าสถานะโมดูล** `/modules`: ทุก manifest ที่พบพร้อมสถานะโหลดแล้ว/ปิดใช้/ผิดพลาด (พร้อมข้อความ error), หมวด, เวอร์ชัน, route, ระบบที่รองรับ และการรองรับ Dataset ที่เลือก

Registry อ่าน manifest ตอนเริ่มแอป; หลังเพิ่มโมดูลให้ restart. `entrypoint` รองรับ `routes:blueprint` เท่านั้น โดยใน `routes.py` ต้องมี Flask `Blueprint` ชื่อ `blueprint` และ route ภายในเป็น `/`; manifest `route` จะถูกใช้เป็น prefix

## README โมดูลต้องมี

วัตถุประสงค์, ระบบบัญชี/เวอร์ชันที่รองรับ, ชื่อตารางและฟิลด์พร้อมแหล่งยืนยัน, กฎและ expected result ที่ผู้สอบบัญชียืนยันหรือ `รอยืนยัน`, วิธีทดสอบ, ผลลัพธ์และรายการอ้างอิง, ข้อจำกัด/ข้อมูลที่ตรวจไม่ได้, ผู้รับผิดชอบและเวอร์ชัน

**สถานะ:** API นี้ทดสอบในเครื่องพัฒนาแล้ว; ต้องทดสอบ template copy/restart และ Windows จริงก่อนอบรม
