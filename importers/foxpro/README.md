# FoxPro importer — Team B

นำเข้า **สำเนา DBF/FPT ที่ได้รับอนุญาตและหยุดเปลี่ยนแปลงแล้ว** เป็น SQLite แยก Dataset. ยังไม่ได้ทดสอบกับไฟล์ Mem + Loan 1.9 จริงของกรม; การผ่าน fixture สังเคราะห์ไม่ได้ยืนยันความเข้ากันได้กับข้อมูลจริง

## วิธีใช้

จาก root โปรเจกต์ หลังติดตั้ง dependencies ใน `.venv`:

```text
.venv\Scripts\python.exe -m importers.foxpro.importer --source C:\path\to\approved-copy --dataset-id demo_01 --name "ชุดฝึกอบรม" --output-root local_data\datasets --encoding cp874
```

บน macOS/Linux เปลี่ยน Python path เป็น `.venv/bin/python`. `--encoding cp874` เป็นค่าเริ่มต้น **เพื่อทดลองเท่านั้น**; ต้องยืนยัน codepage จากไฟล์ที่ได้รับอนุญาต. `--encoding auto` ให้ `dbfread` ใช้ language driver ของ DBF (ถ้าระบุไม่ได้จะ fallback ASCII); การ decode ผิดพลาดจะหยุด import แทนการแทนตัวอักษรเงียบ ๆ

CLI เขียน `local_data/datasets/<id>/audit.sqlite`, `metadata.json`, `import_log.json` เมื่อทุกตารางผ่านเท่านั้น. ID ต้องเป็นตัวพิมพ์เล็ก เริ่มด้วยตัวอักษรและยาว 2–64 ตัว. หาก ID เดิมมีอยู่แล้วจะปฏิเสธ ไม่เขียนทับ. เมื่อผิดพลาดไม่มี Dataset `ready`; มี sanitized failure log ใน `local_data/datasets/import_failures/` โดยไม่เก็บค่าจาก record หรือ path ต้นทาง

สำหรับ DBF/FPT **สังเคราะห์** ให้เพิ่ม `--synthetic` เพื่อบันทึก `source_system=synthetic-demo` และ `data_classification=synthetic`. การนำเข้าปกติบันทึก `data_classification=unverified` จนกว่าจะมีการตรวจรับข้อมูลฝึกอบรมจริง. Output root ต้องอยู่นอกโฟลเดอร์ต้นทาง

## นโยบายข้อมูลและการกระทบยอด

- ไฟล์ `.dbf` ในโฟลเดอร์ชั้นเดียวถูกนำเข้าทั้งหมด; `.fpt`/`.dbt` ที่จำเป็นต้องอยู่คู่ไฟล์ DBF. ไม่แก้ไฟล์ต้นทาง
- นับ record จาก header, active และ deleted flags. Import เฉพาะ active; deleted นับใน log. ตรวจ `header = active + deleted` และ `active = imported` ทุกตาราง รวมทั้งตรวจ SQLite row count และ integrity
- `N`/`F` อ่านเป็น `Decimal`; `Y` currency ใช้ Decimal จาก `dbfread`; เก็บเป็น SQLite `TEXT` เพื่อไม่สูญเสียหลักทศนิยมจาก REAL. โมดูลต้องแปลงเป็น `Decimal` ใน Python สำหรับคำนวณบัญชี ห้ามใช้ SQLite `SUM` บน TEXT เพราะ SQLite จะ coerce เป็น float
- ค่า null คงเป็น `NULL`; วันที่และเวลาเป็น ISO text; logical เป็น 1/0/NULL; memo text เป็น Unicode; binary memo เป็น BLOB. Field `B/O` ที่ต้นทางเป็น binary float ถูกเก็บเป็น round-trip text แต่ยังมีข้อจำกัดความแม่นยำของตัวต้นทางเอง
- ชื่อตาราง/ฟิลด์คงตาม DBF โดย quote SQL identifier; log บันทึก field type, length, decimal count และ SQLite storage type
- Snapshot ID เป็น SHA-256 ของ Dataset ID และ SQLite snapshot. Output สร้างใน temporary directory แล้ว rename เมื่อผ่าน; ตรวจขนาด/mtime ของไฟล์ต้นทางก่อนและหลัง import เพื่อตรวจการเปลี่ยนระหว่างอ่าน

## ข้อจำกัดที่ต้องตรวจต่อกับข้อมูลจริง

1. ยังไม่ยืนยัน schema, codepage, memo และชนิด DBF/FPT ของ Mem + Loan 1.9 จริง; CDX/DBC และความหมายทางธุรกิจไม่ถูกประมวลผล
2. ยังไม่มียอดควบคุมทางบัญชีที่ผู้สอบบัญชียืนยัน; การนับแถวและ SQLite integrity ไม่แทนการกระทบยอดจำนวนเงิน
3. SQLite `rowid` เป็นลำดับ active ที่นำเข้า ไม่ใช่ physical record number ของ DBF; การย้อนหลักฐานระดับ record ต้องยืนยันคีย์ธุรกิจจาก schema จริง
4. ใช้ source copy ที่นิ่งแล้วเท่านั้น; size/mtime check เป็น guard เบื้องต้น ไม่ใช่ lock บนไฟล์ต้นทาง
5. Data Dictionary สำหรับตารางจริงยังรอยืนยัน; ห้ามใช้ fixture สังเคราะห์เป็นข้อกำหนด schema ของกรม

ทดสอบด้วย `python -m pytest -q tests/test_foxpro_importer.py`; tests สร้าง DBF/FPT สังเคราะห์ใน temporary directory ตอนรัน ไม่ commit ไฟล์ข้อมูล
