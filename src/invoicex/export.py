"""Excel export: one summary sheet plus a line-items sheet, issues highlighted."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .extract import Invoice

HEAD = ["Source", "Vendor", "Invoice #", "Invoice date", "Due date", "PO", "Currency",
        "Subtotal", "Tax", "Total", "Confidence", "Issues"]


def to_excel(invoices: list[Invoice], out: Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoices"
    ws.append(HEAD)
    flag = PatternFill("solid", fgColor="FDE2E1")
    for inv in invoices:
        ws.append([inv.source, inv.vendor, inv.invoice_number, inv.invoice_date, inv.due_date,
                   inv.po_number, inv.currency,
                   *(float(x) if x is not None else None for x in (inv.subtotal, inv.tax,
                                                                     inv.total)),
                   inv.confidence, "; ".join(inv.issues)])
        if inv.issues:
            for cell in ws[ws.max_row]:
                cell.fill = flag
    li = wb.create_sheet("Line items")
    li.append(["Invoice #", "Description", "Qty", "Unit price", "Amount"])
    for inv in invoices:
        for item in inv.line_items:
            li.append([inv.invoice_number, item.description, float(item.quantity),
                       float(item.unit_price), float(item.amount)])
    for sheet in (ws, li):
        for c in sheet[1]:
            c.font = Font(bold=True)
        sheet.freeze_panes = "A2"
        for i, col in enumerate(sheet.columns, 1):
            width = max(len(str(c.value or "")) for c in col)
            sheet.column_dimensions[get_column_letter(i)].width = min(45, max(10, width + 2))
        for row in sheet.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, float):
                    c.number_format = "#,##0.00"
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out
