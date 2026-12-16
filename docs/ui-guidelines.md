# CATS Next — UI Guidelines และ Design Tokens กลาง

เอกสารนี้เป็นคู่มือกลางสำหรับทีมพัฒนาโมดูลตรวจสอบและทีม UI/UX เพื่อให้ทุกหน้าใน CATS Next มีรูปลักษณ์สอดคล้องกัน รองรับการสลับธีมสีและขนาดตัวอักษรได้ครบทุกหน้า ทำงานแบบ local/offline ได้เต็มรูปแบบ และเข้าถึงได้ตามแนวทาง WCAG 2.2

## 1. หลักการพื้นฐานสำหรับโมดูล

1. **สืบทอด `base.html` เสมอ**: ทุกหน้าของโมดูลต้องใช้ `{% extends "base.html" %}` และเรนเดอร์ผ่าน `render_module_template()` (ดู [Module Development Guide](module-development.md)) เพื่อให้ได้เมนูบน เมนูโมดูลจาก manifest แถบ Dataset และตัวควบคุมธีม/ขนาดตัวอักษรอัตโนมัติ
2. **ห้าม hardcode สีหรือขนาดตัวอักษรแบบ `px`**: ใช้ CSS custom properties (`var(--color-*)`, `var(--text-*)`, `var(--space-*)`) จาก `static/style.css` แทน inline `style="color: ..."` หรือ `border: 1px solid #...`
3. **ห้ามโหลด asset จาก CDN ภายนอก**: ไม่ใส่ลิงก์ Google Fonts, CDN CSS/JS หรือไอคอนภายนอก ทุกอย่างต้องรันได้แบบ offline บน `127.0.0.1`
4. **ไม่พึ่ง JavaScript สำหรับฟังก์ชันหลัก**: ฟอร์มคัดกรอง ปุ่มเปิดโมดูล และการแบ่งหน้าต้องทำงานได้ด้วย GET/POST ปกติเมื่อปิด JavaScript

## 2. ระบบธีมสี พาเลทสี ฟอนต์ออฟไลน์ และขนาดตัวอักษรกลาง

`static/preferences.js` ทำงานใน `<head>` ก่อนเรนเดอร์หน้า เพื่ออ่านค่าจาก `localStorage` (แบบ `try/catch` หากถูกบล็อกหรือค่าเสียหายจะคืนค่าเริ่มต้นโดยไม่กระทบการใช้งาน) และตั้งค่า attribute บน `<html>`:

| Attribute บน `<html>` | คีย์ใน `localStorage` | ค่าที่รองรับ | ค่าเริ่มต้น |
|---|---|---|---|
| `data-theme` | `cats_next_theme` | `system` (ตามระบบ), `classic` (สว่างโทนเดิม), `light` (สว่างโทนใหม่), `dark` (มืด) | `system` |
| `data-palette` | `cats_next_palette` | `teal` (Teal เดิม), `ocean` (Ocean Blue), `jade` (Jade Green), `plum` (Plum), `persimmon` (Warm Persimmon) | `teal` |
| `data-font-family` | `cats_next_font_family` | `plex` (IBM Plex Sans Thai), `sarabun` (Sarabun มีหัว), `noto` (Noto Sans Thai), `system` (ฟอนต์ระบบ) | `plex` |
| `data-font-scale` | `cats_next_font_scale` | `sm` (87.5%), `md` (100%), `lg` (112.5%), `xl` (125%) | `md` |

