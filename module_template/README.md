# Module Template — ทีม A

คัดลอกโฟลเดอร์นี้ไป `audit_modules/<category>/<python_folder>/` โดย `<python_folder>` เป็นชื่อ Python เช่น `interest_check` (ไม่ใช้เครื่องหมายขีดกลางในชื่อโฟลเดอร์) แล้วแก้ manifest ID/route/หมวดหมู่/ชื่อ/ระบบต้นทางให้ไม่ซ้ำ เปลี่ยน `enabled` เป็น `true` และ restart แอป เมนูจะปรากฏโดยไม่แก้ไฟล์เมนูหลัก

Template ที่ยังไม่แก้ audit logic จะแสดง `insufficient_data` เสมอ; ต้องให้ผู้สอบบัญชียืนยันกฎและฟิลด์ก่อนใช้จริง ดู [คู่มือโมดูล](../docs/module-development.md)

## หน้าเว็บและการชนกันของ template

ใช้ `render_module_template("index.html", ...)` จาก `core.module_registry` แทน `render_template` ระบบจะอ่าน template จากโฟลเดอร์ `templates/` ของโมดูลนี้เท่านั้น จึงไม่ชนกับทีมอื่นที่คัดลอกแม่แบบเดียวกัน และในหน้า template ใช้ `module` (ข้อมูลจาก manifest) ได้ เช่น `{{ module.name }}`. อย่าส่ง `template_folder` ให้ `Blueprint` ถ้าไม่จำเป็น; หากโมดูลใช้ `render_template` กับชื่อไฟล์ที่ซ้ำโมดูลอื่น หน้า **สถานะโมดูล** จะแสดงคำเตือน

ระบบบล็อก route ของโมดูลให้อัตโนมัติ (HTTP 409) เมื่อ Dataset ที่เลือกมาจากระบบต้นทางที่ไม่อยู่ใน `supported_sources`; เมนูจะแสดง "(ไม่รองรับ)" และจัดกลุ่มตาม `category`
