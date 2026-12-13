# Data Dictionary — Mem + Loan 1.9

> อนุมัติเผยแพร่โดย Integration Lead — privacy review · ตรวจเมื่อ 2026-12-13

ดิกนี้อธิบายโครงสร้าง ไม่ได้อนุมัติให้ใช้ Dataset ใด และไม่ทำให้ชุด pseudonymized เป็นข้อมูลนิรนาม. สถานะ: `verified` = ผู้รับผิดชอบข้อมูลยืนยันพร้อมแหล่งอ้างอิง; `inferred` = มีหลักฐานประกอบ (ดิกหรือผล join) แต่ยังไม่มีผู้ยืนยัน; `unknown` = รอยืนยัน; อย่าใช้ความหมายนี้ตัดสินผลตรวจ

ครอบคลุม 77 ตาราง / 961 ฟิลด์. ไฟล์คู่สำหรับ AI: `mem-loan-1.9.json`

## ความสัมพันธ์

| ลูก | อ้างอิง | Cardinality | คีย์อ้างอิงไม่ซ้ำ | ครอบคลุม | สถานะ | หมายเหตุ |
|---|---|---|---|---|---|---|
| `M_loan_int.GRADEID` | `M_grade.GRADEID` | N:1 | ใช่ | 100% | `inferred` |  |
| `member.GRADEID` | `M_grade.GRADEID` | N:1 | ใช่ | 100% | `inferred` |  |
| `M_loan_int.LOANID` | `m_loan.LOANID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_close_year.LOANID` | `m_loan.LOANID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract.LOANID` | `m_loan.LOANID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_obj.OBJID` | `M_obj.OBJID` | M:N | ไม่ | 100% | `unknown` | คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `authority.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `Buy_retu.MEMBC` | `member.MEMBC` | 1:1 | ใช่ | 50–<95% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `m_depacc.DEPACC` | `member.BANKACCOUN` | M:N | ไม่ | 100% | `unknown` | คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `m_depacc.MEMBERID` | `member.MEMBC` | 1:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `m_income.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 95–<99% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `m_mortg.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `p_member.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 95–<99% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_adj_intfee.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_asset.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_close_year.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_contract.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_d.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_due.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_due_d.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_div.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_divdep.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_gua.GUAMEMBER` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_print_book.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_rec_rev.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `T_recpay.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_recpay_d.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `T_resign.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_s_account.MEMBERID` | `member.MEMBC` | 1:1 | ใช่ | 50–<95% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_share.MEMBERID` | `member.MEMBC` | N:1 | ใช่ | 50–<95% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `member.JOBCODE` | `Occupie.JOBCODE` | N:1 | ใช่ | 100% | `inferred` |  |
| `member.PRECODE` | `Prename.PRECODE` | N:1 | ใช่ | 100% | `inferred` |  |
| `s_usergroup_auth.FUNCTION_C` | `s_app_function.FUNCTION_C` | N:1 | ใช่ | 100% | `inferred` |  |
| `M_div.CREATEBY` | `s_app_user.USER_CODE` | M:N | ไม่ | 100% | `unknown` | คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `M_loan_int.CREATEBY` | `s_app_user.USER_CODE` | M:N | ไม่ | 99–<100% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `s_user_auth.USER_CODE` | `s_app_user.USER_CODE` | M:N | ไม่ | 95–<99% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_contract.CREATEBY` | `s_app_user.USER_CODE` | M:N | ไม่ | 99–<100% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_div.ADJUSTBY` | `s_app_user.USER_CODE` | M:N | ไม่ | 100% | `unknown` | คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `T_resign.CREATEBY` | `s_app_user.USER_CODE` | M:N | ไม่ | 99–<100% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_workdate.CREABY` | `s_app_user.USER_CODE` | M:N | ไม่ | 99–<100% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `s_user_auth.USERGROUP_` | `s_user_group.USERGROUP_` | N:1 | ใช่ | 100% | `inferred` |  |
| `s_usergroup_auth.USERGROUP_` | `s_user_group.USERGROUP_` | N:1 | ใช่ | 50–<95% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `member.UNIT` | `Site.SITECODE` | N:1 | ใช่ | 100% | `inferred` |  |
| `authority.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 100% | `inferred` |  |
| `m_income.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 95–<99% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `p_member.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 95–<99% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_adj_intfee.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_close_year.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_contract_d.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_due.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_contract_due_d.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_his.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_contract_obj.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_gua.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_print_book.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_rec_rev.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `T_recpay.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_recpay_d.CONTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_share.CONTRACTID` | `t_contract.CONTRACTID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_rec_rev.RECPAYID` | `T_recpay.RECPAYID` | M:N | ไม่ | 99–<100% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_recpay_d.RECPAYID` | `T_recpay.RECPAYID` | M:N | ไม่ | 99–<100% | `unknown` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); คีย์ฝั่งอ้างอิงซ้ำบางค่า; ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `t_contract.WORKDATE` | `t_workdate.WORKDATE` | N:1 | ใช่ | 100% | `inferred` |  |
| `constsys.BEGINDATE` | `t_year.BEGINDATE` | 1:1 | ใช่ | 100% | `inferred` |  |
| `constsys.ENDDATE` | `t_year.ENDDATE` | 1:1 | ใช่ | 100% | `inferred` |  |
| `M_div.YEARID` | `t_year.YEARID` | 1:1 | ใช่ | 100% | `inferred` |  |
| `t_close_year.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_d.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_contract_due_d.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_div.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_divdep.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 99–<100% | `inferred` | มีแถวลูกที่ไม่พบคีย์ฝั่งอ้างอิง (orphan); ต้องให้ผู้รับผิดชอบข้อมูลอธิบาย |
| `T_recpay.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_share.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |
| `t_workdate.YEARID` | `t_year.YEARID` | N:1 | ใช่ | 100% | `inferred` |  |

## ตาราง

### `authority`

**ความหมาย:** บุคคลที่เกี่ยวข้องกับสัญญาเงินกู้ มีลำดับต่อสัญญาและรหัสประเภท (เช่น พยาน/ผู้รับมอบอำนาจ — รอยืนยันความหมายรหัส) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: CONTRACTID อ้างอิง t_contract; AUTNO และ AUTTYPE มีไม่กี่ค่า; เลขบัตรว่างทั้งหมด) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 8

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `AUTCARD` | C(13) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `AUTNAMEN` | C(15) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `AUTNAMES` | C(15) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `AUTNO` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `AUTTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `Buy_retu`

**ความหมาย:** ข้อมูลเงินเฉลี่ยคืน (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 6, unknown 2

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACC_YEAR` | C(4) | TEXT | ปีทำการ | `inferred` |  |
| `BUY_RETU` | N(20,4) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBC` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `NAME` | C(56) | TEXT | ชื่อสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SUM_RETU` | N(20,2) | TEXT | ยอดซื้อ | `inferred` |  |
| `SUM_VAT` | N(20,2) | TEXT | ผลรวมภาษี | `inferred` |  |
| `UNIT` | C(3) | TEXT | หน่วย | `inferred` |  |

### `c_docrunning`

**ความหมาย:** ตัวนับเลขที่เอกสารถัดไป แยกตามปีและรหัสโมดูล (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: ชื่อฟิลด์ WORKYEAR/WMODULE/NEXTNBR และ NEXTNBR เป็นจำนวนเต็ม) · มีข้อมูล · ฟิลด์: verified 0, inferred 3, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `NEXTNBR` | I(4) | INTEGER | เลขที่เอกสารถัดไป | `inferred` |  |
| `WMODULE` | C(3) | TEXT | รหัสโมดูล/ประเภทเอกสารที่ใช้ตัวนับ | `inferred` |  |
| `WORKYEAR` | C(4) | TEXT | ปีของตัวนับเลขที่เอกสาร | `inferred` |  |

### `constsys`