- โหมด `system` ติดตามการตั้งค่าสีของระบบปฏิบัติการผ่าน `@media (prefers-color-scheme: dark)` และทำงานได้แม้ปิด JavaScript
- **ฟอนต์ออฟไลน์และ Fallback**: ไฟล์ฟอนต์ `.woff2` (subsets ไทย + ละติน น้ำหนัก 400–700) ของ `IBM Plex Sans Thai`, `Sarabun` และ `Noto Sans Thai` ฝังอยู่ใน `static/fonts/` และประกาศผ่าน `static/fonts.css` แบบ local 100% (ไม่ใช้ CDN) พร้อมบันทึกสิทธิ์การใช้งานและข้อความลิขสิทธิ์ครบตาม SIL OFL 1.1 ใน `static/fonts/OFL-NOTICE.txt`
  - โมดูลต้องใช้ฟอนต์กลางผ่าน `var(--font-sans)` (สืบทอดจาก `body` โดยอัตโนมัติ) และ `var(--font-mono)` สำหรับรหัส/ชื่อฟิลด์/hash ห้ามกำหนด `font-family` ตายตัวหรือโหลดฟอนต์จาก CDN ภายนอก
  - ค่าเริ่มต้นใน `static/style.css` กำหนด `--font-sans: var(--font-plex)` ดังนั้น**เมื่อปิด JavaScript หน้าเว็บยังคงโหลดและแสดงผลด้วยฟอนต์ออฟไลน์เริ่มต้น (`IBM Plex Sans Thai`) ผ่าน `static/fonts.css` ตามปกติ** (เพียงแต่จะไม่สามารถเปิดเมนูการแสดงผลเพื่อสลับเป็น `Sarabun`, `Noto Sans Thai` หรือ `system` ได้)
  - ทุกตระกูลฟอนต์กำหนด fallback stack เป็น `system-ui, -apple-system, "Segoe UI", sans-serif` (และมี `"Tahoma"` ใน `--font-system`) พร้อม `font-display: swap` หากไฟล์ `.woff2` โหลดไม่ได้ หรือผู้ใช้เลือก `system` หน้าเว็บจะแสดงผลด้วยฟอนต์ระบบได้ตามปกติ
- **พาเลทสี 5 โทน** (`Teal เดิม`, `Ocean Blue`, `Jade Green`, `Plum`, `Warm Persimmon`) เปลี่ยนเฉพาะสีเน้น ลิงก์ ปุ่ม กรอบ focus แถบหัวเว็บ หัวตาราง และพื้นผิวที่เกี่ยวข้อง ทั้งในโหมดสว่างและมืด พร้อมแสดงตัวอย่างสี (swatch) ในเมนู **การแสดงผล**
- **สีสถานะต้องคงความหมายเดิมทุกพาเลท**: พาเลทสีจะไม่เขียนทับ `--color-success-*`, `--color-warning-*`, `--color-danger-*` และ `--color-info-*` เพื่อให้สถานะ **ผ่าน / เตือน / ไม่ผ่าน** และคำเตือนความเป็นส่วนตัวอ่านได้ชัดเจนสม่ำเสมอทุกพาเลท
- **รองรับค่าเดิมใน `localStorage`**: ผู้ใช้ที่เคยบันทึก `cats_next_theme`, `cats_next_palette` หรือ `cats_next_font_scale` ไว้ก่อนหน้ายังใช้งานต่อได้ตามปกติ โดยหากยังไม่มี `cats_next_font_family` (หรือค่าเสียหาย) ระบบจะใช้ `plex` และหากไม่มี `cats_next_palette` จะใช้ `teal` เป็นค่าเริ่มต้นโดยอัตโนมัติ
- ปุ่ม **คืนค่าเริ่มต้น** ในเมนู **การแสดงผล** จะรีเซ็ตทั้ง **4 ค่า** คือ ธีมเป็น `system`, พาเลทเป็น `teal`, ฟอนต์เป็น `plex` และขนาดตัวอักษรเป็น `md` พร้อมลบคีย์ทั้ง **สี่คีย์** (`cats_next_theme`, `cats_next_palette`, `cats_next_font_family`, `cats_next_font_scale`) ออกจาก `localStorage`
- ขนาดตัวอักษรบน `:root` กำหนดเป็นเปอร์เซ็นต์ และทุกองค์ประกอบใช้หน่วย `rem` ทำให้เนื้อหา ตาราง ฟอร์ม ปุ่ม ป้ายสถานะ และเมนูขยายพร้อมกัน และยังรองรับการขยายข้อความ 200% จากเบราว์เซอร์ได้

## 3. CSS Design Tokens ที่พร้อมใช้งาน

โมดูลที่ต้องเขียน CSS เพิ่มใน `{% block head_extra %}` ให้เลือกใช้ token กลางต่อไปนี้แทนค่าสีคงที่:

### พื้นผิวและเส้นขอบ
- `--color-bg`: พื้นหลังหลักของหน้า
- `--color-surface`: พื้นหลังการ์ด/panel
- `--color-surface-subtle`: พื้นหลังส่วนย่อย เช่น กล่อง metric ภายใน panel
- `--color-surface-elevated`: พื้นหลังเมนูย่อย/popover
- `--color-surface-hover` / `--color-surface-active`: พื้นหลังรายการเมื่อชี้หรือเลือก
- `--color-border`, `--color-border-subtle`, `--color-border-strong`: เส้นขอบระดับปกติ อ่อน และเข้ม
- `--color-input-bg`, `--color-input-border`: พื้นหลังและเส้นขอบของ `<input>` และ `<select>`

