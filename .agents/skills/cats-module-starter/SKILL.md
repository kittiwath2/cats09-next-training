---
name: cats-module-starter
description: >-
  Use this skill when the user wants to scaffold or create a new CATS Next audit
  module from module_template/, configure a unique manifest.json and route,
  write the module README.md, or set up initial synthetic module tests.
---

# CATS Module Starter

สร้างโครงสร้างโมดูลตรวจสอบใหม่จาก `module_template/` ให้ลงทะเบียนเข้าเมนูอัตโนมัติผ่าน `manifest.json` โดยไม่แก้ไฟล์กลางของระบบ

## เมื่อไรควรใช้

- ผู้ใช้ขอสร้างโมดูลใหม่ คัดลอก `module_template/` ตั้งชื่อโฟลเดอร์ `manifest.json` หรือ `route`
- ผู้ใช้ต้องการสร้างไฟล์ `README.md` และไฟล์ทดสอบตั้งต้นของโมดูล
- งานเขียน SQL/กฎตรวจสอบให้ใช้ `cats-audit-logic`; งานตกแต่งหน้าเว็บ/ธีมให้ใช้ `cats-module-ui`

## ขั้นตอนสั้น ๆ

1. **ตรวจชื่อและหมวดหมู่**: เลือก `category` ตามมาตรฐาน (`member`, `share`, `loan`, `guarantee`, `procurement`, `collection`, `processing`, `saving`, `service`, `sample`) และตั้งชื่อโฟลเดอร์เป็น Python identifier เช่น `audit_modules/<category>/<module_folder>/` พร้อมตรวจให้มี `__init__.py` ในโฟลเดอร์หมวด
2. **คัดลอกแม่แบบ**: คัดลอกทุกไฟล์จาก `module_template/` ไปยังโฟลเดอร์โมดูลใหม่ (ไม่คัดลอก `__pycache__`)
3. **ตั้งค่า `manifest.json` ให้ไม่ซ้ำ**:
   - ตรวจ `manifest.json` ทั้งหมดใต้ `audit_modules/` เพื่อไม่ให้ `id` หรือ `route` ซ้ำ
   - กำหนด `id` (`^[a-z][a-z0-9-]{1,63}$`), `name`, `category`, `description`, `version`, `route` (`^/audit/[a-z0-9/-]+$` ไม่มี `/` ปิดท้าย), `entrypoint` (`"routes:blueprint"`), `supported_sources` (เช่น `["mem-loan-1.9"]` หรือเพิ่ม `"synthetic-demo"` สำหรับทดสอบ), `enabled`
   - ตั้งชื่อ `Blueprint` ใน `routes.py` ให้สื่อถึงโมดูล และคงการใช้ `render_module_template("index.html", ...)`
4. **จัดทำ `README.md` ของโมดูล**: ระบุครบตาม `docs/module-development.md` ได้แก่ วัตถุประสงค์, ระบบบัญชี/เวอร์ชันที่รองรับ, ตาราง/ฟิลด์พร้อมแหล่งยืนยัน, กฎและ expected result (หรือระบุ `รอยืนยัน`), วิธีทดสอบ, ผลลัพธ์และรายการอ้างอิง, ข้อจำกัด และผู้รับผิดชอบ
5. **เขียน tests ตั้งต้นด้วยข้อมูลสังเคราะห์**: อัปเดต `tests/test_logic.py` (ตรวจ `module_id`/`module_version` ตรง `manifest.json`, กรณี `insufficient_data` และกรณีทดสอบเบื้องต้น)
6. **ตรวจสอบ**: รัน `pytest` ทั้งสองโหมด (`.venv/bin/python -m pytest -q` และ `.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib`; บน Windows ใช้ `.venv\Scripts\python.exe`) แล้วตรวจว่าไม่เกิด warning/error ใน Module Registry

## ตัวอย่างคำสั่งจากผู้ใช้

- "ช่วยสร้างโมดูลใหม่ชื่อตรวจการค้ำประกันซ้ำซ้อนในหมวด guarantee จาก module_template"
- "คัดลอกแม่แบบสร้างโมดูล `loan/overdue_check` พร้อม manifest, README และ test ตั้งต้น"
- "ตั้งค่า manifest.json และ route สำหรับโมดูลใหม่ของทีม 03 ให้ไม่ชนกับโมดูลที่มีอยู่"

## ข้อห้าม

- ห้ามแก้ไฟล์เมนูหลักหรือไฟล์ส่วนกลาง (`app.py`, `core/`, `templates/base.html`, `static/`) เพื่อเพิ่มเมนูโมดูล
- ห้ามคัดลอกหรืออ้างอิงข้อมูลจริง พาธใน `local_data/` หรือไฟล์ DBF/SQLite เข้าโมดูล README หรือ tests
- ห้ามเดาชื่อตาราง/ฟิลด์หรือประกาศว่ากฎผ่านการอนุมัติแล้ว หากผู้สอบบัญชียังไม่ยืนยันให้ระบุ `รอยืนยัน` และคงสถานะ `insufficient_data`

## อ้างอิง

- [Module Development Guide](../../../docs/module-development.md)
- [Architecture](../../../docs/architecture.md)
