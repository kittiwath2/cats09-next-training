# CATS Next — Repo อบรม

Repo นี้เป็นชุดอบรมที่คัดจากโค้ดกลางของ CATS Next ประกอบด้วย:
- แอปเว็บในเครื่อง (local web)
- Dataset Manager และ Data Access แบบอ่านอย่างเดียว
- Module Registry, โมดูลตัวอย่าง และแม่แบบโมดูล
- เครื่องมือติดตั้งแพ็กเกจ Dataset อบรม
- ตัวสร้าง Dataset สังเคราะห์

**ไม่มี Dataset หรือข้อมูลจริงใน repo นี้.** Dataset อบรมที่ผู้ถือข้อมูลอนุมัติส่งเป็นแพ็กเกจ ZIP แยกจาก Git ทางช่องทางจำกัดสิทธิ์. ข้อมูลสังเคราะห์ใช้กับ automated tests, smoke test และกรณีสำรองเท่านั้น

เริ่มที่นี่:

1. [เริ่มต้นใช้งาน](training/docs/getting-started.md): ติดตั้งจาก tag ที่ประกาศ แล้ว [รับแพ็กเกจ Dataset อบรมที่แจก](training/docs/dataset-package.md) (ตรวจ SHA-256 → รับผ่านหน้าชุดข้อมูล → verifier และความสัมพันธ์) จากนั้นเปิดแอป
2. คู่มือติดตั้งและตรวจรับแบบมีภาพประกอบ: [อ่านบน GitHub (Markdown)](training/docs/core-team-setup.md) · [ดาวน์โหลด PDF](training/docs/core-team-setup.pdf)
3. [ขั้นตอนทำงานของทีม](training/docs/core-team-development-workflow.md): รับรุ่นใหม่เข้า branch ทีมก่อนเริ่มงาน และตรวจก่อนเปิด PR
4. [คู่มือบริหารสองเรโป](docs/workshop-two-repo-workflow.md) (รายละเอียดหลัก):
   - หัวข้อ 7: clone, branch ของทีม, commit และ PR
   - หัวข้อ 5: งานดิก
   - หัวข้อ 6: การรับอัปเดต
5. [Module Development](docs/module-development.md) และ [ส่วนกลางที่ใช้ร่วมกัน](training/docs/shared-modules.md)
6. [คู่มือทดสอบ](training/docs/testing.md) และ [Acceptance ฉบับอบรม](training/docs/acceptance.md)
7. [AI & Data Governance](training/docs/ai-governance.md)
8. [คู่มือ Antigravity Skills](docs/antigravity-workshop.md): สกิล 5 ตัวใต้ `.agents/skills/` โหลดอัตโนมัติเมื่อเปิด repo นี้เป็น workspace

**กติกา:**
- ห้าม push ตรงเข้า `main`, ห้าม force push และห้ามลบหรือย้าย tag. งานทุกชิ้นส่งผ่าน PR
- ห้าม commit `local_data/`, แพ็กเกจ Dataset (`.zip`), DBF/FPT, SQLite, export หรือ log
- ห้ามแนบแพ็กเกจ หรือภาพที่เห็นข้อมูลจากแพ็กเกจ ใน issue/PR

ประวัติรุ่นของชุดอบรมอยู่ใน [CHANGELOG](CHANGELOG.md). commit ต้นทางของแต่ละ tag อยู่ใน annotation ของ tag และทะเบียน `snapshot-manifest.json` บน `main`
