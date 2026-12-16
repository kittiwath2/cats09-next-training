# CATS Next (repo อบรม `Thichaz/cats-next-training`) — Agent Instructions

อ่านก่อนเริ่มงาน: [README.md](README.md), [training/docs/getting-started.md](training/docs/getting-started.md), [docs/architecture.md](docs/architecture.md), [docs/module-development.md](docs/module-development.md), [docs/ui-guidelines.md](docs/ui-guidelines.md) และ [docs/workshop-two-repo-workflow.md](docs/workshop-two-repo-workflow.md) (§5–§8)

## ข้อมูลและความเป็นส่วนตัว ([training/docs/ai-governance.md](training/docs/ai-governance.md))
- ห้ามนำ DBF/FPT, SQLite, ZIP อบรม, export (CSV/XLSX), log, ค่าแถว, ภาพที่เห็นข้อมูล, credential หรือรหัสเข้าใช้จากคอนโซลเข้า Git, PR, issue หรือ prompt ของ AI แม้ repo เป็น private
- automated tests, fixture และภาพประกอบใช้**ข้อมูลสังเคราะห์**เท่านั้น (`python -m scripts.create_synthetic_dataset` และ fixture ใน tests)
- **agent ใน repo อบรมห้ามเปิดแพ็กเกจ `.zip` และห้ามเปิดไฟล์ใน `local_data/`** และห้ามส่งค่าจากหน้าเว็บหรือไฟล์ export ไปบริการ AI ภายนอก
- เมนูโมดูลต้องมาจาก manifest ใช้ UI กลางและ Data Access กลางแบบ read-only (parameterized SQL + ตรวจ identifier กับ schema) และห้ามกำหนด path ของ Dataset ในโมดูล

## การอนุมัติ
- AI เตรียมหลักฐาน, tests หรือแม่แบบได้ แต่**ห้าม**อ้างว่าตรวจ privacy ผ่าน, ลงชื่อแทนคน, เปลี่ยน `approved_for_distribution` เป็น `true` หรืออัปโหลด Release โดยไม่มีคำตัดสินของมนุษย์ที่บันทึกไว้

## Git ([docs/workshop-two-repo-workflow.md](docs/workshop-two-repo-workflow.md) §6.3, §7)
- ทำงานบน branch ของทีม (`team-NN/<งาน>`) และโฟลเดอร์ของทีม; ไฟล์กลางแก้เมื่อ Integration Lead อนุญาตใน issue เท่านั้น
- ห้าม push ตรงเข้า `main`, `force push`, `rebase` งานทีม, `reset --hard`, ลบ/ย้าย tag หรือ merge PR เข้า `main` เอง; ใน**งานบน branch ทีม**ห้ามใช้ `git add .` หรือ `git add -A` (ให้ระบุ path ของทีมทีละไฟล์ — ยกเว้นเฉพาะขั้น sync ของ Integration Lead ที่จำกัด path ตาม allowlist พร้อมตรวจรายการ staged ใน §3.2)
- รับอัปเดตจาก `main` ด้วย `git merge main` ตามคู่มือสอง repo; ก่อนเริ่มงานและก่อน PR ทำตาม [ขั้นตอนทำงานของทีม](training/docs/core-team-development-workflow.md) (working tree สะอาด, `git fetch origin --tags`, `git pull --ff-only` บน `main`, `git merge main` เข้า branch ทีม, tests สองโหมด)
- ก่อน commit/PR ให้ตรวจครบทั้ง **staged, unstaged, untracked** และ**เปิดดูไฟล์ภาพ/PDF ที่จะส่ง**ทุกไฟล์ว่าไม่มีข้อมูลจริงหรือข้อมูลส่วนบุคคล

## คุณภาพและงานสอบบัญชี ([training/docs/testing.md](training/docs/testing.md))
- ใช้สกิล [cats-pre-pr-check](.agents/skills/cats-pre-pr-check/SKILL.md) ก่อน commit/PR และรัน tests ทั้งสองโหมด (`pytest -q` และ `pytest -q -p no:cacheprovider --import-mode=importlib`)
- ห้ามให้ AI คิดชื่อตาราง/ฟิลด์ ความหมายข้อมูล หรือกฎสอบบัญชีแทนผู้สอบบัญชี; ระบุสิ่งที่ยังไม่ยืนยันเป็น `unknown` / `รอยืนยัน` ตามจริงใน README โมดูลหรือข้อเสนอดิก ([docs/data-dictionary/proposals/README.md](docs/data-dictionary/proposals/README.md))
- กฎตรวจสอบต้อง deterministic และแสดง `insufficient_data` เมื่อหลักฐานไม่พอ; เพิ่ม tests และ README ของโมดูล (วัตถุประสงค์ หลักฐาน กฎ ข้อจำกัด วิธีทดสอบ) และรายงานไฟล์ที่แก้ ผลทดสอบ ประเด็นค้างใน PR
