# เริ่มต้นใช้งาน (ฉบับอบรม)

คู่มือนี้พาตั้งแต่ติดตั้งจนเปิดแอปกับ **Dataset สังเคราะห์** ที่สร้างในเครื่องของตนเอง ไม่ต้องใช้ข้อมูลจริงหรือไฟล์ DBF/FPT ใด ๆ. ทุกคำสั่งรันจากโฟลเดอร์ root ของ repo อบรม

## 1. ติดตั้งบน Windows

1. ติดตั้ง Python 3.12–3.14 และ Git ตามนโยบายเครื่อง
2. Clone repo อบรมและสร้าง branch ของทีมจาก tag ที่ประกาศ ตาม [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) §7.1
3. เปิด Command Prompt ในโฟลเดอร์ repo แล้วรัน:

```bat
scripts\setup.bat
scripts\check-environment.bat
```

`setup.bat` สร้าง `.venv` ในโฟลเดอร์ repo และติดตั้ง dependencies โดยไม่แก้ System PATH; `check-environment.bat` แสดงเวอร์ชันและจำนวนโมดูลที่โหลด

## 2. สร้าง Dataset สังเคราะห์

```bat
.venv\Scripts\python.exe -m scripts.create_synthetic_dataset
```

คำสั่งนี้สร้างข้อมูลปลอมขึ้นใหม่ทั้งหมด (ตาราง `SYN_MEMBER`, `SYN_LOAN`, `SYN_PAYMNT` ที่มีความสัมพันธ์กัน, มีค่าว่างบางแถวให้ลองโมดูลตัวอย่าง) แล้วนำเข้าด้วย importer ของโปรเจกต์และตรวจทางเทคนิคให้ทันที. ผลอยู่ที่ `local_data\datasets\synthetic_demo\` ซึ่ง Git ไม่ track. ข้อความสุดท้ายต้องเป็น `ผลตรวจทางเทคนิค: passed`

- ตารางและฟิลด์ขึ้นต้นด้วย `SYN_` และเป็นโครงสร้างสาธิตเท่านั้น **ไม่ใช่โครงสร้างหรือความหมายของ Mem + Loan 1.9**
- ทุกคนที่ใช้ค่าเริ่มต้นจะได้ข้อมูลชุดเดียวกัน จึงเทียบผลระหว่างทีมได้
- สร้างชุดเพิ่มด้วย ID ใหม่: `--dataset-id synthetic_big --members 2000` (ID เดิมจะไม่ถูกเขียนทับ); เปลี่ยนชุดค่าด้วย `--seed`
- ห้าม commit ไฟล์ใน `local_data\`

## 3. เปิดแอปและลองใช้งาน

```bat
scripts\start.bat
```

เปิด `http://127.0.0.1:8080` แล้วทำตามลำดับ:

1. **ชุดข้อมูล** → เลือก `synthetic_demo` (ประเภทข้อมูลแสดงเป็น `synthetic`)
2. **สำรวจข้อมูล** → เปิดตาราง `SYN_LOAN` ดูฟิลด์ ตัวอย่างข้อมูล การแบ่งหน้า และผลตรวจรับทางเทคนิค
3. **ตัวอย่างเทคนิค: ตรวจค่าว่างในฟิลด์** → เลือก `SYN_MEMBER` และ `SYN_GROUP` แล้วรัน ผลต้องมีรายการที่เข้าเงื่อนไข
4. ดาวน์โหลด CSV และ XLSX จากหน้าผลตรวจ แล้วเปิดใน Excel
5. **สถานะโมดูล** (`/modules`) → ดูโมดูลที่โหลดแล้ว/ปิดใช้/ผิดพลาด

หยุดแอปด้วย Ctrl+C. ครั้งถัดไปรันเฉพาะ `scripts\start.bat` (ไม่ต้อง setup หรือสร้าง Dataset ซ้ำ)

ถ้าพอร์ต `8080` ถูกใช้อยู่:

```bat
set "CATS_NEXT_PORT=8090"
scripts\start.bat
```

แล้วเปิด `http://127.0.0.1:8090`; ค่า `set` มีผลเฉพาะหน้าต่าง Command Prompt นี้. แอปรับการเชื่อมต่อจากเครื่องนี้เท่านั้น (`127.0.0.1`)

## 4. macOS/Linux (สำหรับผู้พัฒนา)

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m scripts.create_synthetic_dataset
.venv/bin/python app.py
```

## 5. ขั้นต่อไป

- พัฒนาโมดูล: [Module Development](../../docs/module-development.md) และ [ส่วนกลางที่ใช้ร่วมกัน](shared-modules.md)
- ทดสอบและบันทึกผล: [คู่มือทดสอบ](testing.md) และ [Acceptance ฉบับอบรม](acceptance.md)
- ความหมายของผลตรวจรับทางเทคนิค: [Import Validation](../../docs/import-validation.md) — `passed` ยืนยันเฉพาะโครงสร้าง hash และจำนวนแถว ไม่ใช่ยอดบัญชี
- ส่งงาน: branch/PR ตาม [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) §7 และ §5 (งานดิก)

## ปัญหาที่พบบ่อย

- **ไม่มี Dataset ให้เลือก:** ยังไม่ได้รันคำสั่งข้อ 2 หรือรันจากโฟลเดอร์อื่น; ตรวจว่ามี `local_data\datasets\synthetic_demo\metadata.json`
- **`dataset ID already exists`:** มีชุดนั้นแล้ว ใช้ต่อได้เลย หรือสร้างด้วย `--dataset-id` ใหม่
- **ไม่มีเมนูโมดูล:** ตรวจ `enabled`, ID/route ไม่ซ้ำ และสาเหตุที่หน้า **สถานะโมดูล**; restart แอปหลังเพิ่มโมดูล
- **ติดตั้งไม่ได้:** บันทึก Python version, คำสั่ง และ error แล้วเปิด issue ใน repo อบรม