**ความหมาย:** ข้อมูลค่าคงที่สหกรณ์ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 23, unknown 9

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(4) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACCYEAR` | C(4) | TEXT | ปีบัญชี | `inferred` |  |
| `APFEE` | N(6,2) | TEXT | อัตราค่าธรรมเนียมแรกเข้า | `inferred` |  |
| `BEGINDATE` | C(8) | TEXT | วันที่เริ่มต้นปีบัญชี | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `BILL_DIS` | N(5,2) | TEXT | ส่วนลดการค้า | `inferred` |  |
| `CO_REG` | C(10) | TEXT | เลขทะเบียน | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `COADDR` | C(55) | TEXT | ที่อยู่ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `COENDYEAR` | C(4) | TEXT | ปีที่ยกยอดข้อมูล | `inferred` |  |
| `CONAME` | C(80) | TEXT | ชื่อสหกรณ์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `COSTDATE` | C(8) | TEXT | วันที่จดทะเบียน | `inferred` | ค่าในชุดอบรมถูกลบ |
| `CRIT_DT` | N(2) | TEXT | รอยืนยัน | `unknown` |  |
| `DESC_END` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `DESCDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `DESCRATE` | B(8) | BLOB | รอยืนยัน | `unknown` |  |
| `ENDDATE` | C(8) | TEXT | วันที่สิ้นสุดปีบัญชี | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FAX` | C(20) | TEXT | โทรสาร | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `HAVE_BARCO` | L(1) | INTEGER | ใช้รหัสแท่งหรือไม่ | `inferred` |  |
| `HAVE_VAT` | C(1) | TEXT | ข้อมูลด้านภาษีมูลค่าเพิ่ม | `inferred` |  |
| `LASTMEM` | C(8) | TEXT | รหัสสมาชิกล่าสุด | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `LOGNAME` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PERIOD` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `PROV` | C(45) | TEXT | รหัสจังหวัด | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SCLOSE_BAS` | L(1) | INTEGER | รอยืนยัน | `unknown` |  |
| `SHARERATE` | B(8) | BLOB | ค่าหุ้นต่อหน่วย | `inferred` |  |
| `SHARETYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `SUBPROV` | C(45) | TEXT | รหัสอำเภอ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TAX_PER` | N(6,2) | TEXT | อัตราภาษีมูลค่าเพิ่ม | `inferred` |  |
| `TAXID` | C(13) | TEXT | เลขประจำตัวผู้เสียภาษี | `inferred` | ชนิด/ความยาวในดิกไม่ตรงกับ DBF header; ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TEL` | C(20) | TEXT | โทรศัพท์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANMEM` | C(8) | TEXT | รหัสสมาชิกยกยอดถึง | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANSDATE` | C(8) | TEXT | วันที่ยกยอดข้อมูล | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `ZIPCODE` | C(5) | TEXT | รหัสไปรษณีย์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `Foxuser`

**ความหมาย:** ไฟล์ทรัพยากรผู้ใช้ของ Visual FoxPro (เก็บค่าหน้าต่าง/การตั้งค่าโปรแกรม) ไม่ใช่ข้อมูลธุรกิจของสหกรณ์ (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: โครงสร้าง TYPE/ID/NAME/READONLY/CKVAL/DATA/UPDATED ตรงรูปแบบ FOXUSER ของ FoxPro และ TYPE มีค่าเดียว) · มีข้อมูล · ฟิลด์: verified 0, inferred 2, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CKVAL` | N(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `DATA` | M(4) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ID` | C(12) | TEXT | ชื่อรายการทรัพยากร/หน้าต่างของ FoxPro | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `NAME` | M(4) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `READONLY` | L(1) | INTEGER | รอยืนยัน | `unknown` |  |
| `TYPE` | C(12) | TEXT | ประเภทรายการทรัพยากรของ FoxPro | `inferred` |  |
| `UPDATED` | D(8) | TEXT | รอยืนยัน | `unknown` | ปีที่เก็บเป็น ค.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |

### `Location`

**ความหมาย:** ข้อมูลจังหวัด/อำเภอ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 3, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `LNAME` | C(30) | TEXT | ชื่อจังหวัด/อำเภอ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PROV` | C(2) | TEXT | รหัสจังหวัด | `inferred` |  |
| `SUBPROV` | C(2) | TEXT | รหัสอำเภอ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `M_avg`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 13

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `A_AMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `A_RATE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `CONFIRMDAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CREATEBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `D_AMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `D_RATE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PROCESSDAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `TOTINT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `TOTSHARE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |

### `m_bank`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `BK_BRANC` | C(30) | TEXT | รอยืนยัน | `unknown` |  |
| `BK_ID` | C(15) | TEXT | รอยืนยัน | `unknown` |  |
| `BK_NAME` | C(30) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `BK_REF` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `BK_STATE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |

### `m_deduct`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 8

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DEDFEE` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `DEDFEEOV` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `DEDINT` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `DEDINTOV` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `FYINT` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `m_depacc`

**ความหมาย:** บัญชีเงินฝาก/บัญชีธนาคารที่ผูกกับสมาชิก หนึ่งแถวต่อสมาชิก (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: MEMBERID ไม่ซ้ำและอ้างอิง member) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 3

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `DEPACC` | C(12) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `M_div`

