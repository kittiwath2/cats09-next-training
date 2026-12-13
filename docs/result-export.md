# ส่งออกผลตรวจสอบ (CSV / Excel)

`core/export.py` ส่งออก `AuditResult` พร้อมรายการผลแบบมีโครงสร้างเป็น CSV หรือ Excel (`.xlsx`) ให้โมดูลใดก็ใช้ซ้ำได้ ไฟล์สร้างในหน่วยความจำแล้วส่งเป็น HTTP download **ไม่เขียนลงดิสก์ ไม่เขียน SQLite ต้นทาง และไม่เก็บใน Git**

> สถานะ: ตัวอย่างทางเทคนิค ไฟล์ผลจากโมดูล sample **ไม่ใช่ผลสอบบัญชีที่อนุมัติ** และมีป้าย "ตัวอย่างทางเทคนิค ไม่ใช่เกณฑ์สอบบัญชีที่อนุมัติ" ทั้งบนหน้าจอและในไฟล์

## ใช้ในโมดูล

```python
from core.export import ExportLimits, ResultItems, build_export, download_response

items = ResultItems(
    columns=("source_rowid", "ลักษณะค่า"),   # ชื่อคอลัมน์ที่โมดูลกำหนดเอง
    rows=generator_of_tuples,                 # iterable/generator; อ่านไม่เกิน max_rows + 1 แถว
    total=result.exception_count,             # จำนวนรายการทั้งหมดที่พบ (ใช้บอก "N จาก total")
    description="รายการที่เข้าเงื่อนไข",
)
exported = build_export(result, items, "csv", notice="ป้ายสถานะของโมดูล")  # หรือ "xlsx"
return download_response(exported)
```

- `notice` ค่าเริ่มต้นคือ "ผลตรวจสอบเป็นข้อสังเกตให้ผู้สอบบัญชีพิจารณา ไม่ใช่ข้อสรุปความผิดปกติหรือการทุจริต"; โมดูลตัวอย่างส่งป้ายตัวอย่างทางเทคนิค
- `rows` ควรเป็น generator ที่อ่านจาก `AuditContext` ทีละ chunk (ดู `exception_items()` ใน `audit_modules/sample/audit_logic.py` ซึ่งใช้ keyset pagination ตาม `rowid` ครั้งละ 1,000 แถว)
- ค่าที่รับ: `None`, `bool`, `int` (ถ้ายาวตั้งแต่ 16 หลัก คือ |n| ≥ 10^15 เขียนเป็นข้อความ เพราะ Excel เก็บได้ 15 หลักสำคัญ), `float`, `Decimal` (เขียนเป็นข้อความครบทุกหลัก ไม่แปลงเป็น float), `bytes` (เขียนเป็น `<BLOB n bytes>`), `date`/`datetime` (ISO), อื่น ๆ ใช้ `str()`
- **metadata ไม่ถูกตัดแบบเงียบ**: ค่าใน metadata (objective, rule, scope, notice, parameter, limitation, ชื่อคอลัมน์ ฯลฯ) ที่ยาวเกิน 32,000 ตัวอักษร → `ExportError` ที่ระบุชื่อฟิลด์ (route ของ sample ตอบ 400 พร้อมเหตุผล); ยกเว้น `source_identifiers` ซึ่งเป็นรายการ: แสดงเท่าที่พอดีเซลล์ และบันทึก `source_identifiers_note` "แสดง N จาก M ตัวระบุ"
- ข้อผิดพลาดของ input (format ไม่ใช่ csv/xlsx, ไม่มีคอลัมน์หรือเกิน 100, ชื่อคอลัมน์ว่าง, `total` ติดลบ, แถวจำนวนค่าไม่ตรงคอลัมน์, ไม่ใช่ `AuditResult`) → `ExportError`
- `core/reporting.py` **ไม่เปลี่ยน**; API `AuditResult` เดิมใช้ได้เหมือนเดิม

## เนื้อหาไฟล์