### ตัวอักษรและลิงก์
- `--color-text`: ตัวอักษรหลัก
- `--color-text-secondary`: ตัวอักษรรอง คำอธิบาย และ label ฟอร์ม
- `--color-text-muted`: ข้อความเสริม วันที่ หรือ metadata
- `--color-text-null`: ค่าว่าง `NULL` ในตาราง
- `--color-link`, `--color-link-hover`: ลิงก์และสถานะชี้

### ปุ่มและ Focus
- `--color-accent`, `--color-accent-hover`, `--color-accent-fg`: ปุ่มหลัก
- `--color-btn-secondary-bg`, `--color-btn-secondary-hover`, `--color-btn-secondary-fg`, `--color-btn-secondary-border`: ปุ่มรอง
- `--color-focus`, `--color-focus-offset`: กรอบ focus สำหรับคีย์บอร์ด (`:focus-visible`)

### สถานะ (ใช้ข้อความและขอบร่วมกับสีเสมอ)
- สำเร็จ / ผ่าน: `--color-success-bg`, `--color-success-fg`, `--color-success-border`, `--color-success-bar`
- เตือน / รอยืนยัน / ความเป็นส่วนตัว: `--color-warning-bg`, `--color-warning-fg`, `--color-warning-border`, `--color-warning-bar`
- ผิดพลาด / ไม่ผ่าน / บล็อก: `--color-danger-bg`, `--color-danger-fg`, `--color-danger-border`, `--color-danger-bar`
- ข้อมูลทั่วไป: `--color-info-bg`, `--color-info-fg`, `--color-info-border`, `--color-info-bar`
- เป็นกลาง: `--color-neutral-bg`, `--color-neutral-fg`, `--color-neutral-border`

### ตัวอักษรและระยะห่าง
- ฟอนต์: `--font-sans` (เปลี่ยนอัตโนมัติตาม `data-font-family`: `--font-plex`, `--font-sarabun`, `--font-noto`, `--font-system`), `--font-mono`
- ขนาดตัวอักษร (`rem`): `--text-xs`, `--text-sm`, `--text-base`, `--text-md`, `--text-lg`, `--text-xl`, `--text-2xl`
- ระยะห่าง (`rem`): `--space-1` (0.25rem) ถึง `--space-8` (2rem)
- มุมโค้ง: `--radius-sm`, `--radius-md`, `--radius-lg`, `--radius-xl`, `--radius-pill`

## 4. คลาสและองค์ประกอบกลาง (Shared Components)

| องค์ประกอบ | คลาส HTML | ตัวอย่างการใช้งาน |
|---|---|---|
| หัวหน้าหน้า | `.page-heading`, `.eyebrow`, `.lead` | ใช้ `<h1>` เพียงหนึ่งหัวข้อต่อหน้า วาง `.badge` เป็นพี่น้องใน `.page-heading` |
| กล่องเนื้อหา / การ์ด | `.panel`, `.cards`, `.panel.card` | ใช้ `.panel` ครอบฟอร์ม ผลตรวจ ตาราง และรายละเอียดข้อจำกัด |
| ตัวเลขสรุป | `.metrics` | วาง `<div><strong>จำนวน</strong><span>คำอธิบาย</span></div>` ด้านใน |
| รายละเอียดคีย์-ค่า | `.details` หรือ `.details.compact` | ใช้ `<dl><dt>หัวข้อ</dt><dd>ค่า</dd></dl>` (ยุบเป็น 1 คอลัมน์อัตโนมัติบนจอแคบ) |
| ปุ่มและแถวปุ่ม | `.button`, `.button.secondary`, `.action-row` | ใช้ `.action-row` เมื่อวางหลายปุ่มเคียงกันเพื่อให้ตัดบรรทัดได้บนจอ 320px |
| ฟอร์มกรอง/พารามิเตอร์ | `.form-grid` | วาง `<label>ชื่อฟิลด์ <select/input></label>` เพื่อให้เต็มความกว้างบนจอแคบ |
| ตารางข้อมูล | `.table-scroll` + `table.data-table` | ครอบตารางด้วย `.table-scroll` เสมอ เพื่อให้เลื่อนเฉพาะตารางไม่ทำให้ทั้งหน้าเลื่อนแนวนอน |
| ป้ายสถานะ | `.badge`, `.badge.success`, `.badge.warning`, `.badge.danger` | ต้องมีข้อความสื่อความหมายชัดเจนเสมอ เช่น `ผ่าน`, `ไม่ผ่าน`, `insufficient_data` |
| กล่องแจ้งเตือน | `.notice`, `.notice.warning`, `.notice.danger`, `.notice.success` | เติม `role="alert"` สำหรับคำเตือนความเป็นส่วนตัวและข้อผิดพลาดสำคัญ |
| คำเตือนความเป็นส่วนตัว | `.privacy-callout` หรือ `.notice.warning[role="alert"]` | ใช้เน้นสถานะข้อมูลที่ยังไม่ผ่านการตรวจความเสี่ยงระบุตัวตนกลับ |
| สถานะว่าง | `.panel.empty-state` | อธิบายสิ่งที่ต้องทำต่ออย่างชัดเจน เช่น ลิงก์ไปเลือก Dataset หรือเลือกตาราง |

