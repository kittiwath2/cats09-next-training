# CATS Next — Repo อบรม

Repo นี้เป็นชุดอบรมที่คัดจากโค้ดกลางของ CATS Next แล้ว: แอปเว็บในเครื่อง (local web), Dataset Manager, Data Access แบบอ่านอย่างเดียว, Module Registry, โมดูลตัวอย่าง, แม่แบบโมดูล และตัวสร้าง Dataset สังเคราะห์. **ไม่มีข้อมูลจริงใน repo นี้** และไม่ต้องใช้ข้อมูลจริงในการพัฒนา

เริ่มที่นี่:

1. [เริ่มต้นใช้งาน](training/docs/getting-started.md) — ติดตั้ง สร้าง Dataset สังเคราะห์ เปิดแอป
2. [คู่มือบริหารสองเรโป](docs/workshop-two-repo-workflow.md) §7 — clone, branch ของทีม, commit และ PR; §5 งานดิก; §6 การรับอัปเดต
3. [Module Development](docs/module-development.md) และ [ส่วนกลางที่ใช้ร่วมกัน](training/docs/shared-modules.md)
4. [คู่มือทดสอบ](training/docs/testing.md) และ [Acceptance ฉบับอบรม](training/docs/acceptance.md)
5. [AI & Data Governance](training/docs/ai-governance.md)
6. [คู่มือ Antigravity Skills](docs/antigravity-workshop.md) — สกิล 5 ตัวใต้ `.agents/skills/` โหลดอัตโนมัติเมื่อเปิด repo นี้เป็น workspace

กติกา: ห้าม push ตรงเข้า `main`, ห้าม force push, ห้ามลบหรือย้าย tag; งานทุกชิ้นส่งผ่าน PR. ห้าม commit `local_data/`, DBF/FPT, SQLite, export หรือ log

ประวัติรุ่นของชุดอบรมอยู่ใน [CHANGELOG](CHANGELOG.md); commit ต้นทางของแต่ละ tag อยู่ใน annotation ของ tag และทะเบียน `snapshot-manifest.json` บน `main`