ส่วน **สรุปผล** (CSV: ส่วน `[สรุปผล]`; Excel: ชีต `สรุปผล`) มี: ประกาศ/ป้ายสถานะ, `export_format_version`, `module_id`, `module_version`, `dataset_id`, `snapshot_id`, `run_at (UTC)`, `exported_at (UTC)`, `objective`, `rule`, `scope`, `status`, 4 counts, `parameter: <ชื่อ>` ทีละพารามิเตอร์, `limitation <n>`, `source_identifiers` ตัวอย่าง, `items_description`, `items_total`, `items_exported`, `items_truncated` และเมื่อถูกตัด `items_truncation_note` ("ส่งออก N จาก M รายการ: เหตุผล"); `status_note` เมื่อ `insufficient_data` ("ห้ามตีความว่าไม่พบข้อผิดปกติ")

ส่วน **รายการผล** (CSV: ส่วน `[รายการผล]`; Excel: ชีต `รายการผล` ตรึงแถวหัวตาราง) มีหัวคอลัมน์และรายการ; ถ้าไม่มีรายการเขียน `(ไม่มีรายการ)`

- **CSV**: UTF-8 พร้อม BOM และบรรทัดแบบ CRLF เพื่อให้ Excel บน Windows อ่านภาษาไทยได้เมื่อดับเบิลคลิก; คั่นด้วย comma
- **Excel**: สร้างด้วย `openpyxl==3.1.5` แบบ write-only; เซลล์ข้อความถูกบังคับเป็นชนิด string จึงไม่มีเซลล์สูตร
- **ชื่อไฟล์**: `cats_<module_id>_<dataset_id>_<YYYYMMDDTHHMMSSZ>.<csv|xlsx>` เหลือเฉพาะ `A-Z a-z 0-9 . _ -`
- **HTTP headers**: `Content-Type` (`text/csv; charset=utf-8` หรือ `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`), `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, `X-CATS-Items-Exported`, `X-CATS-Items-Total`

## ป้องกัน formula injection

ใช้กับทุกข้อความทั้ง metadata, หัวคอลัมน์ และรายการ (`neutralize_text()`):

- เติม `'` นำหน้าเมื่อข้อความขึ้นต้นด้วย `= + - @ |` หรือแบบ full-width `＝ ＋ － ＠`, ขึ้นต้นด้วย tab/CR, หรือขึ้นต้นด้วยช่องว่าง/อักขระควบคุม/ช่องว่าง Unicode (เช่น NBSP, ideographic space, BOM) แล้วตามด้วยอักขระดังกล่าว
- ไม่เติมเมื่อเป็นตัวเลขล้วน เช่น `-5.00`, `+12`, `1e5` เพราะไม่ใช่สูตร (จำนวนเงินที่ importer เก็บเป็น TEXT จึงยังอ่านเป็นตัวเลขได้)
- อักขระควบคุมที่ Excel เก็บไม่ได้ (`\x00–\x08`, `\x0b`, `\x0c`, `\x0e–\x1f`) ถูกแทนด้วย `�` หลังตัดสินเรื่องสูตรจากข้อความต้นฉบับแล้ว
- ผลข้างเคียง: ข้อความที่ถูกเติม `'` จะเห็นเครื่องหมาย `'` นำหน้าในไฟล์ (เป็นเจตนา ไม่ใช่ข้อมูลเสีย)

## เพดานและหน่วยความจำ

`ExportLimits` (ค่าเริ่มต้น): `max_rows=10,000` แถวต่อไฟล์, `max_cell_chars=32,000` ตัวอักษรต่อเซลล์ข้อมูล (Excel รับได้ 32,767), `max_total_chars=20,000,000` ตัวอักษรรวมของรายการ

- อ่าน `rows` ไม่เกิน `max_rows + 1` แถว (แถวเกินหนึ่งแถวใช้ตรวจว่ายังมีอีก); ไม่ดึงทั้งตารางเข้าหน่วยความจำ
- เมื่อถูกตัดด้วยจำนวนแถวหรือขนาดรวม ไฟล์ระบุ `items_truncated=yes` และ "ส่งออก N จาก M รายการ"; หน้าโมดูลแสดงล่วงหน้าเมื่อ `exception_count` เกินเพดาน
- เซลล์ข้อมูล**ในรายการผล**ที่ยาวเกินถูกตัดและลงท้าย `…` พร้อมบันทึก `cells_shortened` (metadata ไม่ถูกตัด ดูด้านบน)
- ปรับเพดานแถวของโมดูล sample ได้ด้วย app config `CATS_EXPORT_MAX_ROWS` (ใช้ใน tests)

