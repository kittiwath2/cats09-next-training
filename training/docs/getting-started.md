# เริ่มต้นใช้งาน (ฉบับอบรม)

คู่มือนี้พาตั้งแต่ติดตั้งจนเปิดแอปกับ **Dataset อบรมที่ได้รับเป็นแพ็กเกจ** แยกจาก Git. ทุกคำสั่งรันจากโฟลเดอร์ root ของ repo อบรม. ไม่ต้องใช้ไฟล์ DBF/FPT ใด ๆ. Dataset สังเคราะห์ใช้กับ automated tests และเป็นกรณีสำรอง (ข้อ 4)

## 1. ติดตั้งบน Windows

1. ติดตั้ง Python 3.12–3.14 และ Git ตามนโยบายเครื่อง
2. Clone repo อบรมและสร้าง branch ของทีมจาก tag ที่ประกาศ ตาม [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) §7.1
3. เปิด Command Prompt ในโฟลเดอร์ repo แล้วรัน:

```bat
scripts\setup.bat
scripts\check-environment.bat
```

`setup.bat` สร้าง `.venv` ในโฟลเดอร์ repo และติดตั้ง dependencies โดยไม่แก้ System PATH. `check-environment.bat` แสดงเวอร์ชันและจำนวนโมดูลที่โหลด

## 2. รับแพ็กเกจ Dataset อบรม

ทำตาม [รับและตรวจแพ็กเกจ Dataset อบรม](dataset-package.md) ตามลำดับนี้:

1. ดาวน์โหลด `<DATASET_ID>.zip` ใต้ **Assets** ของ private GitHub Release ของ tag ที่ประกาศ (ไม่ใช่ Source code) แล้วตรวจ SHA-256 กับค่าที่ประกาศ
2. รับแพ็กเกจผ่านหน้า **ชุดข้อมูล** (`/datasets`) การ์ด **งานที่ 1 · รับชุดข้อมูลอบรมที่แจก**. ใช้ `scripts.dataset_package install` เป็นวิธีสำรอง
3. รัน technical verifier และ `check-relationships`

ทั้งสามขั้นต้องผ่านก่อนใช้ Dataset. แพ็กเกจและไฟล์ใน `local_data\` ห้าม commit, ห้ามแนบใน issue/PR และห้ามส่งให้บริการ AI ภายนอก ([AI & Data Governance](ai-governance.md))

## 3. เปิดแอปและลองใช้งาน

```bat
scripts\start.bat
```

เปิด `http://127.0.0.1:8080` แล้วทำตามลำดับ:

1. **ชุดข้อมูล** → เลือก Dataset ID ที่ประกาศ. หน้านี้แสดงจำนวนตาราง/แถว และป้ายเตือนว่าข้อมูลแปลงแล้วแต่ไม่ใช่ข้อมูลนิรนาม
2. **สำรวจข้อมูล** → เลือกตาราง ดูฟิลด์ ตัวอย่างข้อมูล การแบ่งหน้า และผลตรวจรับทางเทคนิค. ความหมายของตาราง/ฟิลด์ดูใน [ดิกฉบับอบรม](../../docs/data-dictionary/mem-loan-1.9.md)
3. **ตัวอย่างเทคนิค: ตรวจค่าว่างในฟิลด์** → เลือกตารางและฟิลด์ แล้วรัน. โมดูลนี้เป็นตัวอย่างทางเทคนิค ไม่ใช่เกณฑ์สอบบัญชี
4. ดาวน์โหลด CSV และ XLSX จากหน้าผลตรวจ แล้วเปิดใน Excel บนเครื่องนี้ (ห้ามส่งไฟล์ต่อ)
5. **สถานะโมดูล** (`/modules`) → ดูโมดูลที่โหลดแล้ว/ปิดใช้/ผิดพลาด

หยุดแอปด้วย Ctrl+C. ครั้งถัดไปรันเฉพาะ `scripts\start.bat` ไม่ต้อง setup หรือติดตั้งแพ็กเกจซ้ำ

ถ้าพอร์ต `8080` ถูกใช้อยู่:

```bat
set "CATS_NEXT_PORT=8090"
scripts\start.bat
```