### ตัวอย่างโครงสร้างหน้าโมดูลมาตรฐาน

```html
{% extends "base.html" %}
{% block title %}{{ module.name }} · CATS Next{% endblock %}
{% block content %}
<div class="page-heading">
  <div>
    <p class="eyebrow">{{ module.category_label }} · v{{ module.version }}</p>
    <h1>{{ module.name }}</h1>
  </div>
  <span class="badge warning">รอการยืนยันเกณฑ์สอบบัญชี</span>
</div>
<p class="lead">อธิบายวัตถุประสงค์และขอบเขตของโมดูลอย่างกระชับ</p>

<section class="panel">
  <h2>ผลการตรวจสอบ</h2>
  <div class="metrics">
    <div><strong>0</strong><span>รายการในขอบเขต</span></div>
    <div><strong>0</strong><span>รายการที่เข้าเงื่อนไข</span></div>
  </div>
  <div class="table-scroll">
    <table class="data-table">
      <thead><tr><th>rowid</th><th>รายละเอียด</th></tr></thead>
      <tbody><tr><td colspan="2" class="muted">ไม่มีรายการเข้าเงื่อนไข</td></tr></tbody>
    </table>
  </div>
</section>
{% endblock %}
```

## 5. แนวทางการเข้าถึงและการทดสอบ (WCAG 2.2)

- **ความต่างของสี (WCAG 2.2 1.4.3 Contrast Minimum)**: ทุกพาเลททั้งโหมดสว่างและมืดกำหนดคู่สีตัวอักษร ลิงก์ ปุ่ม หัวตาราง และป้ายสถานะให้มี contrast ratio อย่างน้อย `4.5:1` และกรอบ focus อย่างน้อย `3.0:1`; โมดูลควรใช้ token กลางแทนการกำหนดสีเองเพื่อรักษาเกณฑ์นี้ไว้
- **สื่อความหมายด้วยข้อความร่วมกับสี**: อย่าใช้สีเขียว/เหลือง/แดงเพียงอย่างเดียว ต้องมีข้อความระบุสถานะชัดเจนควบคู่กับ `.badge` / `.notice`
- **คีย์บอร์ดและ Focus**: ห้ามปิด `outline` บน `:focus-visible`; องค์ประกอบที่โต้ตอบได้ต้องเข้าถึงด้วย `Tab` และเปิด/ปิดเมนูด้วย `Enter`/`Space`/`Escape` ได้
- **Reflow 320 CSS px และขยายข้อความ 200%**: ห้ามตั้งความกว้างหรือความสูงคงที่ด้วย `px` บนกล่องข้อความ ปุ่ม หรือหัวหน้า; ข้อความยาวหรือรหัส hash ให้ใช้ `overflow-wrap: anywhere` (มีใน `.mono`, `.panel`, `.dataset-strip` แล้ว) และตารางให้อยู่ใน `.table-scroll`
- **Reduced Motion**: ระบบปิด transition/animation อัตโนมัติเมื่อผู้ใช้ตั้ง `prefers-reduced-motion: reduce`; หากโมดูลเพิ่ม animation เองต้องเคารพ media query นี้ด้วย
- **ข้อมูลทดสอบ**: ใช้ข้อมูลสังเคราะห์เท่านั้นในการทดสอบ UI และจับภาพหน้าจอ ห้ามใช้ข้อมูลสหกรณ์จริง
- **ขอบเขตการตรวจอัตโนมัติ vs การตรวจด้วยคน**: การตรวจอัตโนมัติในเบราว์เซอร์ (รวมถึงการจำลองขนาดข้อความผ่าน `document.documentElement.style.fontSize = '200%'` และการสุ่มตรวจ contrast ขององค์ประกอบตัวอย่าง) ยืนยันได้เฉพาะจุดที่สคริปต์ตรวจสอบเท่านั้น ไม่ใช่การรับรองว่าผ่าน WCAG 2.2 AA ครบทั้งเว็บไซต์ และ**ไม่ใช่การกด browser zoom จริง** จึงต้องตรวจด้วยคนตามหัวข้อที่ 6 ประกอบก่อนส่งมอบ

