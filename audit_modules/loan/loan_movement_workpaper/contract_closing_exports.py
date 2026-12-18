"""In-memory exports for 09.4 conversion-candidate review."""
from io import BytesIO

HEADERS = ("รหัสสมาชิก", "ชื่อ-นามสกุล", "สัญญาเก่า", "วันที่ปิด", "สถานะเก่า", "ยอดค้างเก่า", "ดอกเบี้ยค้าง", "ค่าปรับค้าง", "งวดค้าง", "ผู้ค้ำค้าง", "สัญญาใหม่", "วันที่เปิด", "วงเงิน", "รับสุทธิ", "ต่างวัน", "ผลตรวจ")
KEYS = ("member_id", "member_name", "old_contract_id", "old_close_date", "old_status", "old_balance", "old_interest", "old_fee", "old_due_balance", "has_active_guarantee", "new_contract_id", "new_open_date", "allow_amount", "loan_net", "day_diff", "conversion_status")

def build_xlsx(rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    book = Workbook(); summary = book.active; summary.title = "Summary"
    summary.append(["09.4 ตรวจสอบการปิดสัญญากู้ใหม่ (เข้าข่ายแปลงหนี้)"])
    summary["A1"].font = Font(bold=True)
    summary.append(["สถานะ", "จำนวนรายการ"])
    statuses = ("ปกติ (ปิด-เปิดวันเดียวกัน)", "เฝ้าระวัง: ปิด-เปิดข้ามวัน", "ผิดปกติ: สัญญาเก่ายังไม่ปิด/มียอดค้าง", "ตรวจสอบเพิ่ม: ไม่พบสัญญาเก่าในช่วงเวลา")
    for index, status in enumerate(statuses, 3):
        summary.cell(index, 1, status); summary.cell(index, 2, f'=COUNTIF(Detail!P:P,A{index})')
    summary.cell(7, 1, "รวม"); summary.cell(7, 2, "=SUM(B3:B6)")
    detail = book.create_sheet("Detail"); detail.append(HEADERS)
    for row in rows:
        values = []
        for key in KEYS:
            value = row.get(key, "")
            values.append("มี" if key == "has_active_guarantee" and value else "ไม่มี" if key == "has_active_guarantee" else value)
        detail.append(values)
    detail.freeze_panes = "A2"
    for sheet in (summary, detail):
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = min(32, max(12, max(len(str(cell.value or "")) for cell in column) + 2))
    content = BytesIO(); book.save(content); return content.getvalue()

def build_pdf(rows):
    from pathlib import Path
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    data = BytesIO(); styles = getSampleStyleSheet(); font_name = "Helvetica"
    font_path = Path(r"C:\Windows\Fonts\THSarabunNew.ttf")
    if font_path.exists():
        pdfmetrics.registerFont(TTFont("THSarabun", str(font_path))); font_name = "THSarabun"
    styles["Title"].fontName = font_name; styles["Normal"].fontName = font_name
    table_rows = [["สมาชิก", "สัญญาเก่า", "ปิด", "สัญญาใหม่", "เปิด", "ต่างวัน", "สถานะ"]]
    table_rows += [[str(row[key]) for key in ("member_id", "old_contract_id", "old_close_date", "new_contract_id", "new_open_date", "day_diff", "conversion_status")] for row in rows]
    story = [Paragraph("09.4 ตรวจสอบการปิดสัญญากู้ใหม่", styles["Title"]), Spacer(1, 12), Table(table_rows, repeatRows=1), Spacer(1, 18), Paragraph("ผู้จัดทำ ____________________     ผู้อนุมัติ ____________________", styles["Normal"])]
    story[2].setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .25, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("FONTNAME", (0, 0), (-1, -1), font_name)]))
    SimpleDocTemplate(data, pagesize=landscape(A4)).build(story); return data.getvalue()
