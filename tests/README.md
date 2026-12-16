# Integration & Smoke Tests

ชุด tests ครอบคลุม import → ready Dataset → read-only query → module result → สลับ Dataset, ตัวตรวจรับ, Data Explorer, Export CSV/XLSX, แม่แบบ 10 โมดูล ตัวสร้าง Dataset สังเคราะห์ ตัวติดตั้ง/ตัวสร้างแพ็กเกจ Dataset อบรม (Dataset สังเคราะห์ที่ติดป้ายเป็นชุดอนุมัติเพื่อทดสอบกติกาเท่านั้น) และ (เฉพาะ repo หลัก) scanner โครงสร้าง DBF ที่ไม่อ่าน record. ใช้ fixture สังเคราะห์เท่านั้น; คำสั่งรันทั้งสองโหมดและขั้นทดสอบ Windows อยู่ใน [คู่มือทดสอบ](../training/docs/testing.md). บันทึกผล Windows ใน [Acceptance ฉบับอบรม](../training/docs/acceptance.md)
