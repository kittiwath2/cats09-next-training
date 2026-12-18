# 09 วิเคราะห์รายการเคลื่อนไหว ยอดคงเหลือ และกระดาษทำการเงินกู้

- **Module ID:** `loan-movement-workpaper` · **เวอร์ชัน:** 0.2.0
- **หมวด:** `loan` (เงินให้กู้) · **Route:** `/audit/loan/movement-workpaper`
- **สถานะ:** 09.1 เป็นรายงานตามความสัมพันธ์ที่ผู้ใช้ยืนยัน; 09.2–09.4 รอยืนยัน

## เมนูย่อย

เมนูหลัก **เครื่องมือตรวจสอบ** แสดงเฉพาะหัวข้อ 09; เมนูย่อยอยู่ในหน้าโมดูล (ไม่แก้ `templates/base.html`)

| เลข | หัวข้อ | Route | สถานะกฎ |
|---|---|---|---|
| 09.1 | ตรวจสอบรายการเคลื่อนไหวรายตัว | `/audit/loan/movement-workpaper/movement` | รอยืนยัน |
| 09.2 | เปรียบเทียบยอดยกมา | `/audit/loan/movement-workpaper/opening-balance` | รอยืนยัน |
| 09.3 | สรุปกระดาษทำการเงินกู้ | `/audit/loan/movement-workpaper/workpaper` | รอยืนยัน |
| 09.4 | ตรวจสอบการปิดสัญญากู้ใหม่ | `/audit/loan/movement-workpaper/contract-closing` | รอยืนยัน |

รายการเมนูย่อยกำหนดที่ `SUBCHECKS` ใน `audit_logic.py`

## 09.1 รายงานรายการเคลื่อนไหวเงินกู้

ใช้ `t_contract_d` เป็นรายการเคลื่อนไหวหลัก กรอง `ISSTATUS = 'Y'` และ
`TRANDATE` ตามช่วงวันที่ที่ผู้ใช้ระบุ (`DDMMYYYY` ถูกแปลงเป็น `YYYYMMDD`
เฉพาะในการเปรียบเทียบ) พร้อมกรองเลขสัญญาหรือรหัสสมาชิกได้

ความสัมพันธ์: `t_contract_d` → `t_contract` → `m_loan` / `member` / `Prename`.
รายการที่ `TRANTYPE <> 'TRN'` left join `T_recpay` ด้วย
`t_contract_d.REFERID = T_recpay.RECPAYID` เพื่อแสดงหมายเหตุใบเสร็จ.

### หลักฐานและข้อจำกัด

- ความสัมพันธ์ `REFERID` กับ `RECPAYID` และความหมาย `TRANTYPE` รอยืนยันจากผู้สอบบัญชี
- ไม่ join `t_recpay_d` หรือ `t_rec_rev` ใน 09.1 เพราะยังไม่มี key ระดับรายการที่ยืนยัน
- หากไม่มีรายการในช่วงวันที่ที่ระบุ จะคืน `insufficient_data`

### วิธีทดสอบ

```bat
.venv\Scripts\python.exe -m pytest -q audit_modules\loan\loan_movement_workpaper
```

ชุดทดสอบสร้าง SQLite ชั่วคราวด้วยข้อมูลสังเคราะห์เท่านั้น ครอบคลุมการกรองงวด,
ความสัมพันธ์สัญญา/สมาชิก และใบเสร็จอ้างอิง

## วัตถุประสงค์

วิเคราะห์รายการเคลื่อนไหวและยอดคงเหลือของเงินให้กู้ แล้วจัดทำกระดาษทำการ รายละเอียดวัตถุประสงค์และขอบเขต: **รอยืนยัน** จากผู้สอบบัญชี

## ระบบบัญชี/เวอร์ชันที่รองรับ

- `mem-loan-1.9`
- `synthetic-demo` (ใช้ทดสอบเท่านั้น)

## ตาราง/ฟิลด์และแหล่งยืนยัน

| ตาราง | ฟิลด์ | ความหมาย | แหล่งยืนยัน |
|---|---|---|---|
| `t_contract_d` | `CONTRACTID`, `MEMBERID`, `TRANYMD`, ยอดและสถานะ | รายการเคลื่อนไหวหลัก | โจทย์ผู้ใช้ + Data Dictionary |
| `t_contract` | `CONTRACTID`, `LOANID` | หัวสัญญา | Data Dictionary |
| `T_recpay` | `RECPAYID`, `NOTE` | หมายเหตุเอกสารอ้างอิง | โจทย์ผู้ใช้ + Data Dictionary |

ห้ามเดาชื่อตาราง/ฟิลด์: ให้ผู้สอบบัญชียืนยันโดยอ้างอิง Data Dictionary (`docs/data-dictionary/`) ก่อน

## กฎและ expected result

- 09.1 เกณฑ์ตรวจรายการเคลื่อนไหวรายตัว: **รอยืนยัน**
- 09.2 เกณฑ์เปรียบเทียบยอดยกมา (เทียบกับแหล่งใด งวดใด): **รอยืนยัน**
- 09.3 รูปแบบและยอดในกระดาษทำการเงินกู้: **รอยืนยัน**
- 09.4 นิยาม "ปิดสัญญากู้ใหม่" และเกณฑ์ตรวจ: **รอยืนยัน**
- เมื่อหลักฐานไม่พอ ต้องแสดง `insufficient_data` ไม่ตีความว่าไม่พบข้อผิดปกติ

## วิธีทดสอบ

```bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
```

Tests ใช้ข้อมูลสังเคราะห์เท่านั้น (`tests/test_logic.py`)