## โมดูล sample

หลังรันตัวอย่าง (เลือกตาราง/ฟิลด์) หน้าแสดงปุ่ม **ดาวน์โหลด CSV** / **ดาวน์โหลด Excel** ที่เรียก
`GET /audit/sample/completeness/export?table=<ตาราง>&field=<ฟิลด์>&format=csv|xlsx`

- ใช้ Dataset ที่เลือกใน session; ยังไม่เลือก Dataset → 400; ระบบต้นทางของ Dataset ไม่อยู่ใน `supported_sources` → **409** โดย guard กลางของ Module Registry ก่อนเข้าโค้ด export (ไม่มีไฟล์แนบ ดู [คู่มือโมดูล](module-development.md))
- ตรวจ table/field กับ SQLite schema ผ่าน `quote_table`/`quote_field`; ไม่พบ → 400 (ไม่มีไฟล์แนบ)
- รันการตรวจซ้ำบน snapshot เดิมผ่าน `AuditContext` แบบ read-only ไฟล์จึงมี `run_at` ของการดาวน์โหลดนั้นเอง ซึ่งอาจต่างจากเวลาบนหน้าจอ
- ตัวระบุแถวใช้ alias แรกใน `rowid`, `_rowid_`, `oid` ที่**ไม่ชนกับชื่อคอลัมน์** (เทียบแบบไม่สนตัวพิมพ์) เพราะคอลัมน์ชื่อเดียวกันจะบังค่า rowid ภายใน; ถ้าชนครบทั้งสามชื่อหรือเป็นตาราง `WITHOUT ROWID` จะ**ไม่ส่งออกรายการ** (ไฟล์ระบุส่งออก 0 จาก N พร้อมเหตุผล) และหน้าจอไม่แสดงตัวระบุแถว
- รายการผลคือแถวที่เข้าเงื่อนไข: `source_rowid` (ลำดับใน SQLite ไม่ใช่ DBF record number), ตาราง, ฟิลด์ และลักษณะค่า (`NULL`, ข้อความว่าง, มีแต่ช่องว่าง n ตัว) ไม่ส่งออกค่าจากแถวที่ไม่เข้าเงื่อนไข

## ข้อจำกัด

1. ทดสอบด้วยข้อมูลสังเคราะห์บน macOS: อ่านกลับด้วย Python `csv` และ `openpyxl` แล้ว **แต่ยังไม่ได้เปิดใน Microsoft Excel บน Windows จริง** (การแสดงภาษาไทยจาก BOM, การแสดง `'` นำหน้า)
2. **CSV กับตัวเลขยาว**: ไฟล์ CSV เก็บทุกหลักถูกต้อง แต่ Excel แปลงข้อความที่เป็นตัวเลขยาวเกิน 15 หลักในตอนเปิด CSV (เช่น จำนวนเงิน TEXT หรือรหัสยาว) จนเสียหลักท้าย; ใช้ไฟล์ Excel (.xlsx) หรือ Import แบบกำหนดคอลัมน์เป็น Text เมื่อต้องการทุกหลัก
3. การส่งออกรันการตรวจซ้ำทุกครั้งที่ดาวน์โหลด ไม่มีการเก็บผลรันถาวร
4. เพดานหน่วยความจำนับเฉพาะข้อความของรายการ; ไฟล์ Excel ที่สร้างในหน่วยความจำใช้พื้นที่มากกว่าจำนวนตัวอักษรหลายเท่า ยังไม่ได้วัดกับข้อมูลขนาดจริง
5. ยังไม่มีลายเซ็น/checksum ของไฟล์ ผู้ใช้แก้ไฟล์หลังดาวน์โหลดได้

ทดสอบ: `python -m pytest -q tests/test_export.py`
