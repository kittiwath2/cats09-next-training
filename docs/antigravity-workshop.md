# คู่มือใช้ Antigravity Skills สำหรับชุดอบรม CATS Next

เอกสารนี้สรุปวิธีใช้ Antigravity Skills 5 ตัวที่จัดเตรียมไว้ใต้ `.agents/skills/` เพื่อให้ทีมอบรมสร้างโมดูลตรวจสอบ เขียนกฎแบบอ่านอย่างเดียว จัดหน้า UI ให้ตรงมาตรฐาน เสนอความหมาย Data Dictionary และตรวจความพร้อมก่อนเปิด PR โดยปฏิบัติตามกติกาของโปรเจกต์ได้สม่ำเสมอ

## 1. Antigravity โหลด Skills จากโปรเจกต์อย่างไร

เมื่อเปิดโฟลเดอร์โปรเจกต์นี้เป็น workspace ใน Antigravity ระบบจะค้นหา `.agents/skills/<skill-name>/SKILL.md` อัตโนมัติแบบ **Progressive Disclosure**:

- ตอนเริ่มบทสนทนา Antigravity จะเห็นเฉพาะ `name` และ `description` ของทั้ง 5 skill (ไม่เปลือง context)
- เมื่อสั่งงานที่ตรงเงื่อนไข Antigravity จะเปิดอ่าน `SKILL.md` ของตัวที่เกี่ยวข้องแล้วทำตามขั้นตอนและข้อห้ามของ skill นั้นโดยอัตโนมัติ (หรือผู้เข้าอบรมระบุชื่อ skill ในคำสั่งได้โดยตรง เช่น "ใช้ skill `cats-module-starter` ...")

## 2. สรุป Skills ทั้ง 5 ตัว

| Skill | หน้าที่หลัก | ใช้เมื่อไร | ตัวอย่างคำสั่ง |
|---|---|---|---|
| [`cats-module-starter`](../.agents/skills/cats-module-starter/SKILL.md) | คัดลอก `module_template/` ตั้ง `manifest.json` และ `route` ไม่ซ้ำ ทำ `README.md` และ tests ตั้งต้น | เริ่มสร้างโมดูลใหม่ของทีม | "ช่วยสร้างโมดูลใหม่ในหมวด loan ชื่อ `overdue_check` จากแม่แบบ พร้อม manifest, README และ tests ตั้งต้น" |
| [`cats-audit-logic`](../.agents/skills/cats-audit-logic/SKILL.md) | เขียนกฎตรวจสอบด้วย `AuditContext` อ่านอย่างเดียว, parameterized SQL, `Decimal`, คืน `AuditResult` และ `insufficient_data` | เขียนหรือปรับ `audit_logic.py` และ unit tests | "ช่วยเขียน `audit_logic.py` ตรวจค่าว่าง/เงื่อนไขด้วย `AuditContext` และคืน `insufficient_data` เมื่อตารางว่าง" |
| [`cats-module-ui`](../.agents/skills/cats-module-ui/SKILL.md) | สร้าง/ปรับหน้า `templates/index.html` ด้วย `base.html`, `render_module_template()` และ design tokens กลาง | จัดหน้าแสดงผล ฟอร์ม ตาราง ให้รองรับ 5 พาเลท จอแคบ และการขยายตัวอักษร | "ช่วยจัดหน้า `templates/index.html` ของโมดูลด้วยคลาสกลาง ให้รองรับโหมดสว่าง/มืด 5 พาเลท และจอ 320px" |
| [`cats-dictionary-proposal`](../.agents/skills/cats-dictionary-proposal/SKILL.md) | ร่างและตรวจไฟล์ `docs/data-dictionary/proposals/team-NN.json` ตามคู่มือสอง repo โดยคงข้อไม่รู้เป็น `unknown` | ทีมได้รับมอบหมายเสนอความหมายตาราง/ฟิลด์ (ใช้ได้เมื่อชุดอบรมมีดิกฉบับเผยแพร่) | "ช่วยร่าง `docs/data-dictionary/proposals/team-03.json` สำหรับตารางที่ได้รับมอบหมายและตรวจรูปแบบ JSON" |
| [`cats-pre-pr-check`](../.agents/skills/cats-pre-pr-check/SKILL.md) | ตรวจ branch, ขอบเขตไฟล์, `README.md`, `pytest` สองโหมด และการไม่มีข้อมูลจริงใน diff ก่อนส่ง PR | ก่อน commit และเปิด PR ทุกครั้ง | "ช่วยรัน pre-PR check ตรวจขอบเขตไฟล์ README tests และ privacy ก่อนเปิด PR ของทีม 03" |

> **หมายเหตุสำหรับ `cats-dictionary-proposal`** (ทีม Data Dictionary ตรวจแล้ว 12 ธ.ค. 2569): ทำตามกติกาใน [คู่มือบริหารสองเรโป (§5)](workshop-two-repo-workflow.md); หลักฐานที่ agent อ่านได้คือดิกฉบับเผยแพร่ใน `docs/data-dictionary/` และ issue ที่มอบหมายเท่านั้น — agent ไม่เปิด `local_data/` และไม่รับค่าจาก Dataset วงจำกัด

