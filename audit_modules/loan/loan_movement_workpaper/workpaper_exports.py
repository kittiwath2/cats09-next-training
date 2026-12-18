"""In-memory XLSX and PDF renderers for workpaper 09.3."""
from __future__ import annotations

from decimal import Decimal
from io import BytesIO


NUMERIC_COLUMNS = (
    "debtor_member_count", "debtor_contract_count", "overdue_principal", "next_year_principal",
    "long_term_principal", "principal_total", "interest_under_five", "interest_over_five",
    "interest_total", "fee_receivable", "due_in_year", "paid_early", "paid_on_schedule",
)
HEADERS = (
    "รายการ", "จำนวนรายที่เป็นหนี้", "จำนวนสัญญาที่เป็นหนี้", "ผิดนัด ชำระหนี้ ถึงวันสิ้นปี",
    "ถึงกำหนดชำระ ใน 1 ปีถัดไป", "ระยะยาว", "รวม", "ไม่เกิน 5 ปี", "เกิน 5 ปี", "รวม",
    "ค่าปรับค้างรับ", "ต้นเงินถึงกำหนดชำระในระหว่างปี", "ก่อนกำหนด", "ตามกำหนด",
)
NUMBER_FORMAT = '#,##0.00;[Red]-#,##0.00;-'


def _number(value):
    try:
        return Decimal(str(value if value is not None else 0))
    except Exception:
        return Decimal(0)


def _display_name(row):
    return row.get("loan_name", "") or row.get("loan_type", "") or "เงินให้สมาชิกกู้"


def _pdf_text(value) -> str:
    """Escape data values before placing them in ReportLab Paragraph markup."""
    import re
    from xml.sax.saxutils import escape
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "�", str(value if value is not None else ""))
    return escape(text)


