---
name: cats-pre-pr-check
description: >-
  Use this skill right before committing or opening a pull request in CATS Next
  to verify branch name, file scope, module README, pytest in both import modes,
  and absence of real/sensitive data in the diff.
---

# CATS Pre-PR Check

ตรวจความเรียบร้อยของขอบเขตไฟล์ เอกสาร การทดสอบ และความปลอดภัยของข้อมูลก่อน commit และเปิด Pull Request

## เมื่อไรควรใช้

- ผู้ใช้บอกว่าพร้อมส่งงาน ขอตรวจ diff ก่อน commit หรือก่อนเปิด PR
- ผู้ใช้ต้องการตรวจว่าไม่มีไฟล์ข้อมูลจริง พาธเครื่อง หรือการแก้ไฟล์นอกขอบเขตหลุดเข้า Git

## ขั้นตอนสั้น ๆ

1. **ตรวจ branch และขอบเขตไฟล์**:
   - รัน `git branch --show-current` — ต้องเป็น branch งานของทีม (เช่น `team-03/<งาน>` หรือ `feat/...`) ไม่ใช่ `main`
   - รัน `git status --short` — ยืนยันว่าไฟล์ที่แก้/เพิ่มอยู่ในโฟลเดอร์ของทีม (`audit_modules/<category>/<module>/` หรือ `docs/data-dictionary/proposals/team-NN.json`) เท่านั้น หากแตะไฟล์กลางโดยไม่ได้รับอนุญาตให้หยุดและแจ้งผู้ดูแล
2. **ตรวจไฟล์บังคับของโมดูล**:
   - ยืนยันว่ามี `manifest.json`, `README.md` (ครบวัตถุประสงค์ เกณฑ์/สถานะ `รอยืนยัน` แหล่งข้อมูล วิธีทดสอบ ข้อจำกัด) และ tests สังเคราะห์
   - หากมีไฟล์ proposal JSON ให้รัน `python -m json.tool <file>` ผ่านก่อน
3. **รัน tests ทั้งสองโหมด**:
   - macOS/Linux: `.venv/bin/python -m pytest -q` และ `.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib`
   - Windows: `.venv\Scripts\python.exe -m pytest -q` และ `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib`
4. **ตรวจความสะอาดของ diff แบบอ่านอย่างเดียว (ห้ามเปลี่ยน Git index ระหว่างตรวจ)**:
   - ตรวจรายชื่อไฟล์จาก `git status --short` และ `git diff --cached --name-only` ว่าไม่มี `.dbf`, `.fpt`, `.cdx`, `.dbc`, `.sqlite`, `.db`, `.csv`, `.xlsx`, `.zip`, `.log`, `local_data/`, `.env`, `.venv/`
   - ตรวจเนื้อหาให้ครบทั้ง 3 ส่วน: **staged** (`git diff --cached`), **unstaged** (`git diff`) และ **ไฟล์ใหม่ที่ยังไม่ track** ของทีม ว่าไม่มี token (`TOK_...`, `PWD_...`), ชื่อสมมติจากชุดข้อมูล, พาธเครื่อง (`/Users/...`, `C:\Users\...`), ค่าแถวจริง ชื่อบุคคล/สหกรณ์ หรือ credential
5. **รายงานผลการตรวจก่อน (ยังไม่ stage)**:
   - สรุปให้ผู้ใช้ตรวจก่อนทุกครั้ง: branch ปัจจุบัน, รายชื่อไฟล์ที่แก้/เพิ่ม, ผล `pytest` ทั้งสองโหมด, ผลตรวจ privacy, ข้อจำกัด และประเด็นที่ยัง `รอยืนยัน` สำหรับใส่ในคำอธิบาย PR
6. **เตรียม stage เฉพาะเมื่อผู้ใช้สั่งให้เตรียม commit**:
   - เมื่อผู้ใช้ยืนยันและสั่งเตรียม commit แล้วเท่านั้น จึงใช้ `git add <path ของทีมเท่านั้น>` ทีละรายการ แล้วตรวจซ้ำด้วย `git diff --cached --name-only` และ `git diff --cached`

## ตัวอย่างคำสั่งจากผู้ใช้

- "ช่วยตรวจโค้ด diff README และ tests ก่อนเปิด PR ของทีม 03"
- "เช็กให้หน่อยว่าในงานของเรามีไฟล์ต้องห้ามหรือข้อมูลจริงหลุดมาไหมก่อน commit"
- "รัน pre-PR check สำหรับโมดูล `audit_modules/loan/overdue_check`"

## ข้อห้าม

- **ห้ามรัน `git add` ในขั้นตรวจ** เพื่อไม่ให้เปลี่ยน Git index ระหว่าง review; stage เฉพาะเมื่อผู้ใช้สั่งเตรียม commit
- **ห้ามใช้ `git add .` หรือ `git add -A`** (ห้าม stage ทั้ง workspace เด็ดขาด ต้องระบุ path ของทีมทีละรายการ)
- **ห้าม push ตรงเข้า `main`**, ห้าม `git push --force`, ห้ามลบหรือย้าย tag และห้าม merge เข้า `main` เองโดยไม่มีการ review
- ห้ามแนบข้อมูลสหกรณ์จริง ไฟล์จาก `local_data/` หรือภาพหน้าจอที่มีข้อมูลจริงลง commit หรือ PR

## อ้างอิง

- [คู่มือบริหารสองเรโป (§7–§8)](../../../docs/workshop-two-repo-workflow.md)
- [Testing Guide](../../../training/docs/testing.md)
- [AGENTS.md](../../../AGENTS.md)
