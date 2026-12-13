# Static Assets — ทีม A / UI-UX

เก็บเฉพาะ CSS/JS/ฟอนต์/ไอคอนที่จำเป็นต่อ Local Web แบบ offline-first (ไม่ใช้ CDN หรือส่งข้อมูลออกภายนอก) และไม่เก็บข้อมูลฝึกอบรมหรือภาพหน้าจอที่มีข้อมูลจริง

- `preferences.js` — โหลดใน `<head>` เพื่อตั้งค่าธีมสี (`system`, `classic`, `light`, `dark`), พาเลทสี (`teal`, `ocean`, `jade`, `plum`, `persimmon`), รูปแบบฟอนต์ (`plex`, `sarabun`, `noto`, `system`) และขนาดตัวอักษร (`sm`, `md`, `lg`, `xl`) จาก `localStorage` อย่างปลอดภัยก่อนเรนเดอร์
- `fonts.css` และ `fonts/` — ฟอนต์ `.woff2` แบบ offline (`IBM Plex Sans Thai`, `Sarabun`, `Noto Sans Thai`) พร้อมข้อความลิขสิทธิ์และใบอนุญาต SIL OFL 1.1 ฉบับเต็มใน `fonts/OFL-NOTICE.txt`
- `icons/` — ไอคอน SVG ขนาดเล็กแบบ offline สำหรับเมนู `<details>`, `<select>` และช่องค้นหาตาราง
- `style.css` — CSS Design Tokens กลางและสไตล์องค์ประกอบร่วมทั้งหมด
- `layout.css` / `layout.js` — Header แถวเดียว, เมนูโมดูลจาก manifest และเมนูตั้งค่าการแสดงผล
- `explorer.css` / `explorer.js` — เลเอาต์และตัวช่วยค้นหาของ Data Explorer
