# คู่มือทดสอบ (ฉบับอบรม)

ทดสอบด้วยข้อมูลสังเคราะห์ทั้งหมด. tests ใน repo สร้างข้อมูลสังเคราะห์ในโฟลเดอร์ชั่วคราวเอง; การทดสอบหน้าเว็บใช้ Dataset จาก `scripts.create_synthetic_dataset` ([เริ่มต้นใช้งาน](getting-started.md) ข้อ 2). รันทุกคำสั่งจากโฟลเดอร์ root ของ repo อบรม

## 1. Automated tests

Windows Command Prompt:

```bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
```

macOS/Linux:

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib
```

ต้องผ่านทั้งสองโหมดก่อนเปิด PR (จำนวน tests ขึ้นกับรุ่นของชุดอบรม ดูบรรทัดสรุปของ pytest). หากล้ม ให้รายงานชื่อ test, traceback, Python version และระบบปฏิบัติการ

tests ที่ควรรู้จัก: `tests/test_module_registry.py` จำลองการคัดลอกแม่แบบโมดูลหลายชุดพร้อมกัน; `tests/test_export.py` อ่าน CSV/XLSX กลับด้วย Python; `tests/test_create_synthetic_dataset.py` ตรวจว่า Dataset สังเคราะห์เปิดได้ใน Explorer โมดูลตัวอย่าง และ export. โมดูลของทีมต้องมี tests ของตัวเองตาม [Module Development](../../docs/module-development.md)

## 2. Smoke test หน้าเว็บก่อนมี Dataset

ทำก่อนสร้าง Dataset (ข้อ 3) บน clone ใหม่: `dir /b local_data\datasets` ต้องตอบว่าไม่พบไฟล์ — ถ้ามี Dataset แล้ว ข้อนี้ไม่ได้ทดสอบสภาพไม่มี Dataset จริง ให้ clone ใหม่ในโฟลเดอร์อื่น. จากนั้นรัน `scripts\check-environment.bat` และ `scripts\start.bat` แล้วเปิด `http://127.0.0.1:8080`:

1. หน้า **ภาพรวม** เปิดได้และแสดงจำนวนโมดูลที่โหลด
2. หน้า **สถานะโมดูล** (`/modules`) แสดง `sample-completeness` เป็นโมดูลที่โหลดแล้ว
3. หน้า **ชุดข้อมูล** และ **สำรวจข้อมูล** แจ้งให้เลือก Dataset เมื่อยังไม่มีชุดพร้อมใช้
4. เมนูโมดูลจัดตามหมวด และหน้าโมดูลตัวอย่างเปิดได้โดยยังไม่รันกฎ

## 3. End-to-end กับ Dataset สังเคราะห์

```bat
.venv\Scripts\python.exe -m scripts.create_synthetic_dataset
scripts\start.bat
```

ข้ามคำสั่งแรกถ้าเคยสร้าง `synthetic_demo` แล้ว. ในเว็บตรวจตามลำดับ:

1. **ชุดข้อมูล**: เลือก `synthetic_demo`; ประเภทข้อมูลเป็น `synthetic`
2. **สำรวจข้อมูล**: เปิด `SYN_MEMBER`, `SYN_LOAN`, `SYN_PAYMNT`; ภาษาไทยในชื่อสมาชิกสังเคราะห์อ่านได้, การแบ่งหน้าและการกรองทำงาน, ผลตรวจรับทางเทคนิคเป็นผ่าน
3. **ตัวอย่างเทคนิค: ตรวจค่าว่างในฟิลด์**: เลือก `SYN_MEMBER` / `SYN_GROUP` → มีรายการเข้าเงื่อนไข; เลือก `SYN_MEMBER` / `SYN_MEMID` → ไม่มีรายการเข้าเงื่อนไข
4. **ดาวน์โหลด CSV/XLSX** จากผลข้อ 3 แล้วเปิดใน Microsoft Excel: ภาษาไทยถูกต้อง, จำนวนรายการตรงกับหน้าเว็บ, มีป้ายตัวอย่างเทคนิค. เลขยาวให้ใช้ XLSX หรือ import CSV โดยกำหนดคอลัมน์เป็น Text

ผลนี้ยืนยันการทำงานของแอปกับข้อมูลสังเคราะห์เท่านั้น ไม่ใช่ผลตรวจกับข้อมูลจริงหรือเกณฑ์สอบบัญชี. บันทึกผลใน [Acceptance ฉบับอบรม](acceptance.md)

## 4. Dataset วงจำกัด (เพิ่มเติม ตามสิทธิ์)

ทีมที่ได้รับอนุญาตอาจได้รับ Dataset วงจำกัดแยกจาก Git ตามช่องทางที่ผู้จัดอบรมกำหนด — **ไม่ใช่เงื่อนไขในการเริ่มพัฒนา**. วางในโฟลเดอร์ `local_data\datasets\<id>\` ตามคำแนะนำที่ได้รับ แล้วตรวจก่อนใช้:

```bat
.venv\Scripts\python.exe -m importers.foxpro.verify --dataset-id <id> --output-root local_data\datasets
```

ห้าม commit, แนบใน issue/PR, ถ่ายภาพหน้าจอที่เห็นค่า หรือส่งให้บริการ AI ภายนอก ([AI & Data Governance](ai-governance.md)); ดูความหมายของผลตรวจใน [Import Validation](../../docs/import-validation.md)

## 5. เกณฑ์จบของแต่ละทีม

- tests ผ่านทั้งสองโหมดบนเครื่องของทีม
- smoke test ข้อ 2 และ end-to-end ข้อ 3 ผ่าน และบันทึกใน [Acceptance ฉบับอบรม](acceptance.md)
- โมดูลของทีมมี tests และ README ตาม Module Development