## 6. รายการตรวจรับ UI ด้วยคนก่อนแจกชุดอบรม (Manual Human Verification Checklist)

รายการนี้ใช้เป็นเกณฑ์ตรวจด้วยคนควบคู่กับชุดทดสอบอัตโนมัติ (Integration Lead สามารถเชื่อมหัวข้อนี้จากเอกสาร Acceptance ฉบับอบรมได้โดยตรง) โดยใช้ชุดข้อมูลสังเคราะห์เท่านั้น:

### เกณฑ์บังคับบน Windows + Microsoft Edge (ก่อนแจกชุดอบรม)
- [ ] **Browser Zoom จริง 200% (`Ctrl +` / การตั้งค่า Text size ของเบราว์เซอร์)**: ทดสอบใน Microsoft Edge บน Windows ที่ความกว้างจอปกติและจอแคบ ทุกหน้าหลัก (`/`, `/datasets`, `/explore`, `/modules`, `/about`, หน้าโมดูลตัวอย่าง, หน้า 409/503) ว่าไม่มีข้อความซ้อนทับ ปุ่มถูกบัง หรือหน้าเลื่อนแนวนอนโดยไม่จำเป็น *(ต่างจากการจำลองด้วย `document.documentElement.style.fontSize = '200%'` ในสคริปต์อัตโนมัติ)*
- [ ] **Windows DPI Scaling (100%, 125%, 150%) และฟอนต์ภาษาไทย**: ตรวจการแสดงผลสระ วรรณยุกต์ และตัวเลขตาราง (`tabular-nums`) ในทั้ง 4 ตัวเลือกฟอนต์ (`IBM Plex Sans Thai`, `Sarabun`, `Noto Sans Thai`, `System`) ทั้งโหมดสว่างและมืด
- [ ] **การจำค่าและการคืนค่าเริ่มต้น**: ทดลองเปลี่ยนธีม พาเลทสี ฟอนต์ และขนาดตัวอักษร ปิดแท็บ/รีโหลด แล้วกด **คืนค่าเริ่มต้น** เพื่อตรวจว่าค่าทั้ง 4 กลับเป็นค่าเริ่มต้น (`system`, `teal`, `plex`, `md`) และลบคีย์ใน `localStorage` ครบทั้ง 4 คีย์
- [ ] **ทดสอบแยกสิทธิ์ข้อมูลหน่วยงานจากอีกบัญชีผู้ใช้บน Windows เครื่องเดียวกัน (Multi-Account Local Auth)**:
  1. บัญชี A เปิดแอป (`scripts\start.bat`) จด**รหัสยืนยันตัวผู้ใช้ในเครื่อง**จากหน้าต่าง Command Prompt ของบัญชี A แล้วปลดล็อกใน `/datasets`, นำเข้า DBF/ZIP สังเคราะห์, เลือกชุด, เปิด `/explore`, รันโมดูลตัวอย่าง และส่งออก CSV/XLSX
  2. สลับไปอีกบัญชีบน Windows เครื่องเดียวกัน (บัญชี B) เปิด `http://127.0.0.1:8080/`, `/datasets`, `/explore`, `/audit/sample/completeness/`, `/audit/sample/completeness/export` และ URL สถานะงาน `/datasets/jobs/<job_id>` / `/datasets?job=<job_id>`
  3. ยืนยันว่าบัญชี B **ไม่เห็นชื่อชุดข้อมูลหน่วยงาน ไม่เห็นจำนวนชุดในหน้าแรก ไม่สามารถเลือกชุด/ดูค่าแถว/รันโมดูล/ส่งออก หรือดูสถานะงานได้** และไม่สามารถนำ `csrf_token` จากหน้าเว็บมาปลดล็อกแทนรหัสจากคอนโซลได้