def build_xlsx(rows, end_date: str) -> bytes:
    from openpyxl import Workbook
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Alignment, Border, Font, Side
    from openpyxl.worksheet.page import PageMargins

    book = Workbook()
    sheet = book.active
    sheet.title = "กระดาษทำการ ส.4"
    sheet.sheet_view.showGridLines = False
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 1
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.print_options.horizontalCentered = True
    sheet.page_margins = PageMargins(left=0.18, right=0.18, top=0.25, bottom=0.25, header=0.1, footer=0.1)
    thin, dotted, double = Side(style="thin"), Side(style="dotted"), Side(style="double")
    centered = Alignment(horizontal="center", vertical="center", wrap_text=True)
    font = Font(name="TH Sarabun New", size=12)
    for row in sheet.iter_rows(min_row=1, max_row=60, min_col=1, max_col=14):
        for cell in row:
            cell.font = font

    sheet.merge_cells("A1:C1"); sheet["A1"] = "กระดาษทำการประกอบ"
    sheet.merge_cells("A2:C2"); sheet["A2"] = "ส.4 - 2.2/1 - 2 , 4"
    sheet.merge_cells("L1:N1"); sheet["L1"] = "รหัสอ้างอิง......"
    sheet.merge_cells("D1:K1"); sheet["D1"] = "สหกรณ์...........................................จำกัด"
    sheet.merge_cells("D2:K2"); sheet["D2"] = "กระดาษทำการเงินให้กู้ยืม/ดอกเบี้ยเงินให้กู้ค้างรับ/ค่าปรับเงินให้กู้ค้างรับ"
    sheet.merge_cells("D3:K3"); sheet["D3"] = f"สำหรับปีสิ้นสุดวันที่ {end_date or '............................'}"
    for cell in ("A1", "A2", "L1", "D1", "D2", "D3"):
        sheet[cell].alignment = centered
        sheet[cell].font = Font(name="TH Sarabun New", size=14 if cell in ("D1", "D2") else 12, bold=cell in ("D1", "D2"))

    for col, width in {"A": 22, "B": 8, "C": 8, "D": 11, "E": 11, "F": 10, "G": 11, "H": 10, "I": 10, "J": 10, "K": 10, "L": 12, "M": 10, "N": 10}.items():
        sheet.column_dimensions[col].width = width
    sheet.merge_cells("A5:A7"); sheet["A5"] = "รายการ"
    sheet.merge_cells("B5:B7"); sheet["B5"] = "จำนวนรายที่เป็นหนี้"
    sheet.merge_cells("C5:C7"); sheet["C5"] = "จำนวนสัญญาที่เป็นหนี้"
    sheet.merge_cells("D5:G5"); sheet["D5"] = "ต้นเงินคงเหลือ"
    sheet.merge_cells("D6:E6"); sheet["D6"] = "ระยะสั้น"
    sheet["D7"], sheet["E7"], sheet["F6"], sheet["G6"] = HEADERS[3], HEADERS[4], "ระยะยาว", "รวม"
    sheet.merge_cells("F6:F7"); sheet.merge_cells("G6:G7")
    sheet.merge_cells("H5:J5"); sheet["H5"] = "ดอกเบี้ยค้างรับ"
    sheet["H6"], sheet["I6"], sheet["J6"] = "ไม่เกิน 5 ปี", "เกิน 5 ปี", "รวม"
    sheet.merge_cells("H6:H7"); sheet.merge_cells("I6:I7"); sheet.merge_cells("J6:J7")
    sheet.merge_cells("K5:K7"); sheet["K5"] = "ค่าปรับค้างรับ"
    sheet.merge_cells("L5:L7"); sheet["L5"] = "ต้นเงินถึงกำหนดชำระในระหว่างปี"
    sheet.merge_cells("M5:N5"); sheet["M5"] = "การชำระต้นเงิน"
    sheet["M6"], sheet["N6"] = "ก่อนกำหนด", "ตามกำหนด"
    sheet.merge_cells("M6:M7"); sheet.merge_cells("N6:N7")
    for row in sheet.iter_rows(min_row=5, max_row=7, min_col=1, max_col=14):
        for cell in row:
            cell.alignment = centered; cell.font = Font(name="TH Sarabun New", size=11, bold=True)
            cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)

    data_start = 8
    detail_rows = list(rows[:-1]) if rows and rows[-1].get("loan_name") == "รวมทั้งสิ้น" else list(rows)
    for index, record in enumerate(detail_rows, data_start):
        values = [_display_name(record), *(_number(record.get(key)) for key in NUMERIC_COLUMNS)]
        for column, value in enumerate(values, 1):
            cell = sheet.cell(index, column, value)
            cell.alignment = Alignment(horizontal="left" if column == 1 else "right", vertical="center")
            cell.border = Border(bottom=dotted)
            if column > 1: cell.number_format = NUMBER_FORMAT
    total_row = data_start + len(detail_rows)
    sheet.cell(total_row, 1, "รวมทั้งสิ้น")
    for column in range(2, 15):
        letter = get_column_letter(column)
        sheet.cell(total_row, column, f"=SUM({letter}{data_start}:{letter}{total_row - 1})")
        sheet.cell(total_row, column).number_format = NUMBER_FORMAT
    for cell in sheet[total_row]:
        cell.font = Font(name="TH Sarabun New", size=12, bold=True)
        cell.border = Border(top=thin, bottom=double)
        cell.alignment = Alignment(horizontal="left" if cell.column == 1 else "right")
    sheet.merge_cells(start_row=total_row + 2, start_column=1, end_row=total_row + 2, end_column=14)
    sheet.cell(total_row + 2, 1, "จำนวนสมาชิกที่เป็นหนี้ ณ วันสิ้นปี สัญญา ...................ราย / ................... สัญญา")
    sheet.merge_cells(start_row=total_row + 4, start_column=1, end_row=total_row + 4, end_column=6)
    sheet.cell(total_row + 4, 1, "เครื่องหมายตรวจสอบ\nตรวจสอบยอดคงเหลือในบัญชีแยกประเภทกับงบทดลอง\nบวกเลขในแนวตั้ง\nC ทดสอบการคำนวณ")
    sheet.merge_cells(start_row=total_row + 4, start_column=8, end_row=total_row + 6, end_column=14)
    sheet.cell(total_row + 4, 8, "สรุปผลการตรวจสอบและข้อสังเกต\n\n")
    sheet.merge_cells(start_row=total_row + 8, start_column=1, end_row=total_row + 10, end_column=5)
    sheet.cell(total_row + 8, 1, "ผู้จัดทำ..............................\n(................................)\nวันที่............................")
    sheet.merge_cells(start_row=total_row + 8, start_column=10, end_row=total_row + 10, end_column=14)
    sheet.cell(total_row + 8, 10, "ผู้สอบบัญชี..............................\n(........................)\nวันที่............................")
    for row in (total_row + 4, total_row + 8):
        for cell in (sheet.cell(row, 1), sheet.cell(row, 8 if row == total_row + 4 else 10)):
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    sheet.print_area = f"A1:N{total_row + 10}"
    content = BytesIO(); book.save(content); return content.getvalue()


