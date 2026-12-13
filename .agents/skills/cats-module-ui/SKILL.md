---
name: cats-module-ui
description: >-
  Use this skill when creating or styling Jinja templates and HTML/CSS for a
  CATS Next audit module so it uses base.html, render_module_template(), central
  design tokens, bundled offline fonts, all 5 color palettes, light/dark themes,
  font scaling, and narrow-screen reflow.
---

# CATS Module UI

ออกแบบและปรับแต่งหน้าเว็บของโมดูลตรวจสอบให้สอดคล้องกับ UI กลางของ CATS Next ใช้ได้ครบทุกธีม 5 พาเลทสี ฟอนต์ออฟไลน์ 4 แบบ ขนาดตัวอักษร 4 ระดับ และจอแคบ

## เมื่อไรควรใช้

- ผู้ใช้ขอสร้างหรือปรับหน้า `templates/index.html` ของโมดูล ฟอร์มพารามิเตอร์ การแสดงผล `AuditResult` หรือตารางรายการเข้าเงื่อนไข
- ผู้ใช้ต้องการตรวจให้หน้าโมดูลรองรับโหมดสว่าง/มืด 5 พาเลทสี ฟอนต์กลาง (`IBM Plex Thai` / `Sarabun` / `Noto Sans Thai` / `ฟอนต์ระบบ`) จอแคบ (320–390px) หรือการขยายตัวอักษร 200%
- งานสร้างโครงโมดูลใหม่ให้ใช้ `cats-module-starter`; งานกฎคำนวณ/SQL ให้ใช้ `cats-audit-logic`

## ขั้นตอนสั้น ๆ

1. **สืบทอด layout กลางและเรนเดอร์เฉพาะโฟลเดอร์โมดูล**:
   - ใน `routes.py` ใช้ `render_module_template("index.html", ...)` จาก `core.module_registry` เสมอ (ห้ามใช้ `render_template()`)
   - ใน `templates/index.html` ขึ้นต้นด้วย `{% extends "base.html" %}` และใช้ `{{ module.name }}`, `{{ module.category_label }}`, `{{ module.version }}`
2. **ใช้องค์ประกอบและคลาสกลางจาก `docs/ui-guidelines.md`**:
   - หัวหน้า: `.page-heading` + `.eyebrow` + `<h1>` เดียวต่อหน้า + `.lead`
   - กรณีไม่เลือก Dataset: แสดง `.notice` พร้อมลิงก์ไป `url_for('datasets')`
   - ฟอร์มและปุ่ม: `.form-grid`, `.button`, `.button.secondary`, `.action-row` (ทำงานได้ด้วย GET/POST ปกติเมื่อปิด JS)
   - ผลตรวจสอบ: `.panel`, `.metrics`, `.details`, `.table-scroll` ครอบ `<table class="data-table">` และแสดง `limitations` ชัดเจน
   - สถานะและคำเตือน: `.badge` (`.success`, `.warning`, `.danger`), `.notice` (เติม `role="alert"` สำหรับข้อผิดพลาด/คำเตือนสำคัญ) โดยสื่อความหมายด้วยข้อความควบคู่กับสีเสมอ
3. **ใช้เฉพาะ CSS Design Tokens และฟอนต์กลาง (ถ้าจำเป็นต้องเพิ่มสไตล์เฉพาะโมดูล)**:
   - อ้างอิง `var(--color-*)`, `var(--font-sans)`, `var(--font-mono)`, `var(--text-*)`, `var(--space-*)`, `var(--radius-*)` เท่านั้น
   - ปล่อยให้เนื้อหา ฟอร์ม ปุ่ม และตารางสืบทอด `var(--font-sans)` จากกลาง เพื่อให้การสลับฟอนต์ (`IBM Plex Thai`, `Sarabun`, `Noto Sans Thai`, `ฟอนต์ระบบ`) และ fallback ทำงานครบทุกองค์ประกอบ
   - ใช้หน่วย `rem` หรือ `%` (ไม่ฟิกซ์ความกว้าง/ความสูงกล่องข้อความด้วย `px`) เพื่อให้ขยายตัวอักษรและปรับหน้า 320px ได้โดยไม่ล้นแนวนอน
4. **ตรวจความเข้ากันได้**:
   - ตรวจหน้าโมดูลในโหมดสว่างและมืด กับพาเลท `Teal เดิม`, `Ocean Blue`, `Jade Green`, `Plum`, `Warm Persimmon` และลองสลับฟอนต์กลาง (`IBM Plex Thai` vs `Sarabun`)
   - ตรวจขนาดตัวอักษร `ใหญ่มาก` / ขยายเบราว์เซอร์ 200%, จอแคบ 320px/390px (โดยไม่ซ่อนคอลัมน์หรือค่าข้อมูล), คีย์บอร์ด (`Tab`/`Enter`/`Esc` + focus เห็นชัด) และเขียน Flask test client test ตรวจสถานะ 200/409 ด้วยข้อมูลสังเคราะห์

## ตัวอย่างคำสั่งจากผู้ใช้

- "ช่วยจัดหน้า templates/index.html ของโมดูลให้แสดง metrics ตารางข้อยกเว้น และข้อจำกัดตาม UI Guidelines"
- "ปรับหน้าโมดูลให้รองรับธีมมืด 5 พาเลทสี ฟอนต์ Sarabun/IBM Plex และไม่ล้นจอบนความกว้าง 320px"
- "เพิ่มฟอร์มกรองพารามิเตอร์และป้ายสถานะ insufficient_data ที่ทำงานได้แม้ปิด JavaScript"

## ข้อห้าม

- ห้ามใช้ `render_template()` ใน route ของโมดูล (จะชนชื่อไฟล์ `index.html` ข้ามทีม)
- ห้ามใส่สีแบบ hex คงที่ (`#...`), inline `style="color:..."`, `font-family` คงที่ทับ `--font-sans` หรือขนาดฟอนต์ `px` คงที่ใน template/CSS ของโมดูล
- ห้ามเขียนทับสีสถานะกลาง (`--color-success-*`, `--color-warning-*`, `--color-danger-*`)
- ห้ามโหลดฟอนต์ ไอคอน หรือ CSS/JS จาก CDN ภายนอก (ต้องใช้ฟอนต์ออฟไลน์กลางและทำงานบน `127.0.0.1` ได้)
- ห้ามแก้ `templates/base.html` หรือ `static/` กลางโดยไม่ได้รับอนุมัติ และห้ามใช้ข้อมูลจริงในภาพหน้าจอ

## อ้างอิง

- [UI Guidelines](../../../docs/ui-guidelines.md)
- [Module Development Guide](../../../docs/module-development.md)