### การเข้าถึงและการใช้งานจริงทุกแพลตฟอร์ม
- [ ] **คีย์บอร์ดทั้งหน้า (Keyboard-Only Walkthrough)**: ใช้เฉพาะ `Tab`, `Shift+Tab`, `Enter`, `Space`, ลูกศร และ `Escape` ผ่านทุกหน้า ตรวจลำดับโฟกัสไม่กระโดดข้าม ไม่มี keyboard trap กรอบโฟกัสเห็นชัดทุกองค์ประกอบ และกด `Escape` ปิดเมนูพร้อมคืนโฟกัสกลับปุ่มเปิดได้
- [ ] **จอแคบ 320px / 390px ด้วยมือจริง**: ตรวจแถบ `snapshot_id` (`.dataset-strip-meta`) ว่าเลื่อนดูค่าเต็ม 64 ตัวอักษรได้ทั้งด้วยทัชแพด/เมาส์และคีย์บอร์ดหลัง `Tab` เข้าไป, ตัวสลับตารางใช้งานสะดวก, และตารางใน `.table-scroll` เลื่อนดูครบทุกคอลัมน์โดยไม่ซ่อนข้อมูลหรือบังปุ่มแบ่งหน้า
- [ ] **ปิด JavaScript**: ตรวจว่าหน้าเว็บยังแสดงผลด้วยฟอนต์ออฟไลน์เริ่มต้น (`IBM Plex Sans Thai`) ตาม `style.css`, ปฏิบัติตาม `prefers-color-scheme` ของระบบ, เปิดเมนูโมดูล `<details>` ได้, และสลับตาราง/กรอง/แบ่งหน้าด้วย GET ได้ปกติ
- [ ] **Screen Reader และการสื่อความหมายที่ไม่พึ่งสีอย่างเดียว**: ทดลองอ่านด้วย NVDA (Windows) หรือ VoiceOver ตรวจป้าย `aria-label`, ลำดับหัวข้อ `h1 -> h2 -> h3`, และยืนยันว่าสถานะตรวจรับ (ผ่าน/รอตรวจ/ไม่ผ่าน) คำเตือนความเป็นส่วนตัว และสถานะโมดูลเข้าใจได้ครบแม้มองแบบขาวดำ
- [ ] **โหมด `prefers-reduced-motion` และธีม `classic` (สว่างโทนเดิม)**: เปิด Reduce Motion ของ OS แล้วสลับธีม/เปิดเมนูว่าไม่มีแอนิเมชันรบกวน และตรวจความคมชัดของโหมดสว่างโทนเดิมในทั้ง 5 พาเลท
- [ ] **ตรวจหลังรวมเข้า `main`**: รันชุดทดสอบรวม (`pytest` ทั้งสองโหมด) และตรวจหน้าเว็บจริงอีกครั้งหลังผสานงานจากทุกทีมเข้า `main`

## 7. ข้อกำหนดและข้อจำกัดความปลอดภัยของหน้าจัดการชุดข้อมูล (`/datasets`)