## ผลลัพธ์และรายการอ้างอิง

ยังไม่มี โมดูลยังไม่ query ข้อมูล เมื่อกฎยืนยันแล้วต้องแสดง objective, rule, scope, counts, limitations และ source row identifier

## ข้อจำกัด

- กฎ ตาราง และฟิลด์ทั้งหมดยังรอยืนยัน
- ยังไม่มีการส่งออก (export)

## ผู้รับผิดชอบ

รอยืนยัน (ทีม/ผู้สอบบัญชีผู้ยืนยันกฎ)

## 09.2 — เปรียบเทียบยอดยกมา

หน้าจอนี้ดึง `BALANCEAMT` ล่าสุดต่อสัญญาจาก `T_CONTRACT_D` ที่ `ISSTATUS = 'Y'` และ `YEARID` ไม่เกินปีก่อนที่ผู้ใช้ระบุ โดยเรียง `TRANYMD DESC, LINEID DESC` แล้วรวมตาม `M_LOAN.LOANID` และ `M_LOAN.LOANNAME`.

- เลือกกรองผลเปรียบเทียบตามสถานะที่ระบบคำนวณได้ (`ถูกต้อง`, `ไม่พบในงวดปัจจุบัน`, `โผล่ในงวดปัจจุบัน`, หรือ `ยอดไม่ตรง`) ได้; ตัวกรองมีผลต่อรายการและตัวเลขสรุปที่แสดงเท่านั้น
- ส่งออกตารางที่กำลังแสดงเป็น Excel ได้ โดยส่งผ่านปีบัญชีและสถานะตัวกรองเดียวกับหน้าเว็บ; ไฟล์ถูกสร้างในหน่วยความจำและไม่เขียนกลับ Dataset หรือฐานข้อมูลต้นทาง

- ยอดยกมาในระบบใช้ `BALANCEAMT` เท่านั้นตาม schema ที่ยืนยันแล้ว; หน้านี้ไม่อนุมานฟิลด์ดอกเบี้ยหรือค่าธรรมเนียม.
- ผู้ใช้กรอกยอดยกไปจากเอกสารในเบราว์เซอร์เพื่อเปรียบเทียบแบบทันที และกดบันทึกเพื่อเก็บไว้ใน browser storage ของเครื่องนั้น; ค่าเหล่านี้ไม่ถูกบันทึกลง Dataset หรือฐานข้อมูลต้นทาง.
- ผลเป็น `insufficient_data` หากไม่มีปีบัญชีก่อน, ตาราง/ฟิลด์ที่ต้องใช้ไม่ครบ หรือไม่พบรายการเข้าเงื่อนไข.
- ข้อจำกัด: ความหมายของ `YEARID` และรูปแบบ `TRANYMD` ยังรอยืนยันจากผู้สอบบัญชี.

## 09.3 — Summary of member loans at fiscal year-end

The report uses the reporting period stored from the 09 main menu (`start_date`, `end_date`, and `year_id`). It groups active contracts by `M_LOAN.LOANTYPE` and `M_LOAN.LOANNAME`, and emits a final **total** row.

- Debtor members/contracts are counted only where active `T_CONTRACT.BALANCEAMT > 0`.
- Principal is split from `T_CONTRACT_DUE.BALANCEDUE` by `DUEYMD`: due on/before the fiscal year-end, due within the following year, and long term.
- Interest is aged from the installment `DUEYMD`, not by treating an interest balance field as an age.
- Fees use `T_CONTRACT.FEEDUE + FEEOVERDUE`.
- Annual principal due uses `T_CONTRACT_DUE.DUEAMT` in the selected period.
- Principal payments use active `T_CONTRACT_D` entries with `TRANTYPE IN ('PAL', 'S2L')` and the selected `YEARID`; scheduled versus early payment is calculated at contract level by comparing paid amount with annual principal due.

Limitations pending auditor confirmation: the payment meaning of `PAL` and `S2L`, and the stored date format of `DUEYMD`. Missing tables or fields result in `insufficient_data`.

## 09.4 — ตรวจสอบการปิดสัญญากู้ใหม่ (เข้าข่ายแปลงหนี้)

ใช้ `MIN(TRANYMD)` เป็นวันเปิดสัญญาใหม่ที่ `ISDEDUCT = 'Y'` ในช่วงวันที่เลือก และจับคู่กับสัญญาอื่นของสมาชิกคนเดียวกันจาก `MAX(TRANYMD)` ภายในระยะวันยอมรับได้. วันที่ พ.ศ. และ ค.ศ. ถูกแปลงเป็น ค.ศ. ก่อนเปรียบเทียบ. ไม่ใช้ `CONTRACTDATE` หรือ `ISOLD`.

- ปกติเมื่อปิดและเปิดวันเดียวกัน, สัญญาเก่า `ISSTATUS = 'C'`, และยอดหัวสัญญา/งวดค้างเป็นศูนย์
- ปิด-เปิดข้ามวันเป็นรายการเฝ้าระวัง; สัญญาเก่ายังไม่ปิดหรือมียอดค้างเป็นข้อยกเว้น
- แสดง flag เมื่อ `T_GUA` ที่ยัง active ค้างอยู่ และแสดง `insufficient_data` หากไม่มีข้อมูลหรือ schema ที่ต้องใช้
- ส่งออก Excel สองชีต (`Summary`, `Detail`) และ PDF A4 แนวนอนจากรายการตามตัวกรอง. SQL Server reference query อยู่ที่ `sql/09_4_refinance_check.sql`.