## 3. ลำดับการใช้งานแนะนำในวันอบรม

1. **เปิด branch ของทีม** ตาม [คู่มือบริหารสองเรโป (§7.1)](workshop-two-repo-workflow.md) (เช่น `team-03/<ชื่องาน>`) — ไม่ทำงานบน `main`
2. **สร้างโครงโมดูล** → ใช้ `cats-module-starter` คัดลอก `module_template/` ตั้ง `manifest.json` ไม่ซ้ำ ทำ `README.md` และ tests ตั้งต้น
3. **เขียนกฎตรวจสอบ** → ใช้ `cats-audit-logic` เขียน `audit_logic.py` ผ่าน `AuditContext` อ่านอย่างเดียวและทดสอบด้วยข้อมูลสังเคราะห์
4. **จัดหน้าแสดงผล** → ใช้ `cats-module-ui` ปรับ `templates/index.html` ด้วยคลาสและ design tokens กลาง ตรวจโหมดสว่าง/มืด 5 พาเลท ขนาดตัวอักษร และจอแคบ
5. **เสนอดิก (ถ้าได้รับมอบหมาย)** → ใช้ `cats-dictionary-proposal` ร่างเฉพาะ `docs/data-dictionary/proposals/team-NN.json` และตรวจด้วย `python -m json.tool`
6. **ตรวจก่อนส่ง PR** → ใช้ `cats-pre-pr-check` ตรวจขอบเขตไฟล์ `README.md` รัน `pytest` สองโหมด ตรวจ privacy และรายงานผลก่อนโดยไม่เปลี่ยน Git index จากนั้นค่อย stage เฉพาะ path ของทีมเมื่อผู้ใช้สั่งเตรียม commit (ไม่ใช้ `git add .` และไม่ push เข้า `main`)

## 4. กติกาความปลอดภัยและข้อมูลระหว่างใช้อบรม

- **จำกัดการเข้าถึงข้อมูลจริง/ชุดจำกัดสิทธิ์**: การทดสอบอัตโนมัติและภาพหน้าจอทุกชิ้นต้องใช้ข้อมูลสังเคราะห์เท่านั้น และห้ามส่งข้อมูลจำกัดสิทธิ์ให้ AI ภายนอกหรือเปิดอ่าน `local_data/` นอกขอบเขตและขั้นตอนที่ผู้รับผิดชอบข้อมูล/ทีม Data Dictionary อนุมัติ
- **ห้ามเดาชื่อตาราง ฟิลด์ ความหมาย หรือกฎสอบบัญชี**: หากยังไม่มีการยืนยันจากผู้สอบบัญชีหรือผู้รับผิดชอบข้อมูล ให้ระบุ `รอยืนยัน` และให้กฎคืน `insufficient_data`
- **ห้ามแก้ไฟล์กลางของระบบโดยพลการ**: เมนูโมดูลต้องมาจาก `manifest.json`, หน้าเว็บต้องใช้ `render_module_template()` และสไตล์ต้องใช้ tokens กลางจาก [UI Guidelines](ui-guidelines.md)
- **ห้าม stage โดยพลการ, ห้าม stage ทั้ง workspace หรือ push `main`**: ในขั้นตรวจให้รายงานผลก่อน แล้วระบุ path ของทีมใน `git add` เฉพาะเมื่อผู้ใช้สั่งเตรียม commit จากนั้นส่งผ่าน Pull Request เพื่อรอ review

## 5. การตรวจสอบเบื้องต้นว่า Skills พร้อมใช้งาน

1. ถาม Antigravity ใน workspace นี้ว่า "ในโปรเจกต์นี้มี CATS skill อะไรบ้าง" — ควรพบทั้ง 5 ตัว (`cats-module-starter`, `cats-audit-logic`, `cats-module-ui`, `cats-dictionary-proposal`, `cats-pre-pr-check`)
2. ทดลองสั่งงานเฉพาะทาง (เช่น สร้างโมดูลจากแม่แบบ หรือตรวจก่อนเปิด PR) แล้วตรวจว่า agent อ้างอิง `SKILL.md` ตัวที่ตรงกับงาน
3. หลังสร้างหรือแก้โมดูล รันทดสอบทั้งสองโหมดเสมอ:

```sh
# macOS / Linux
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib
```

```bat
:: Windows Command Prompt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
```

## เอกสารหลักที่เกี่ยวข้อง

- [Module Development Guide](module-development.md) — สัญญา `AuditContext`, `AuditResult`, `render_module_template()` และข้อกำหนด README โมดูล
- [UI Guidelines](ui-guidelines.md) — Design tokens กลาง 4 ธีม 5 พาเลทสี ขนาดตัวอักษร และเกณฑ์ WCAG 2.2
- [คู่มือบริหารสองเรโป](workshop-two-repo-workflow.md) — รูปแบบ proposal ดิก (§5), คำสั่งทีมบน Windows (§7) และแนวทางข้อมูล (§8)
- [คู่มือทดสอบ](../training/docs/testing.md) — คำสั่ง pytest สองโหมดและ smoke test
- [AGENTS.md](../AGENTS.md) — กติกาหลักสำหรับ AI Coding Agent ในโปรเจกต์นี้