- **ตรวจผ่านก่อนเผยแพร่ (Verify before publish)**: ทั้งการรับชุดข้อมูลอบรมและการนำเข้าข้อมูลของหน่วยงานเองจะตรวจรับในพื้นที่ชั่วคราว (hidden staging) ก่อนเผยแพร่ หาก `technical_status != passed` หรือความสัมพันธ์ตาม `package-manifest.json` ไม่ครบ งานจะจบแบบล้มเหลวและไม่ปล่อยชุดข้อมูลนั้นให้เลือกใช้
- **ขอบเขตตำแหน่งไฟล์ของข้อมูลหน่วยงานจริง**: ระบบปฏิเสธทั้งโฟลเดอร์ต้นทาง DBF/FPT และโฟลเดอร์ปลายทางที่อยู่ใน Git repo / workspace รวมถึง symbolic link ของโฟลเดอร์หรือไฟล์ต้นทาง และบันทึกข้อมูลหน่วยงานไว้นอกโฟลเดอร์โปรเจกต์ (`CATS_NEXT_PRIVATE_DATA_ROOT`, ค่าเริ่มต้นบน Windows คือ `%LOCALAPPDATA%\CATS-Next\private_data\datasets`)
- **ข้อจำกัดสำคัญเรื่องสิทธิ์ระดับระบบปฏิบัติการ (OS User Account)**: การเก็บไฟล์ไว้นอก workspace และ Git ช่วยแยกตำแหน่งไฟล์เพื่อลดความเสี่ยงเผลอ commit หรือให้เครื่องมือสแกนโฟลเดอร์โปรเจกต์อัตโนมัติ **แต่ไม่ได้ตัดสิทธิ์ระดับระบบปฏิบัติการของเครื่องมือ AI หรือโปรแกรมอื่นที่ทำงานด้วยบัญชีผู้ใช้ระบบ (OS user account) เดียวกัน**
  - **เงื่อนไขการใช้เครื่องควบคุมข้อมูลจริง**: เมื่อใช้งานหรือทดสอบกับข้อมูลจริงที่ยังไม่ผ่านการปกปิด (`ข้อมูลจริงที่ยังไม่ผ่านการปกปิด—ใช้เฉพาะเครื่องนี้`) ผู้ถือข้อมูลต้องใช้บน**เครื่องควบคุมหรือบัญชีผู้ใช้ระบบปฏิบัติการที่แยกต่างหาก** ซึ่ง**ไม่เปิดใช้งาน AI coding agent, ส่วนขยาย AI ใน IDE หรือบริการ AI ภายนอก** ภายใต้บัญชีเดียวกัน และไม่ส่งข้อมูล ภาพหน้าจอ หรือไฟล์ผลลัพธ์ออกภายนอก
- **การยืนยันตัวผู้ใช้ในเครื่องสำหรับข้อมูลหน่วยงานจริง (Local Agency Access Code)**: แอปสุ่มรหัสเข้าใช้ใหม่ทุกครั้งที่เปิดเซิร์ฟเวอร์ (`secrets.token_urlsafe`) แสดงเฉพาะในคอนโซลของผู้เปิดแอป **ไม่รับรหัสคงที่จาก environment variable, ไม่แจกบนหน้าเว็บ และแยกขาดจากโทเคน CSRF**; ผู้ใช้ต้องยืนยันรหัสผ่าน `POST /datasets/agency-auth/unlock` ก่อนจึงจะเห็นรายการชุดข้อมูลหน่วยงาน นำเข้า เลือกชุด เปิด Explorer รันโมดูล/export หรือดูสถานะงานได้ เมื่อรีสตาร์ตเซิร์ฟเวอร์ session และรหัสเดิมทั้งหมดจะหมดอายุทันที และกดล็อกคืนได้ตลอดเวลา (`POST /datasets/agency-auth/lock`) พร้อมตั้ง `Cache-Control: no-store, private`
- **การป้องกันคำขอข้ามแหล่งที่มาและ DNS Rebinding (Host, Same-Origin & CSRF)**: แอปจำกัด `TRUSTED_HOSTS` เฉพาะ `127.0.0.1` และ `localhost` (รองรับการเปลี่ยนพอร์ตผ่าน `CATS_NEXT_PORT`) เพื่อปฏิเสธคำขอที่ใช้ `Host` ภายนอกตั้งแต่ `GET`/`POST` และคำขอ `POST` ที่เปลี่ยนสถานะบน `/datasets` ตรวจ `Origin` / `Referer` / `Sec-Fetch-Site` พร้อมโทเคน CSRF ผูกกับ session ทั้งในโหมด JavaScript และฟอร์มปกติ คำขอข้าม origin จะถูกปฏิเสธด้วย HTTP `403`
- **แยกผลตรวจโครงสร้าง/จำนวนแถวออกจากยอดบัญชี**: ผลผ่านทางเทคนิคจาก Technical Verifier ยืนยันเฉพาะโครงสร้างและจำนวนแถว ส่วนการเทียบยอดและรายงานระบบเดิมต้องให้ผู้สอบบัญชีหรือผู้ถือข้อมูลยืนยันด้วยตนเองเสมอ
