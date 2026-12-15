# CATS Next (repo อบรม) — Agent Instructions

อ่าน README.md, training/docs/getting-started.md, docs/architecture.md, docs/module-development.md และ docs/workshop-two-repo-workflow.md §5–§8 ก่อนแก้ไฟล์

- ทำงานใน branch ของทีม (`team-NN/<งาน>`) และโฟลเดอร์ของทีม; ไฟล์กลางแก้เมื่อ Integration Lead อนุญาตใน issue; ส่งงานผ่าน PR เข้า `main`
- ก่อนเริ่มงานและก่อน PR ทำตาม [ขั้นตอนทำงานของทีม](training/docs/core-team-development-workflow.md): working tree สะอาด, `git fetch origin --tags`, `git pull --ff-only` บน `main`, `git merge main` เข้า branch ทีม, tests สองโหมด. ห้าม force push
- เมนูโมดูลต้องมาจาก manifest ใช้ UI กลางและ Data Access ส่วนกลางแบบ read-only
- ห้ามกำหนด path ของ Dataset ในโมดูล ห้ามฝัง credential ข้อมูลจริง ข้อมูลส่วนบุคคล หรือข้อมูลสหกรณ์ลง Git
- tests และงานที่ agent ทำใช้ข้อมูลสังเคราะห์ (`python -m scripts.create_synthetic_dataset` และ fixture ใน tests). Dataset อบรมจากแพ็กเกจเป็นข้อมูลจำกัดสิทธิ์: agent ห้ามเปิดไฟล์ใน `local_data/` หรือแพ็กเกจ `.zip` และห้ามส่งค่าจากหน้าเว็บ/export ไปบริการ AI ภายนอก
- ห้ามคิดชื่อตาราง/ฟิลด์ ความหมายข้อมูล หรือกฎตรวจสอบขึ้นเอง; บันทึกสิ่งที่ยังไม่ยืนยันเป็น `รอยืนยัน` ใน README โมดูลหรือข้อเสนอดิก
- ใช้ parameterized SQL และตรวจ identifier กับ schema; ใช้กฎที่กำหนดผลได้แน่นอนและแสดง `insufficient_data` เมื่อหลักฐานไม่พอ
- เพิ่ม tests และ README ของโมดูล: วัตถุประสงค์ หลักฐาน กฎ ข้อจำกัด วิธีทดสอบ
- รัน tests ทั้งสองโหมดก่อน PR และรายงานไฟล์ที่แก้ ผลทดสอบ ประเด็นค้าง; ห้าม merge เอง