แล้วเปิด `http://127.0.0.1:8090`. ค่าที่ `set` มีผลเฉพาะหน้าต่าง Command Prompt นี้. แอปรับการเชื่อมต่อจากเครื่องนี้เท่านั้น (`127.0.0.1`)

## 4. Dataset สังเคราะห์ (tests และกรณีสำรอง)

```bat
.venv\Scripts\python.exe -m scripts.create_synthetic_dataset
```

คำสั่งนี้สร้างข้อมูลปลอมขึ้นใหม่ทั้งหมด แล้วนำเข้าด้วย importer ของโปรเจกต์และตรวจทางเทคนิคให้ทันที:
- ตาราง `SYN_MEMBER`, `SYN_LOAN`, `SYN_PAYMNT` ที่มีความสัมพันธ์กัน และมีค่าว่างบางแถวให้ลองโมดูลตัวอย่าง
- ผลอยู่ที่ `local_data\datasets\synthetic_demo\`. ข้อความสุดท้ายต้องเป็น `ผลตรวจทางเทคนิค: passed`

**ใช้เมื่อ:**
- ยังไม่ได้รับแพ็กเกจหรือแพ็กเกจไม่ผ่านการตรวจ
- ต้องการภาพหน้าจอหรือค่าที่ส่งให้ AI ได้
- เขียน fixture ของ tests (tests ใน repo สร้างข้อมูลสังเคราะห์เองโดยไม่ต้องรันคำสั่งนี้)

**ข้อจำกัด:**
- ตารางและฟิลด์ขึ้นต้นด้วย `SYN_` และเป็นโครงสร้างสาธิตเท่านั้น **ไม่ใช่โครงสร้างหรือความหมายของ Mem + Loan 1.9**
- สร้างชุดเพิ่มด้วย ID ใหม่ได้ เช่น `--dataset-id synthetic_big --members 2000` (ID เดิมจะไม่ถูกเขียนทับ)

## 5. macOS/Linux (สำหรับผู้พัฒนา)

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

ตรวจ SHA-256 ด้วย `shasum -a 256 <path>/<DATASET_ID>.zip` แล้วรับแพ็กเกจที่ `http://127.0.0.1:8080/datasets`. วิธีสำรอง:

```sh
.venv/bin/python -m scripts.dataset_package install \
  --package <path>/<DATASET_ID>.zip --sha256 <SHA-256>
```

## 6. ขั้นต่อไป

- พัฒนาโมดูล: [Module Development](../../docs/module-development.md) และ [ส่วนกลางที่ใช้ร่วมกัน](shared-modules.md)
- ทดสอบและบันทึกผล: [คู่มือทดสอบ](testing.md) และ [Acceptance ฉบับอบรม](acceptance.md)
- ความหมายของผลตรวจรับทางเทคนิค: [Import Validation](../../docs/import-validation.md). `passed` ยืนยันเฉพาะโครงสร้าง hash และจำนวนแถว ไม่ใช่ยอดบัญชี
- ส่งงาน: branch/PR ตาม [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) §7 และ §5 (งานดิก)

## ปัญหาที่พบบ่อย

- **ไม่มี Dataset ให้เลือก:** ยังไม่ได้ติดตั้งแพ็กเกจ (ข้อ 2) หรือรันแอปจากโฟลเดอร์อื่น. ตรวจว่ามี `local_data\datasets\<DATASET_ID>\metadata.json`
- **ติดตั้งแพ็กเกจไม่ได้:** อ่านข้อความจาก `scripts.dataset_package` แล้วดู [รับและตรวจแพ็กเกจ](dataset-package.md) ข้อ 4. ห้ามแตก zip เองเพื่อเลี่ยงการตรวจ
- **ไม่มีเมนูโมดูล:** ตรวจ `enabled` และ ID/route ว่าไม่ซ้ำ แล้วดูสาเหตุที่หน้า **สถานะโมดูล**. restart แอปหลังเพิ่มโมดูล
- **ติดตั้งไม่ได้:** บันทึก Python version, คำสั่ง และ error แล้วเปิด issue ใน repo อบรม (ไม่แนบข้อมูลหรือไฟล์ใน `local_data\`)
