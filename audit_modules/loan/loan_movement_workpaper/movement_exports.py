"""Exports for 09.1; all content is generated in memory."""
from io import BytesIO

def build_xlsx(title, rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    book = Workbook(); sheet = book.active; sheet.title = "Report"
    keys = list(rows[0]) if rows else []
    sheet.append([title]); sheet["A1"].font = Font(bold=True)
    sheet.append(keys)
    for row in rows: sheet.append([row.get(key, "") for key in keys])
    sheet.freeze_panes = "A3"
    for column in sheet.columns:
        letter = column[0].column_letter; sheet.column_dimensions[letter].width = min(30, max(12, max(len(str(cell.value or "")) for cell in column) + 2))
    data = BytesIO(); book.save(data); return data.getvalue()

def build_pdf(title, rows):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    data = BytesIO(); styles = getSampleStyleSheet(); keys = list(rows[0]) if rows else []
    story = [Paragraph(title, styles["Title"]), Spacer(1, .3 * cm)]
    table_rows = [keys] + [[str(row.get(key, "")) for key in keys] for row in rows]
    table = Table(table_rows, repeatRows=1); table.setStyle([("GRID", (0,0), (-1,-1), .25, colors.grey), ("BACKGROUND", (0,0), (-1,0), colors.lightgrey)])
    story.append(table); SimpleDocTemplate(data, pagesize=landscape(A4)).build(story); return data.getvalue()