def build_pdf(rows, end_date: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    font_path = r"C:\Windows\Fonts\THSarabunNew.ttf"
    pdfmetrics.registerFont(TTFont("THSarabun", font_path))
    content = BytesIO()
    doc = SimpleDocTemplate(content, pagesize=landscape(A4), leftMargin=.35*cm, rightMargin=.35*cm, topMargin=.35*cm, bottomMargin=.35*cm)
    normal = ParagraphStyle("normal", fontName="THSarabun", fontSize=7, leading=8)
    title = ParagraphStyle("title", fontName="THSarabun", fontSize=12, leading=13, alignment=1)
    story = [Table([[Paragraph("กระดาษทำการประกอบ<br/>ส.4 - 2.2/1 - 2 , 4", normal), Paragraph("สหกรณ์...........................................จำกัด<br/>กระดาษทำการเงินให้กู้ยืม/ดอกเบี้ยเงินให้กู้ค้างรับ/ค่าปรับเงินให้กู้ค้างรับ<br/>สำหรับปีสิ้นสุดวันที่ " + (end_date or "............................"), title), Paragraph("รหัสอ้างอิง......", normal)]], colWidths=[4*cm, 20*cm, 4*cm]), Spacer(1, .15*cm)]
    header_rows = (
        ("รายการ", "จำนวนรายที่เป็นหนี้", "จำนวนสัญญาที่เป็นหนี้", "ต้นเงินคงเหลือ", "", "", "", "ดอกเบี้ยค้างรับ", "", "", "ค่าปรับค้างรับ", "ต้นเงินถึงกำหนดชำระในระหว่างปี", "การชำระต้นเงิน", ""),
        ("", "", "", "ระยะสั้น", "", "ระยะยาว", "รวม", "ไม่เกิน 5 ปี", "เกิน 5 ปี", "รวม", "", "", "ก่อนกำหนด", "ตามกำหนด"),
        ("", "", "", HEADERS[3], HEADERS[4], "", "", "", "", "", "", "", "", ""),
    )
    data = [[Paragraph(value, normal) for value in line] for line in header_rows]
    for record in rows:
        data.append([Paragraph(_pdf_text(_display_name(record)), normal), *[Paragraph(f"{_number(record.get(key)):,.2f}" if _number(record.get(key)) else "-", normal) for key in NUMERIC_COLUMNS]])
    table = Table(data, repeatRows=3, colWidths=[3.4*cm, .9*cm, .9*cm] + [1.5*cm] * 11)
    commands = [("GRID", (0, 0), (-1, 2), .4, colors.black), ("LINEBELOW", (0, 3), (-1, -1), .2, colors.grey), ("BACKGROUND", (0, 0), (-1, 2), colors.whitesmoke), ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, 2), "MIDDLE"), ("SPAN", (0, 0), (0, 2)), ("SPAN", (1, 0), (1, 2)), ("SPAN", (2, 0), (2, 2)), ("SPAN", (3, 0), (6, 0)), ("SPAN", (3, 1), (4, 1)), ("SPAN", (5, 1), (5, 2)), ("SPAN", (6, 1), (6, 2)), ("SPAN", (7, 0), (9, 0)), ("SPAN", (7, 1), (7, 2)), ("SPAN", (8, 1), (8, 2)), ("SPAN", (9, 1), (9, 2)), ("SPAN", (10, 0), (10, 2)), ("SPAN", (11, 0), (11, 2)), ("SPAN", (12, 0), (13, 0)), ("SPAN", (12, 1), (12, 2)), ("SPAN", (13, 1), (13, 2))]
    if len(data) > 3: commands += [("LINEBELOW", (0, -1), (-1, -1), 1, colors.black), ("FONTNAME", (0, -1), (-1, -1), "THSarabun")]
    table.setStyle(TableStyle(commands)); story += [table, Spacer(1, .15*cm), Paragraph("จำนวนสมาชิกที่เป็นหนี้ ณ วันสิ้นปี สัญญา ...................ราย / ................... สัญญา", normal), Spacer(1, .1*cm), Table([[Paragraph("เครื่องหมายตรวจสอบ<br/>ตรวจสอบยอดคงเหลือในบัญชีแยกประเภทกับงบทดลอง<br/>บวกเลขในแนวตั้ง<br/>C ทดสอบการคำนวณ", normal), Paragraph("สรุปผลการตรวจสอบและข้อสังเกต<br/><br/><br/>", normal)]], colWidths=[13*cm, 15*cm], style=[("BOX", (0, 0), (-1, -1), .3, colors.black)]), Spacer(1, .2*cm), Table([[Paragraph("ผู้จัดทำ..............................<br/>(................................)<br/>วันที่............................", normal), Paragraph("ผู้สอบบัญชี..............................<br/>(........................)<br/>วันที่............................", normal)]], colWidths=[14*cm, 14*cm])]
    doc.build(story); return content.getvalue()
