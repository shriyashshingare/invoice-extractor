"""Generate realistic sample invoices (used by tests and the demo)."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

SAMPLES = [
    {"file": "northwind.pdf", "vendor": "Northwind Office Supply LLC", "no": "NW-2026-0412",
     "date": "December 3, 2026", "due": "January 2, 2027", "po": "PO-7781", "sym": "$",
     "items": [("Ergonomic chair", 4, 289.00), ("Standing desk frame", 2, 410.50),
               ("Monitor arm", 4, 64.25)], "tax_rate": 0.0825},
    {"file": "brightcloud.pdf", "vendor": "BrightCloud Hosting Ltd", "no": "BC-88213",
     "date": "2026-11-30", "due": "2026-12-30", "po": None, "sym": "£",
     "items": [("Managed Postgres - Nov", 1, 420.00), ("Bandwidth overage (TB)", 3, 35.00)],
     "tax_rate": 0.20},
    {"file": "bad_math.pdf", "vendor": "Quickfix Repairs", "no": "QF-104",
     "date": "12/10/2026", "due": "12/01/2026", "po": None, "sym": "$",
     "items": [("Labour (hours)", 3, 95.00), ("Parts", 1, 140.00)], "tax_rate": 0.05,
     "corrupt_total": True},
]


def make(spec: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / spec["file"]
    st = getSampleStyleSheet()
    s = spec["sym"]
    rows = [["Description", "Qty", "Unit Price", "Amount"]]
    sub = 0.0
    for d, q, p in spec["items"]:
        rows.append([d, str(q), f"{s}{p:,.2f}", f"{s}{q * p:,.2f}"])
        sub += q * p
    tax = round(sub * spec["tax_rate"], 2)
    total = sub + tax + (100 if spec.get("corrupt_total") else 0)
    t = Table(rows, colWidths=[250, 50, 90, 90])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)]))
    story = [Paragraph(spec["vendor"], st["Title"]),
             Paragraph(f"Invoice Number: {spec['no']}", st["Normal"]),
             Paragraph(f"Invoice Date: {spec['date']}", st["Normal"]),
             Paragraph(f"Due Date: {spec['due']}", st["Normal"])]
    if spec["po"]:
        story.append(Paragraph(f"PO Number: {spec['po']}", st["Normal"]))
    story += [Paragraph("Bill To: Acme Corp, 1 Main St, Austin TX", st["Normal"]),
              Spacer(1, 14), t, Spacer(1, 14),
              Paragraph(f"Subtotal: {s}{sub:,.2f}", st["Normal"]),
              Paragraph(f"Tax ({spec['tax_rate'] * 100:g}%): {s}{tax:,.2f}", st["Normal"]),
              Paragraph(f"Total Due: {s}{total:,.2f}", st["Normal"])]
    SimpleDocTemplate(str(path), pagesize=LETTER).build(story)
    return path


def make_all(out_dir: Path) -> list[Path]:
    return [make(s, out_dir) for s in SAMPLES]