**ความหมาย:** ข้อมูลอัตราปันผลเฉลี่ยคืน (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 13, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `A_AMT` | B(8,2) | BLOB | เงินเฉลี่ยคืน | `inferred` |  |
| `A_RATE` | B(8,5) | BLOB | อัตราเฉลี่ยคืน | `inferred` |  |
| `CONFIRMDAT` | C(8) | TEXT | วันทียืนยัน | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `D_AMT` | B(8,2) | BLOB | เงินปันผล | `inferred` |  |
| `D_RATE` | B(8,5) | BLOB | อัตราปันผล | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `LINEID` | B(8,5) | BLOB | ลำดับ | `inferred` |  |
| `PROCESSDAT` | C(8) | TEXT | วันที่ประมวลผล | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `TOTINT` | B(8,2) | BLOB | จำนวนดอกเบี้ยทั้งสิ้น | `inferred` |  |
| `TOTSHARE` | B(8,2) | BLOB | จำนวนหุ้นทั้งสิ้น | `inferred` |  |
| `YEARID` | C(4) | TEXT | ประจำปี | `inferred` |  |

### `m_divrates`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `DIVEND` | N(10,2) | TEXT | รอยืนยัน | `unknown` |  |
| `DIVID` | N(2) | TEXT | รอยืนยัน | `unknown` |  |
| `DIVSHARE` | N(10,2) | TEXT | รอยืนยัน | `unknown` |  |
| `DIVSTART` | N(10,2) | TEXT | รอยืนยัน | `unknown` |  |

### `M_fund`

**ความหมาย:** ข้อมูลประเภทแหล่งทุน (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 4, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FUNDID` | C(3) | TEXT | รหัสประเภทแหล่งทุน | `inferred` |  |
| `FUNDNAME` | C(50) | TEXT | ชื่อประเภท | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |

### `M_grade`

**ความหมาย:** ข้อมูลชั้นลูกหนี้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 5, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` |  |
| `GRADEID` | C(3) | TEXT | รหัสชั้นลูกหนี้ | `inferred` |  |
| `GRADENAME` | C(50) | TEXT | ชื่อชั้นลูกหนี้ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |

### `m_income`

**ความหมาย:** รายได้และรายจ่ายของสมาชิกที่ประกอบสัญญาเงินกู้ แยกด้วยรหัสประเภทรายได้/รายจ่าย (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: อ้างอิง t_contract และ member; ฟิลด์ AREA/FORSALE/REL_TOT/EXP_TOT; INCTYPE มีไม่กี่รหัส) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 9

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `AREA` | N(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `EXP_TOT` | N(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FORSALE` | N(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INCDESC` | C(30) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `INCTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REL_TOT` | N(14,2) | TEXT | รอยืนยัน | `unknown` |  |

### `m_intfee_pro`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 4

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `INTTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `LOANID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `PROMOT` | N(7,2) | TEXT | รอยืนยัน | `unknown` |  |

### `M_item`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 8

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `ACCID` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | T(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISDATE` | T(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ITEMID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `ITEMNAME` | C(30) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ITEMTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |

### `m_loan`

**ความหมาย:** ข้อมูลประเภทเงินกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 13, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `EFFECTDATE` | C(8) | TEXT | เริ่มใช้วันที่ | `inferred` |  |
| `GUARATE` | B(8,5) | BLOB | วงเงินค้ำประกัน | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่ปรับปรุง | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `LOANID` | C(3) | TEXT | รหัสเงินกู้ | `inferred` |  |
| `LOANNAME` | C(50) | TEXT | ชื่อเงินกู้ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `LOANTYPE` | C(3) | TEXT | ประเภทเงินกู้ | `inferred` |  |
| `MAXAMT` | B(8,5) | BLOB | วงเงินกู้สูงสุด | `inferred` |  |
| `MAXCONT` | B(8,5) | BLOB | จำนวนสัญญาสูงสุด | `inferred` |  |
| `MAXDUE` | B(8,5) | BLOB | จำนวนงวดสูงสุด | `inferred` |  |
| `MAXGUA` | B(8,5) | BLOB | จำนวนผู้ค้ำสูงสุด | `inferred` |  |

### `m_loan_fee`

**ความหมาย:** ข้อมูลอัตราค่าปรับ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 7, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CREADATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `CREATBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `EFFDATE` | C(8) | TEXT | วันที่มีผลบังคับใช้ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FEEID` | B(8,5) | BLOB | ลำดับที่ | `inferred` |  |
| `FEERATE` | B(8,5) | BLOB | อัตราค่าปรับ | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่ปรับปรุง | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |

### `M_loan_int`

**ความหมาย:** ข้อมูลอัตราดอกเบี้ยเงินกู้ (ตามประเภทเงินกู้) (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 11, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `EFFECTDATE` | C(8) | TEXT | วันที่มีผลบังคับใช้ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FROMAMT` | B(8,5) | BLOB | วงเงินเริ่มต้น | `inferred` |  |
| `GRADEID` | C(3) | TEXT | ชั้นลูกหนี้ | `inferred` |  |
| `INTRATE` | B(8,5) | BLOB | อัตราดอกเบี้ย | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่ปรับปรุง | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `LINEID` | B(8,5) | BLOB | รหัสดอกเบี้ย | `inferred` |  |
| `LOANID` | C(3) | TEXT | รหัสเงินกู้ | `inferred` |  |
| `TOAMT` | B(8,5) | BLOB | วงเงินสิ้นสุด | `inferred` |  |

### `m_mortg`

**ความหมาย:** หลักทรัพย์ (ที่ดิน) ที่ใช้จำนอง/ค้ำประกันของสมาชิก: เอกสารสิทธิ เนื้อที่ ไร่-งาน-วา มูลค่าจำนอง และเจ้าของ (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: MEMBERID อ้างอิง member; ฟิลด์ DEEDNO/DEEDTYPE/AREA_R/AREA_NG/AREA_V/MORTG_TOT/OWNER) · มีข้อมูล · ฟิลด์: verified 0, inferred 6, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `AREA_NG` | N(5) | TEXT | เนื้อที่ (งาน) — รอยืนยัน | `inferred` | ค่าสูงสุดเกินช่วงของหน่วยงาน (ไร่-งาน-วา) |
| `AREA_R` | N(5) | TEXT | เนื้อที่ (ไร่) | `inferred` |  |
| `AREA_V` | N(5) | TEXT | เนื้อที่ (ตารางวา) — รอยืนยัน | `inferred` | ค่าสูงสุดเกินช่วงของหน่วยตารางวา (ไร่-งาน-วา) |
| `AREATYPE` | C(20) | TEXT | รอยืนยัน | `unknown` |  |
| `DEEDNO` | C(10) | TEXT | เลขที่เอกสารสิทธิ์/โฉนด | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DEEDTYPE` | C(20) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MORTG_TOT` | N(14,2) | TEXT | มูลค่า/วงเงินจำนอง | `inferred` |  |
| `OWNER` | C(25) | TEXT | ชื่อเจ้าของหลักทรัพย์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REMARK` | C(20) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |

### `M_obj`

**ความหมาย:** ข้อมูลวัตถุประสงค์การกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 4, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `LOANAMT` | B(8,5) | BLOB | หนี้คงเหลือ | `inferred` |  |
| `OBJID` | I(4) | INTEGER | ลำดับที่ | `inferred` |  |
| `OBJNAME` | C(100) | TEXT | วัตถุประสงค์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `YEARID` | C(4) | TEXT | ปีบัญชี | `inferred` |  |

### `M_period`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `BEGDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ENDDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISCLOSE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PERIODID` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |

### `m_save`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 20

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CREATEBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEACC` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `FEEAMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `FEECHARGE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `FEERATE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `FEESTART` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `INTACC` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `INTCYCLE` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `ISDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LASTSACC` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MINOPEN` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `SAVEACC` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SAVEID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `SAVENAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SAVETYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `TAXACC` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `UNCALINT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |

### `m_save_int`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 16

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BFRATE1` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `BFRATE2` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `CREATEBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `EFFECTDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `FORAGE1` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `FORAGE2` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `FROMAMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `INTRATE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `ISDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `SAVEID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `TAXRATE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `TOAMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |

### `m_sharerate`

**ความหมาย:** อัตรา/มูลค่าหุ้นที่มีผลตั้งแต่วันที่กำหนด (ตารางตั้งค่า) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: ชื่อตาราง/ฟิลด์ EFFECTDATE, SHARERATE, ISSTATUS; ตารางตั้งค่าขนาดเล็ก) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 4

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `EFFECTDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | N(2) | TEXT | รอยืนยัน | `unknown` |  |
| `SHARERATE` | N(9) | TEXT | รอยืนยัน | `unknown` |  |

### `member`

**ความหมาย:** ข้อมูลทะเบียนสมาชิก (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 52, unknown 7

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(8) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ADDRESS` | C(50) | TEXT | ที่อยู่ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `AR_LIMIT` | N(15,2) | TEXT | วงเงินสินเชื่อ | `inferred` |  |
| `AREA` | L(1) | INTEGER | ที่ของตนเอง | `inferred` |  |
| `BANKACCOUN` | C(11) | TEXT | เลขที่บัญชีเงินฝาก ธกส | `inferred` | ชนิด/ความยาวในดิกไม่ตรงกับ DBF header; ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ); ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `BENEFICIAR` | C(30) | TEXT | ผู้รับผลประโยชน์ | `inferred` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ); ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` |  |
| `DESCDATE` | C(8) | TEXT | วันที่เข้าโครงการลดหนี้ | `inferred` |  |
| `EMPID` | C(10) | TEXT | เลขทะเบียน ลูกค้าธกส | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `EXTRADATE` | C(8) | TEXT | มูลค่าหุ้นพิเศษ ณ วันที่ | `inferred` |  |
| `EXTRASHARE` | N(15,2) | TEXT | มูลค่าหุ้นพิเศษ | `inferred` |  |
| `FAX` | C(20) | TEXT | โทรสาร | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `GRADDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `GRADEID` | C(3) | TEXT | ชั้นลูกหนี้ | `inferred` |  |
| `IDCARD` | C(13) | TEXT | เลขที่บัตรประจำตัวประชาชน | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `INTDESC` | C(1) | TEXT | เข้าโครงการลดหนี้ | `inferred` |  |
| `ISSTATUS` | C(3) | TEXT | สถานะสมาชิก | `inferred` |  |
| `JOBCODE` | C(3) | TEXT | อาชีพ | `inferred` |  |
| `LOGNAME` | C(6) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBC` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBDATE` | C(8) | TEXT | วันที่เป็นสมาชิก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `MEMBN` | C(20) | TEXT | ชื่อสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBS` | C(25) | TEXT | นามสกุล | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MOU` | C(50) | TEXT | หมู่ | `inferred` | ค่าในชุดอบรมถูกลบ |
| `NGAN` | N(1) | TEXT | จำนวนที่ดินของตนเอง(ตารางวา) | `inferred` |  |
| `NORMALDATE` | C(8) | TEXT | มูลค่าหุ้นปกติ ณ วันที่ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `NORMALSHAR` | N(15,2) | TEXT | มูลค่าหุ้นปกติ | `inferred` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `OLDMEMBER` | L(1) | INTEGER | สมาชิกเก่ายกยอด | `inferred` |  |
| `OTHER` | C(30) | TEXT | คำอธิบายการถือครองที่ดินอื่นๆ | `inferred` | ค่าในชุดอบรมถูกลบ |
| `PRECODE` | C(2) | TEXT | คำนำหน้า | `inferred` |  |
| `PROV` | C(2) | TEXT | จังหวัด | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `R_AREA` | L(1) | INTEGER | ถือครองที่ดินเช่า | `inferred` |  |
| `R_NGAN` | N(1) | TEXT | จำนวนที่ดินเช่า(งาน) | `inferred` |  |
| `R_RAI` | N(3) | TEXT | จำนวนที่ดินเช่า(ไร่) | `inferred` |  |
| `R_VAR` | N(3) | TEXT | จำนวนที่ดินเช่า(ตร.วา) | `inferred` |  |
| `RAI` | N(3) | TEXT | จำนวนที่ดินของตนเอง(ไร่) | `inferred` |  |
| `RECPTFILG` | L(1) | INTEGER | การลาออก | `inferred` |  |
| `RESIGN_DAT` | C(8) | TEXT | วันที่ลาออก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `RESIGN_FLG` | L(1) | INTEGER | สถานการณ์ลาออก | `inferred` |  |
| `SALARY` | N(6,2) | TEXT | รายได้ | `inferred` |  |
| `SEND_DATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `SENDSHARE` | L(1) | INTEGER | รอยืนยัน | `unknown` |  |
| `SEX` | C(1) | TEXT | เพศ | `inferred` |  |
| `SHAREPMON` | N(8,2) | TEXT | รอยืนยัน | `unknown` |  |
| `SPCSAL` | N(6) | TEXT | รายได้พิเศษ | `inferred` |  |
| `STATMEM` | N(1) | TEXT | ประเภทสมาชิก | `inferred` |  |
| `STATSMARRY` | C(1) | TEXT | สถานะสมรส | `inferred` |  |
| `STREET` | C(15) | TEXT | ถนน | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SUBPROV` | C(2) | TEXT | อำเภอ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TEL` | C(20) | TEXT | โทรศัพท์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TGSID` | C(13) | TEXT | ทะเบียน ธกส. | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TOTHER` | L(1) | INTEGER | ถือครองที่ดินอื่น ๆ | `inferred` |  |
| `TRANDSDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TUMBOL` | C(30) | TEXT | ตำบล | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `UNIT` | C(4) | TEXT | กลุ่ม | `inferred` |  |
| `VAR` | N(3) | TEXT | จำนวนที่ดินขอตนเอง(งาน) | `inferred` |  |
| `YR` | C(1) | TEXT | เป็นสมาชิกใหม่หรือเก่า | `inferred` |  |
| `ZIPCODE` | C(5) | TEXT | รหัสไปรษณีย์ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `Occupie`

**ความหมาย:** ข้อมูลอาชีพ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 2, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `JOBCODE` | C(3) | TEXT | รหัสอาชีพ | `inferred` |  |
| `JOBNAME` | C(50) | TEXT | ชื่ออาชีพ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `p_member`

**ความหมาย:** รายการผลผลิต/โครงการของสมาชิกที่ประกอบสัญญา มีลำดับต่อสัญญา พร้อมพื้นที่และยอดรวม (ความหมายของ PRO รอยืนยัน) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: อ้างอิง t_contract และ member; PRONO เป็นลำดับเล็ก ๆ ต่อสัญญา; ฟิลด์ PROAREA/PROTOTAL) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 7

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PROAREA` | N(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `PRONAME` | C(30) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PRONO` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `PROTOTAL` | N(14,2) | TEXT | รอยืนยัน | `unknown` |  |

### `pbcattbl`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 26

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `PBD_FCHR` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBD_FFCE` | C(18) | TEXT | รอยืนยัน | `unknown` |  |
| `PBD_FHGT` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBD_FITL` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PBD_FPTC` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBD_FUNL` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PBD_FWGT` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBH_FCHR` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBH_FFCE` | C(18) | TEXT | รอยืนยัน | `unknown` |  |
| `PBH_FHGT` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBH_FITL` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PBH_FPTC` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBH_FUNL` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PBH_FWGT` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBL_FCHR` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBL_FFCE` | C(18) | TEXT | รอยืนยัน | `unknown` |  |
| `PBL_FHGT` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBL_FITL` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PBL_FPTC` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBL_FUNL` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PBL_FWGT` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBT_CMNT` | C(254) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `PBT_OWNR` | C(129) | TEXT | รอยืนยัน | `unknown` |  |
| `PBT_TID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PBT_TNAM` | C(129) | TEXT | รอยืนยัน | `unknown` |  |

### `Prename`

**ความหมาย:** ข้อมูลคำนำหน้า (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 2, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `MEMBP` | C(10) | TEXT | คำนำหน้า | `inferred` |  |
| `PRECODE` | C(2) | TEXT | รหัสคำนำหน้า | `inferred` |  |

### `s_app`

**ความหมาย:** ทะเบียนแอปพลิเคชันของระบบสิทธิ์ผู้ใช้ (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: ชื่อฟิลด์ APP_NAME/APP_MENU/APP_CODE และ APP_CODE เดียวกับ s_app_function/s_usergroup_auth) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 19

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACCESSIBLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ACTIVE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_CODE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_MENU` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_NAME` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `APPROVING` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `CODE_FROM` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `DEPENDENT_` | C(12) | TEXT | รอยืนยัน | `unknown` |  |
| `FUNCTION_C` | C(20) | TEXT | รอยืนยัน | `unknown` |  |
| `GROUP_NO` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `LEN_FROM` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LEN_TO` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LEVEL_NO` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `MENU_TYPE` | C(9) | TEXT | รอยืนยัน | `unknown` |  |
| `PRINTABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `SEQ` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `SORTING` | C(7) | TEXT | รอยืนยัน | `unknown` |  |
| `UPDATABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |

### `s_app_function`

**ความหมาย:** รายการเมนู/ฟังก์ชันของโปรแกรม (รหัส ชื่อ กลุ่ม ระดับ ลำดับ) ใช้กำหนดสิทธิ์ (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: FUNCTION_C ไม่ซ้ำและถูกอ้างอิงจาก s_usergroup_auth; ชื่อเป็นชื่อเมนูของระบบ) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 16

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACCESSIBLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ACTIVE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_CODE` | C(20) | TEXT | รอยืนยัน | `unknown` |  |
| `APPROVING` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `DEPENDENT_` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `FUNCTION_C` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `FUNCTION_M` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `FUNCTION_N` | C(100) | TEXT | รอยืนยัน | `unknown` |  |
| `GROUP_NO` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LEVEL_NO` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `MENU_TYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PRINTABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `SEQ` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `SORTING` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `UPDATABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |

### `s_app_group`

**ความหมาย:** กลุ่มเมนูหลักของโปรแกรม เช่น ระบบสมาชิกและหุ้น ระบบเงินกู้ ระบบการเงิน (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: APP_GROUP_ มีไม่กี่ค่าและชื่อกลุ่มเป็นชื่อระบบย่อยของโปรแกรม) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 7

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `APP_CODE` | C(20) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_GROUP2` | C(20) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_GROUP3` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_GROUP4` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_GROUP5` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `APP_GROUP_` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |

### `s_app_user`

**ความหมาย:** ผู้ใช้งานโปรแกรม (รหัสผู้ใช้ รหัสเข้าระบบ รหัสผ่าน ชื่อ สถานะ) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: ฟิลด์ USER_CODE/USER_ID/USER_PWD/USER_NAME/ACTIVE) · มีข้อมูล · ฟิลด์: verified 0, inferred 1, unknown 16

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACTIVE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ACTIVE_DAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `BRANCH_COD` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `COMPANY_CO` | C(5) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DIVISION_C` | C(15) | TEXT | รอยืนยัน | `unknown` |  |
| `EXPIRE_DAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `LAST_UPDAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `PASSWORD_C` | C(4) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USER_CODE` | C(20) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USER_EXPIR` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `USER_ID` | C(20) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USER_NAME` | C(20) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USER_PREFI` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `USER_PWD` | C(20) | TEXT | รหัสผ่านผู้ใช้ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USER_SURNA` | C(40) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USER_TYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |

### `s_user_auth`

**ความหมาย:** การกำหนดผู้ใช้เข้ากลุ่มผู้ใช้ พร้อมสถานะใช้งาน (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: USERGROUP_ อ้างอิง s_user_group; USER_CODE อ้างอิง s_app_user; USABLE เป็นธงสองค่า) · มีข้อมูล · ฟิลด์: verified 0, inferred 1, unknown 2

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `USABLE` | C(1) | TEXT | ธงสถานะการใช้งานของผู้ใช้ในกลุ่ม | `inferred` |  |
| `USER_CODE` | C(20) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `USERGROUP_` | C(20) | TEXT | รอยืนยัน | `unknown` |  |

### `s_user_group`

**ความหมาย:** กลุ่มผู้ใช้/บทบาทงาน (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: USERGROUP_ ไม่ซ้ำและถูกอ้างอิงจาก s_user_auth; USERGROUP2 เป็นชื่อบทบาท) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 9

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACTIVE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ACTIVE_DAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `EXPIRE_DAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `GROUP_EXPI` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `GROUP_TYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LAST_UPDAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `USERGROUP2` | C(50) | TEXT | รอยืนยัน | `unknown` |  |
| `USERGROUP_` | C(20) | TEXT | รอยืนยัน | `unknown` |  |

### `s_usergroup_auth`

**ความหมาย:** สิทธิ์ของกลุ่มผู้ใช้ต่อแต่ละเมนู/ฟังก์ชัน (เข้าถึง เพิ่ม แก้ไข ลบ อนุมัติ พิมพ์) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: FUNCTION_C อ้างอิง s_app_function; ฟิลด์ธงสิทธิ์ ACCESSIBLE/INSERTABLE/UPDATABLE/DELIBLE/APPROVING/PRINTABLE) · มีข้อมูล · ฟิลด์: verified 0, inferred 1, unknown 8

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `ACCESSIBLE` | C(1) | TEXT | ธงสิทธิ์เข้าถึงเมนู | `inferred` |  |
| `APP_CODE` | C(20) | TEXT | รอยืนยัน | `unknown` |  |
| `APPROVING` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `DELIBLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `FUNCTION_C` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `INSERTABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `PRINTABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `UPDATABLE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `USERGROUP_` | C(20) | TEXT | รอยืนยัน | `unknown` |  |

### `Sal_retu`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 24

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACC_YEAR` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `AR_CODE` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `COADDR` | C(55) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CONAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `EXC_VAT` | N(13,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEE` | N(5,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FULLNAME` | C(56) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEM_STAT` | L(1) | INTEGER | รอยืนยัน | `unknown` |  |
| `P_TYPECODE` | C(2) | TEXT | รอยืนยัน | `unknown` |  |
| `P_TYPENAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PROJ_NAME` | C(55) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PROJ_NO` | C(2) | TEXT | รอยืนยัน | `unknown` |  |
| `PROV` | C(45) | TEXT | รอยืนยัน | `unknown` |  |
| `SALE_RETU` | N(13,2) | TEXT | รอยืนยัน | `unknown` |  |
| `SEXC_VAT` | N(13,2) | TEXT | รอยืนยัน | `unknown` |  |
| `SITECODE` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `SITENAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SUBPROV` | C(45) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SUMCOST` | N(13,2) | TEXT | รอยืนยัน | `unknown` |  |
| `TAXID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TIME` | T(8) | TEXT | รอยืนยัน | `unknown` |  |
| `TYPE_CODE` | C(2) | TEXT | รอยืนยัน | `unknown` |  |
| `WH_NAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `Site`

**ความหมาย:** ข้อมูลกลุ่มสมาชิก (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 3, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `SITECODE` | C(4) | TEXT | รหัสกลุ่ม | `inferred` |  |
| `SITENAME` | C(50) | TEXT | ชื่อกลุ่ม | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SITESNAME` | C(10) | TEXT | ชื่อย่อ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SITESTATUS` | L(1) | INTEGER | รอยืนยัน | `unknown` |  |

### `t_adj_intfee`

**ความหมาย:** รายการปรับปรุงดอกเบี้ย/ค่าปรับของสัญญาเงินกู้ (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: อ้างอิง t_contract และ member; ฟิลด์ BALANCEAMT/ADJUSTAMT; TRANTYPE มีรหัสกลุ่มดอกเบี้ยและค่าปรับ) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 8

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ADJUSTAMT` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `BALANCEAMT` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MONEYTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `T_adjust`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 10

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ADJUSTDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ADJUSTID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CREATEBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DESCRIPTIO` | C(60) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REFERID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SACCID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `t_adjust_d`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ADJAMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `ADJUSTID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `REXPID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_asset`

**ความหมาย:** ทะเบียนที่ดิน/ทรัพย์สินของสมาชิกตามวันที่ แยกเนื้อที่กลุ่ม A/B/C เป็นไร่-งาน-วาและยอดรวม (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: MEMBERID อ้างอิง member; ชื่อฟิลด์ *_RAI/*_NGAN/*_VA/*_TOTAL; ค่า *_NGAN และ *_VA อยู่ในช่วงหน่วยงานและตารางวา) · มีข้อมูล · ฟิลด์: verified 0, inferred 12, unknown 4

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `A_NGAN` | N(1) | TEXT | เนื้อที่กลุ่ม A (งาน) | `inferred` |  |
| `A_RAI` | N(7) | TEXT | เนื้อที่กลุ่ม A (ไร่) | `inferred` |  |
| `A_TOTAL` | N(10,2) | TEXT | เนื้อที่กลุ่ม A รวม (หน่วยรอยืนยัน) | `inferred` |  |
| `A_VA` | N(2) | TEXT | เนื้อที่กลุ่ม A (ตารางวา) | `inferred` |  |
| `ASSETDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `B_NGAN` | N(1) | TEXT | เนื้อที่กลุ่ม B (งาน) | `inferred` |  |
| `B_RAI` | N(7) | TEXT | เนื้อที่กลุ่ม B (ไร่) | `inferred` |  |
| `B_TOTAL` | N(10,2) | TEXT | เนื้อที่กลุ่ม B รวม (หน่วยรอยืนยัน) | `inferred` |  |
| `B_VA` | N(2) | TEXT | เนื้อที่กลุ่ม B (ตารางวา) | `inferred` |  |
| `C_NGAN` | N(1) | TEXT | เนื้อที่กลุ่ม C (งาน) | `inferred` |  |
| `C_RAI` | N(7) | TEXT | เนื้อที่กลุ่ม C (ไร่) | `inferred` |  |
| `C_TOTAL` | N(10,2) | TEXT | เนื้อที่กลุ่ม C รวม (หน่วยรอยืนยัน) | `inferred` |  |
| `C_VA` | N(2) | TEXT | เนื้อที่กลุ่ม C (ตารางวา) | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `T_avg`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 16

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `A_ADJUST` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `A_AMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `ADJUSTBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ADJUSTDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `D_ADJUST` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `D_AMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `GROUPID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `NETBALANCE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `RECEIVEDAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `REFERID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SHARETRANS` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `TOTINT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |

### `t_bank`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 6

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `BK_ID` | C(15) | TEXT | รอยืนยัน | `unknown` |  |
| `BK_REF` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `BK_STATE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `RECDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `RECPAYID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RECTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_close_year`

**ความหมาย:** ยอดคงค้างของสมาชิก/สัญญา ณ การปิดหรือยกยอดสิ้นปีบัญชี (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: YEARID อ้างอิง t_year; CONTRACTID อ้างอิง t_contract; ฟิลด์ยอดค้าง INTOVERDUE/FEEOVERDUE/BALANCEAMT; รหัสประเภทรายการปิดปีพบใน t_contract_d ด้วย) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 13

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `BALANCEAMT` | N(10,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `FEEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FEEOVERDUE` | N(10,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `INTOVERDUE` | N(10,2) | TEXT | รอยืนยัน | `unknown` |  |
| `LOANID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REF_CONTRA` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REF_LOAN` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |

### `t_contract`

**ความหมาย:** ข้อมูลสัญญาเงินกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 44, unknown 2

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(6) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ALLOWAMT` | F(12,2) | TEXT | จำนวนเงินที่อนุมัติ | `inferred` |  |
| `ALLOWDATE` | C(8) | TEXT | วันที่อนุมัติ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `BALANCEAMT` | F(12,2) | TEXT | หนี้คงเหลือ | `inferred` |  |
| `COMMITTDAT` | C(8) | TEXT | วันที่ | `inferred` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `COMMITTEE` | C(50) | TEXT | คณะกรรมการ | `inferred` | ค่าในชุดอบรมถูกลบ |
| `COMMITTIME` | F(12,2) | TEXT | เวลา | `inferred` |  |
| `COMMITTNO` | F(12,2) | TEXT | ชุดที่ | `inferred` |  |
| `CONTRACTDA` | C(8) | TEXT | วันที่สัญญา | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CONTRACTTY` | C(1) | TEXT | ประเภทสัญญา | `inferred` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `CONTRACTYM` | C(8) | TEXT | วันที่สัญญา | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `DESC2` | F(12,2) | TEXT | ส่วนลดดอกเบี้ย | `inferred` |  |
| `DESCAMT` | F(12,2) | TEXT | ส่วนลดดอกเบี้ยค้าง | `inferred` |  |
| `DESCDATE` | C(8) | TEXT | เมื่อวันที่ | `inferred` |  |
| `FEEDATE` | C(8) | TEXT | วันที่ชำระค่าปรับ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FEEDUE` | F(12,2) | TEXT | ค่าปรับพึงชำระ | `inferred` |  |
| `FEEOVERDUE` | F(12,2) | TEXT | ค่าปรับค้างชำระ | `inferred` |  |
| `FOREDATE` | C(8) | TEXT | วันที่ประมวลดอกเบี้ย | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FOREDESC2` | F(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FOREFEE` | F(12,2) | TEXT | ค่าปรับ ณ วันประมวล | `inferred` |  |
| `FOREINT` | F(12,2) | TEXT | ดอกเบี้ย ณ วันประมวล | `inferred` |  |
| `FORSHARE` | F(12,2) | TEXT | หักค่าหุ้น | `inferred` |  |
| `FUNDID` | C(4) | TEXT | แหล่งเงินทุน | `inferred` |  |
| `GROUPID` | C(4) | TEXT | รหัสกลุ่ม | `inferred` |  |
| `INTDATE` | C(8) | TEXT | วันที่ชำระดอกเบี้ย | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `INTDESC` | C(1) | TEXT | ส่วนลดดอกเบี้ยค้าง | `inferred` |  |
| `INTDUE` | F(12,2) | TEXT | ดอกเบี้ยพึงชำระ | `inferred` |  |
| `INTOVERDUE` | F(12,2) | TEXT | ดอกเบี้ยค้างชำระ | `inferred` |  |
| `INTRATE` | F(12,2) | TEXT | อัตราดอกเบี้ย | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่จ่ายเงินกู้ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `ISDEDUCT` | C(1) | TEXT | หักหนี้เดิม | `inferred` |  |
| `ISOLD` | C(1) | TEXT | ลักษณะสัญญา | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `LOANID` | C(3) | TEXT | ประเภทสัญญา | `inferred` |  |
| `LOANNET` | F(12,2) | TEXT | จำนวนเงินที่จ่ายแล้ว | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PROJECTID` | C(2) | TEXT | รหัสโครงการ | `inferred` |  |
| `RECEIVEDD` | F(12,2) | TEXT | จำนวนเงินที่รับแล้ว | `inferred` |  |
| `REQUESTAMT` | F(12,2) | TEXT | จำนวนเงินที่ขอกู้ | `inferred` |  |
| `REQUESTDAT` | C(8) | TEXT | วันที่ของกู้ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ); มีค่าที่อ่านเป็นวันที่ตามรูปแบบหลักไม่ได้ |
| `REQUESTID` | C(10) | TEXT | เลขที่คำขอ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `STARTINT` | C(8) | TEXT | วันที่เริ่มคิดดอกเบี้ย | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `WORKDATE` | C(8) | TEXT | วันทำการ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |

### `t_contract_d`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · มีข้อมูล · ฟิลด์: verified 0, inferred 20, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BALANCEAMT` | B(8,2) | BLOB | เงินต้นคงเหลือ | `inferred` |  |
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CONTTYPE` | C(3) | TEXT | ประเภทสัญญา | `inferred` |  |
| `DESC2` | B(8,2) | BLOB | ส่วนลดดอกเบี้ย | `inferred` |  |
| `DESCAMT` | B(8,2) | BLOB | ส่วนลดดอกเบี้ยค้าง | `inferred` |  |
| `DUEAMT` | B(8,2) | BLOB | จำนวนเงิน | `inferred` |  |
| `FEEDATE` | C(8) | TEXT | วันที่ชำระค่าปรับ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FEEDUE` | B(8,2) | BLOB | ค่าปรับพึงชำระ | `inferred` |  |
| `FEEOVERDUE` | B(8,2) | BLOB | ค่าปรับค้างชำระ | `inferred` |  |
| `INTDATE` | C(8) | TEXT | วันที่ชำระดอกเบี้ย | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `INTDUE` | B(8,2) | BLOB | ดอกเบี้ยพึงชำระ | `inferred` |  |
| `INTOVERDUE` | B(8,2) | BLOB | ดอกเบี้ยค้างชำระ | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `LINEID` | I(4) | INTEGER | รายการที่ | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REFERID` | C(10) | TEXT | เลขที่อ้างอิง | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANDATE` | C(8) | TEXT | วันที่บันทึกรายการ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | ประเภทรายการ | `inferred` |  |
| `TRANYMD` | C(8) | TEXT | วันที่บันทึกรายการ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); มีค่าที่อ่านเป็นวันที่ตามรูปแบบหลักไม่ได้ |
| `YEARID` | C(4) | TEXT | ปีบัญชี | `inferred` |  |

### `t_contract_due`

**ความหมาย:** ข้อมูลรายการเคลื่อนไหวงวดชำระของสัญญาเงินกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 13, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BALANCEDUE` | B(8,2) | BLOB | เงินประจำงวดคงเหลือ | `inferred` |  |
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DUEAMT` | B(8,2) | BLOB | เงินประจำงวด | `inferred` |  |
| `DUEDATE` | C(8) | TEXT | วันที่ถึงกำหนดชำระ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); มีค่าที่อ่านเป็นวันที่ตามรูปแบบหลักไม่ได้ |
| `DUEID` | I(4) | INTEGER | งวดที่ | `inferred` |  |
| `DUEYMD` | C(8) | TEXT | วันที่ชำระ | `inferred` |  |
| `FEEDATE` | C(8) | TEXT | ค่าปรับถึงวันที่ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FEEDUE` | B(8,2) | BLOB | ค่าปรับประจำปี | `inferred` |  |
| `FEEOVERDUE` | B(8,2) | BLOB | ค่าปรับค้างชำระ | `inferred` |  |
| `INTDUE` | B(8,2) | BLOB | ดอกเบี้ยประจำงวด | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่แก้ไข | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะปัจจุบัน | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |

### `t_contract_due_d`

**ความหมาย:** รายละเอียดการชำระตามงวดของสัญญา (งวดที่ ยอดงวด ยอดคงเหลือ ค่าปรับ) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: CONTRACTID อ้างอิง t_contract; DUEID เป็นเลขงวดเหมือน t_contract_due; YEARID อ้างอิง t_year) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 16

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BALANCEDUE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DUEAMT` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `DUEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `FEEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `FEEDUE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `FEEOVERDUE` | B(8,2) | BLOB | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REFERID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANYMD` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |

### `t_contract_his`

**ความหมาย:** ประวัติยอดของสัญญาตามวันที่: พึงชำระ/รับชำระ/คงเหลือ ของเงินต้น ดอกเบี้ย ค่าปรับ และยอดค้าง (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: CONTRACTID อ้างอิง t_contract; กลุ่มฟิลด์ *DUE/*REC/*BAL ของ AMT/INT/FEE/INTOV/FEEOV) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 19

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `AMTBAL` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `AMTDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `AMTREC` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `FEEBAL` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEOVBAL` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEOVDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEOVREC` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEREC` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTBAL` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTOVBAL` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTOVDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTOVREC` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTREC` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |

### `t_contract_obj`

**ความหมาย:** ข้อมูลวัตถุประสงค์สัญญาเงินกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 3, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OBJAMT` | B(8,2) | BLOB | จำนวนเงิน | `inferred` |  |
| `OBJID` | I(4) | INTEGER | รหัสวัตถุประสงค์ | `inferred` |  |

### `t_contract_profile`

**ความหมาย:** ข้อมูลประวัติการปรับปรุงสัญญาเงินกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 8, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `NEWDATA` | C(100) | TEXT | ข้อมูลใหม่ | `inferred` | ค่าในชุดอบรมถูกลบ |
| `OLDDATA` | C(100) | TEXT | ข้อมูลเดิม | `inferred` | ค่าในชุดอบรมถูกลบ |
| `PROFILEDAT` | C(8) | TEXT | วันที่ปรับปรุง | `inferred` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `PROFILEID` | C(10) | TEXT | เลขที่ปรับปรุง | `inferred` |  |
| `PROFILETYP` | C(3) | TEXT | ประเภทปรับปรุง | `inferred` |  |

### `t_dailyamt`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 13

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `AMOUNT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `AMTTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `BANKID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `BRANCHNAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CHQDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `COOPACC` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ISDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `REFERID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |

### `t_div`

**ความหมาย:** ข้อมูลเงินปันผลเฉลี่ยคืน (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 19, unknown 4

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `A_ADJUST` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `A_AMT` | F(14,2) | TEXT | เงินเฉลี่ยคืน | `inferred` |  |
| `A_RATE` | F(14,2) | TEXT | อัตราเฉลี่ยคืนธุรกิจสินเชื่อ | `inferred` |  |
| `ADJUSTBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ADJUSTDATE` | C(8) | TEXT | วันที่ปรับปรุง | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `BUY_ADJ` | F(14,2) | TEXT | ปรับปรุงเฉลี่ยคืนธุรกิจรวบรวมผลิตผล | `inferred` |  |
| `BUY_AMT` | F(14,2) | TEXT | เงินเฉลี่ยคืนธุรกิจรวบรวมผลิตผล | `inferred` |  |
| `D_ADJUST` | F(14,2) | TEXT | ปรับปรุงปันผล | `inferred` |  |
| `D_AMT` | F(14,2) | TEXT | เงินปันผล | `inferred` |  |
| `D_RATE` | F(14,2) | TEXT | อัตราปันผล | `inferred` |  |
| `GROUPID` | C(4) | TEXT | รหัสกลุ่ม | `inferred` |  |
| `ISSTATUS` | C(3) | TEXT | สถานะ | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MONEYTYPE` | C(1) | TEXT | ประเภทเงิน | `inferred` |  |
| `NETBALANCE` | F(14,2) | TEXT | คงเหลือสุทธิ | `inferred` |  |
| `RECEIVEDAT` | C(8) | TEXT | วันที่รับเงิน | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `REFERID` | C(10) | TEXT | เลขที่อ้างอิง | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SALE_ADJ` | F(14,2) | TEXT | ปรับปรุงเฉลี่ยคืนธุรกิจจัดหาสินค้า | `inferred` |  |
| `SALE_AMT` | F(14,2) | TEXT | เงินเฉลี่ยคืนธุรกิจจัดหาสินค้า | `inferred` |  |
| `SHARETRANS` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `TOTSHARE` | C(50) | TEXT | จำนวนหุ้นทั้งสิ้น | `inferred` |  |
| `YEARID` | C(4) | TEXT | ประจำปี | `inferred` |  |

### `t_divdep`

**ความหมาย:** ข้อมูลบันทึกรายการเงินปันผลที่ผ่านระบบการโอน (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 9, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `DEPAMT` | N(10,2) | TEXT | จำนวนเงินที่โอนเป็นเงินรับฝาก | `inferred` |  |
| `FEEOVAMT` | N(10,2) | TEXT | จำนวนเงินที่โอนไปชำระหนี้ (ค่าปรับค้าง) | `inferred` |  |
| `INTOVAMT` | N(10,2) | TEXT | จำนวนเงินที่โอนไปชำระหนี้ (ดอกเบี้ยค้าง) | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะการโอน | `inferred` |  |
| `LOANAMT` | N(10,2) | TEXT | จำนวนเงินที่โอนไปชำระหนี้ (ต้นเงิน) | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RECPDATE` | C(8) | TEXT | วันที่โอน | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `SHAREAMT` | N(10,2) | TEXT | จำนวนเงินที่โอนเป็นค่าหุ้น | `inferred` |  |
| `YEARID` | C(4) | TEXT | ปีบัญชีที่ปันผล | `inferred` |  |

### `t_gua`

**ความหมาย:** ข้อมูลการค้ำประกันเงินกู้ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 12, unknown 0

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `GROUPID` | C(4) | TEXT | รหัสกลุ่มของผู้ค้ำ | `inferred` |  |
| `GUAAMT` | B(8,5) | BLOB | วงเงินค้ำประกัน | `inferred` | ชนิด/ความยาวในดิกไม่ตรงกับ DBF header |
| `GUADATE` | C(8) | TEXT | วันที่ค้ำประกัน | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); พบหลายรูปแบบวันที่; มีค่าที่อ่านเป็นวันที่ตามรูปแบบหลักไม่ได้ |
| `GUAID` | C(10) | TEXT | เลขที่ค้ำประกัน | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `GUAMEMBER` | C(8) | TEXT | รหัสสมาชิกผู้ค้ำ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `GUANOTE` | C(55) | TEXT | หมายเหตุ 1 | `inferred` | ค่าในชุดอบรมถูกลบ |
| `GUANOTE2` | C(55) | TEXT | หมายเหตุ 2 | `inferred` | ค่าในชุดอบรมถูกลบ |
| `GUATYPE` | C(3) | TEXT | ประเภทการค้ำประกัน | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่บันทึกรายการ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `ISSTATUS` | C(1) | TEXT | สถานะปัจจุบัน | `inferred` |  |
| `PROPAMT` | B(8,5) | BLOB | ราคาประเมิน | `inferred` | ชนิด/ความยาวในดิกไม่ตรงกับ DBF header |

### `t_loantodep`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 8

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DEP_ACC` | C(11) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RECGROUP` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `RECPAYID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRAN_AMT` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `T_obj`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 3

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CONTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OBJAMT` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `OBJID` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |

### `t_print_book`

**ความหมาย:** รายการสำหรับพิมพ์สมุด/บัญชีเคลื่อนไหวของสมาชิก พร้อมสถานะการพิมพ์ (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: ชื่อตาราง; อ้างอิง member และ t_contract; TRANTYPE ใช้รหัสชุดเดียวกับ t_contract_d/T_recpay; ISSTATUS มีไม่กี่ค่า) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 6

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_rec_oth`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 7

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PRINTCOUNT` | N(3) | TEXT | รอยืนยัน | `unknown` |  |
| `RECAMT` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `RECDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `RECID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `RECTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_rec_oth_d`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 6

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `LINEID` | N(4) | TEXT | รอยืนยัน | `unknown` |  |
| `RECAMT` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `RECDET` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `RECID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `VAT` | N(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_rec_rev`

**ความหมาย:** ส่วนข้อมูลเพิ่มของใบเสร็จบางประเภท (หนึ่งแถวต่อใบเสร็จ ราวครึ่งหนึ่งของ T_recpay) พร้อมดอกเบี้ย/ค่าปรับพึงชำระและค้าง — ความหมายของ rev รอยืนยัน (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: RECPAYID ไม่ซ้ำและพบใน T_recpay; ฟิลด์ FEEOVERDUE/INTOVERDUE/FEEDUE/INTDUE) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 11

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `FEEDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEOVERDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTOVERDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | N(4) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RECPAYID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |

### `T_recpay`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · มีข้อมูล · ฟิลด์: verified 0, inferred 25, unknown 2

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(4) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญา | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `DESCAMT` | F(12,2) | TEXT | รวมส่วนลดดอกเบี้ย | `inferred` |  |
| `DIVYEAR` | C(4) | TEXT | ปีปันผลเฉลี่ยคืน | `inferred` |  |
| `FORSHARE` | F(12,2) | TEXT | หักค่าหุ้น | `inferred` |  |
| `FUNDID` | C(4) | TEXT | รอยืนยัน | `unknown` | คำอธิบายในดิกสองชีตไม่ตรงกัน |
| `GROUPID` | C(4) | TEXT | รหัสกลุ่ม | `inferred` |  |
| `ISACCRU` | C(1) | TEXT | การจ่ายคืนค่าหุ้น | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่ปัจจุบัน | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์); มีค่าที่อ่านเป็นวันที่ตามรูปแบบหลักไม่ได้ |
| `ISSTATUS` | C(1) | TEXT | สถานะใบเสร็จฯ/ใบสำคัญจ่าย | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `MONEYTYPE` | C(1) | TEXT | ประเภทเงิน | `inferred` |  |
| `NOTE` | C(100) | TEXT | อธิบาย | `inferred` | ค่าในชุดอบรมถูกลบ |
| `PERSONNAME` | C(100) | TEXT | ชื่อผู้รับจ่ายเงิน | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PRINTCOUNT` | F(12,2) | TEXT | พิมพ์ครั้งที่ | `inferred` |  |
| `PROJECTID` | C(2) | TEXT | รหัสโครงการ | `inferred` |  |
| `RECPAYID` | C(15) | TEXT | เลขที่ใบเสร็จ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SACCID` | C(10) | TEXT | เลขที่บัญชีเงินฝาก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SUBPRO` | C(4) | TEXT | อำเภอ | `inferred` |  |
| `TOTAMT` | F(12,2) | TEXT | ยอดเงินรวม | `inferred` | ชนิด/ความยาวในดิกไม่ตรงกับ DBF header |
| `TRANAMT` | F(12,2) | TEXT | ยอดเงินรวม | `inferred` |  |
| `TRANDATE` | C(8) | TEXT | วันที่ออกใบเสร็จ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | ประเภทการรับ/จ่าย | `inferred` |  |
| `VCHID` | C(10) | TEXT | เลขที่ใบโอนบัญชี | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `YEARID` | C(4) | TEXT | ปีบัญชี | `inferred` |  |

### `t_recpay_d`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · มีข้อมูล · ฟิลด์: verified 0, inferred 14, unknown 4

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTID` | C(10) | TEXT | เลขที่สัญญาเงินกู้ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DESC2` | B(8,2) | BLOB | ส่วนลดดอกเบี้ย | `inferred` |  |
| `DESCAMT` | B(8,2) | BLOB | ส่วนลดดอกเบี้ยค้าง | `inferred` |  |
| `DUEAMT` | B(8,5) | BLOB | ยอดเงินต้น | `inferred` |  |
| `FEEDATE` | C(8) | TEXT | ถึงวันที่ | `inferred` |  |
| `FEEDUE` | B(8,5) | BLOB | ค่าปรับพึงชำระ | `inferred` |  |
| `FEEOVDUE` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `INTDATE` | C(8) | TEXT | จากวันที่ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `INTDUE` | B(8,5) | BLOB | ดอกเบี้ยพึงชำระ | `inferred` |  |
| `INTOVDUE` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `ITEMID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | B(8,5) | BLOB | บรรทัดที่ | `inferred` |  |
| `MEMBERID` | C(10) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RECPAYID` | C(10) | TEXT | เลขที่ใบเสร็จ /ใบจ่าย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REXPID` | C(3) | TEXT | รหัสรับ/จ่าย | `inferred` |  |
| `SHAREID` | C(3) | TEXT | รหัสประเภทหุ้น | `inferred` |  |
| `VAT` | B(8,5) | BLOB | หักภาษี | `inferred` |  |

### `t_recpay_td`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 11

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DUEAMT` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `FEEOVERDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTOVERDUE` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `LINEID` | N(2) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RECPAYID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REXPID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_recpay_tm`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 14

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CONTRACTID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CONTRACTRQ` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `GROUPID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LOANID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PAYDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `PAYTOTAL` | N(12,2) | TEXT | รอยืนยัน | `unknown` |  |
| `PRINTCOUNT` | N(2) | TEXT | รอยืนยัน | `unknown` |  |
| `RECPAYID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | รอยืนยัน | `unknown` |  |

### `T_resign`

**ความหมาย:** ข้อมูลทะเบียนสมาชิกลาออก (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 16, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ALLOWBY` | C(50) | TEXT | อนุมัติโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ALLOWDATE` | C(8) | TEXT | วันที่อนุมัติ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `ALLOWID` | C(10) | TEXT | ประเภทการอนุมัติ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `EFFECTDATE` | C(8) | TEXT | วันที่มีผล | `inferred` |  |
| `EXTBALANCE` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `EXTRASHARE` | B(8,5) | BLOB | หุ้นพิเศษคงเหลือ ณ วันลาออก | `inferred` |  |
| `GUAAMT` | B(8,5) | BLOB | ภาระค้ำประกัน | `inferred` |  |
| `GUABALANCE` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะการลาออก | `inferred` |  |
| `LOANAMT` | B(8,5) | BLOB | หนี้คงเหลือ ณ วันลาออก | `inferred` |  |
| `LOANBALANC` | B(8,5) | BLOB | รอยืนยัน | `unknown` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `NORBALANCE` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `NORMALSHAR` | B(8,5) | BLOB | หุ้นปกติคงเหลือ ณ วันลาออก | `inferred` | ชื่อในดิกยาวกว่า 10 ตัวอักษรและถูกตัดใน DBF (จับคู่จากส่วนต้นชื่อ) |
| `REASON` | C(50) | TEXT | สาเหตุการลาออก | `inferred` | ค่าในชุดอบรมถูกลบ |
| `RESIGNDATE` | C(8) | TEXT | วันที่ยื่นลาออก | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `RESIGNID` | C(10) | TEXT | เลขที่คำขอลาออก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `RESIGNTYPE` | C(3) | TEXT | ประเภทการลาออก | `inferred` |  |

### `t_s_account`

**ความหมาย:** บัญชีเงินฝากออมทรัพย์ของสมาชิก (โครงสร้างครบ แต่ในชุดนี้มีข้อมูลเพียงบางฟิลด์) (`inferred`; ข้อเสนอจากการวิเคราะห์ชุดอบรมที่แปลงแล้ว: ชื่อฟิลด์ S_ACCID/OPENDATE/OPENAMT/BALANCEAMT/CLOSEDDATE; มีไม่กี่แถวและหลายฟิลด์ว่าง) · มีข้อมูล · ฟิลด์: verified 0, inferred 0, unknown 31

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BALANCEAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `BALANCEDAT` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `BALANCETRA` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CLOSEDAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CLOSEDDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CLOSEDINT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CREATEBY` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `GUAAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `GUADATE` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTACCRU` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `LASTBOOK` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LASTLINE` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LASTPAGE` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OPENAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` | พบจำนวนเต็มแปดหลักที่รูปแบบคล้ายวันที่ — ยังไม่สรุปว่าเป็นวันที่ |
| `OPENDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `OWNERADDR` | C(80) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OWNERADDR2` | C(80) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OWNERIDCAR` | C(13) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OWNERNAME` | C(80) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OWNERPRENA` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OWNERPROVI` | C(30) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `OWNERZIPCO` | C(5) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `S_ACCID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `S_ACCNAME` | C(50) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SAVEID` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `YMDDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |

### `t_saccount_daily`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 25

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(3) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACCYEAR` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `AMOUNT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `AMTTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `BALANCEAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQBANK` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `COOPACC` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `FEEAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTACCRU` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTRATE` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ITEMID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PAGEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PRINTSTATU` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `REFERID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `S_ACCID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SAVCODE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `SBOOKNO` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |

### `t_saccount_fix`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 32

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(4) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `ACCRUDATE` | D(8) | TEXT | รอยืนยัน | `unknown` |  |
| `ACCYEAR` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `AMOUNT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `AMTTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `BALANCEAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQBANK` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CHQID` | C(10) | TEXT | รอยืนยัน | `unknown` |  |
| `COOPACC` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CYCLEDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `CYCLEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `CYCLESTATU` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `INTACCRU` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTRATE` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `INTSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ITEMID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `LINEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `MEMBERID` | C(8) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `PAGEID` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `PRINTSTATU` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `REFERID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `S_ACCID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SAVCODE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `SBOOKNO` | I(4) | INTEGER | รอยืนยัน | `unknown` |  |
| `TAXAMT` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `TAXRATE` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `WITHDRAWAM` | F(14,2) | TEXT | รอยืนยัน | `unknown` |  |

### `t_share`

**ความหมาย:** ข้อมูลทะเบียนหุ้น (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9, MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 13, unknown 1

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(2) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BALANCEAMT` | B(8,5) | BLOB | ยอดคงเหลือ | `inferred` |  |
| `CONTRACTID` | C(10) | TEXT | เลขที่สัญญาเงินกู้ | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `DUEAMT` | B(8,5) | BLOB | ยอดเงิน | `inferred` |  |
| `ISDATE` | C(8) | TEXT | วันที่ | `inferred` |  |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `LINEID` | I(4) | INTEGER | บรรทัดที่ | `inferred` |  |
| `MEMBERID` | C(8) | TEXT | รหัสสมาชิก | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REFERID` | C(10) | TEXT | เลขที่อ้างอิง | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `SHAREAMT` | C(50) | TEXT | จำนวนหุ้น | `inferred` |  |
| `SHAREID` | C(3) | TEXT | ประเภทหุ้น | `inferred` |  |
| `TRANDATE` | C(8) | TEXT | วันที่เคลื่อนไหว | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `TRANTYPE` | C(3) | TEXT | ประเภท | `inferred` |  |
| `YEARID` | C(4) | TEXT | ปีบัญชี | `inferred` |  |

### `t_workdate`

**ความหมาย:** ข้อมูลวันทำการ (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต LOAN1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 5, unknown 2

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `CREABY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `ISSTATUS` | C(1) | TEXT | สถานะ | `inferred` |  |
| `PERIODID` | B(8,5) | BLOB | รอยืนยัน | `unknown` |  |
| `WORKDATE` | C(8) | TEXT | วันที่ทำการ | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `WORKYMD` | C(8) | TEXT | วันที่ทำการ | `inferred` | เก็บวันที่เป็นข้อความ YYYYMMDD ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `YEARID` | C(4) | TEXT | ปีบัญชี | `inferred` |  |

### `t_year`

**ความหมาย:** ข้อมูลปีบัญชี (`inferred`; Data Dictionary Mem/Loan 1.9 ชีต MEM1.9) · มีข้อมูล · ฟิลด์: verified 0, inferred 6, unknown 3

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `_NullFlags` | 0(1) | BLOB | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `BEGINDATE` | C(8) | TEXT | วันที่เริ่มต้นปีบัญชี | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `CREATEBY` | C(10) | TEXT | บันทึกโดย | `inferred` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `CREATEDATE` | C(8) | TEXT | วันที่บันทึก | `inferred` |  |
| `ENDDATE` | C(8) | TEXT | วันที่สิ้นสุดปีบัญชี | `inferred` | เก็บวันที่เป็นข้อความ DDMMYYYY ตามรูปแบบที่พบมากที่สุด; ปีที่เก็บเป็น พ.ศ. (`inferred` จากรายงานช่วงปีรายฟิลด์) |
| `ISCHANGE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `ISSTATUS` | C(4) | TEXT | สถานะ | `inferred` |  |
| `OLDENDDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `YEARID` | C(4) | TEXT | ปีบัญชี | `inferred` |  |

### `trans_gl`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 10

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `ACC_CODE` | C(6) | TEXT | รอยืนยัน | `unknown` |  |
| `BK_REF` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `DUEAMT` | N(13,2) | TEXT | รอยืนยัน | `unknown` |  |
| `MONTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `RECPAYID` | C(10) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกเปลี่ยน; ใช้ความสัมพันธ์ที่ดิกระบุเป็นหลัก ไม่อนุมานการ join จากค่าเพียงอย่างเดียว |
| `REMARK` | C(75) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `TRANDATE` | C(8) | TEXT | รอยืนยัน | `unknown` |  |
| `TRANSTAT` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `VAT` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `VATAMT` | N(13,2) | TEXT | รอยืนยัน | `unknown` |  |

### `trans_gl_code`

**ความหมาย:** รอยืนยัน (`unknown`; ไม่มีในดิก) · ตารางว่างในชุดที่ตรวจ · ฟิลด์: verified 0, inferred 0, unknown 5

| ฟิลด์ | DBF | SQLite | ความหมาย | สถานะ | ข้อจำกัด |
|---|---|---|---|---|---|
| `MONEYTYPE` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
| `RECCODE` | C(4) | TEXT | รอยืนยัน | `unknown` |  |
| `RECDET` | C(30) | TEXT | รอยืนยัน | `unknown` | ค่าในชุดอบรมถูกลบ |
| `RECTYPE` | C(3) | TEXT | รอยืนยัน | `unknown` |  |
| `VAT` | C(1) | TEXT | รอยืนยัน | `unknown` |  |
