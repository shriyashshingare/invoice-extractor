"""Extract structured data from invoice PDFs and validate the arithmetic."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pdfplumber
from dateutil import parser as dparser

MONEY = r"[-(]?[$€£₹]?\s?\d{1,3}(?:[,\s]\d{3})*(?:\.\d{2})?\)?"
LABELS = {
    "invoice_number": r"(?:invoice|inv|bill)\s*(?:no\.?|number|#)\s*[:#]?\s*([A-Z0-9][\w/-]{2,})",
    "invoice_date": r"(?:invoice\s*date|date\s*of\s*issue|issued|^date)\s*[:]?\s*([^\n]{6,20})",
    "due_date": r"(?:due\s*date|payment\s*due|due)\s*[:]?\s*([^\n]{6,20})",
    "po_number": r"(?:p\.?o\.?|purchase\s*order)\s*(?:no\.?|number|#)?\s*[:#]?\s*([A-Z0-9-]{3,})",
    "subtotal": rf"sub\s*-?\s*total\s*[:]?\s*({MONEY})",
    "tax": rf"(?:tax|vat|gst|sales\s*tax)(?:\s*\([^)]*\))?\s*[:]?\s*({MONEY})",
    "total": rf"(?:total\s*(?:due|amount)?|amount\s*due|balance\s*due)\s*[:]?\s*({MONEY})",
}
CURRENCY = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}


def money(s: str | None) -> Decimal | None:
    if not s:
        return None
    neg = s.strip().startswith(("(", "-"))
    digits = re.sub(r"[^\d.]", "", s)
    try:
        v = Decimal(digits)
    except InvalidOperation:
        return None
    return -v if neg else v


def norm_date(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return dparser.parse(s.strip(), fuzzy=True, dayfirst=False).date().isoformat()
    except (ValueError, OverflowError):
        return None


@dataclass
class LineItem:
    description: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal


@dataclass
class Invoice:
    source: str
    vendor: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    po_number: str | None = None
    currency: str = "USD"
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    total: Decimal | None = None
    line_items: list[LineItem] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    confidence: float = 0.0

    def to_dict(self) -> dict:
        d = asdict(self)
        return _jsonable(d)


def _jsonable(o):
    if isinstance(o, Decimal):
        return float(o)
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_jsonable(v) for v in o]
    return o


def _line_items(pdf) -> list[LineItem]:
    items: list[LineItem] = []
    for page in pdf.pages:
        for table in page.extract_tables():
            if not table or len(table[0]) < 3:
                continue
            header = [(c or "").lower() for c in table[0]]
            try:
                di = next(i for i, h in enumerate(header) if "desc" in h or "item" in h)
                qi = next(i for i, h in enumerate(header) if "qty" in h or "quant" in h)
                pi = next(i for i, h in enumerate(header) if "price" in h or "rate" in h)
                ai = next(i for i, h in enumerate(header) if "amount" in h or "total" in h)
            except StopIteration:
                continue
            for row in table[1:]:
                q, p, a = money(row[qi]), money(row[pi]), money(row[ai])
                if row[di] and q is not None and a is not None:
                    items.append(LineItem(row[di].strip(), q, p or Decimal(0), a))
    return items


def validate(inv: Invoice) -> None:
    c = 0.0
    for f in ("invoice_number", "invoice_date", "total", "vendor"):
        if getattr(inv, f) is None:
            inv.issues.append(f"missing {f}")
        else:
            c += 0.15
    for li in inv.line_items:
        if abs(li.quantity * li.unit_price - li.amount) > Decimal("0.01"):
            inv.issues.append(f"line '{li.description}': qty×price ≠ amount")
    if inv.line_items and inv.subtotal is not None:
        s = sum((li.amount for li in inv.line_items), Decimal(0))
        if abs(s - inv.subtotal) <= Decimal("0.01"):
            c += 0.2
        else:
            inv.issues.append(f"line items sum {s} ≠ subtotal {inv.subtotal}")
    if None not in (inv.subtotal, inv.tax, inv.total):
        if abs(inv.subtotal + inv.tax - inv.total) <= Decimal("0.01"):
            c += 0.2
        else:
            inv.issues.append(f"subtotal + tax ≠ total ({inv.subtotal}+{inv.tax}≠{inv.total})")
    if inv.due_date and inv.invoice_date and inv.due_date < inv.invoice_date:
        inv.issues.append("due date before invoice date")
    inv.confidence = round(min(c, 1.0), 2)


def extract(path: Path) -> Invoice:
    with pdfplumber.open(path) as pdf:
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        items = _line_items(pdf)
    inv = Invoice(source=path.name, line_items=items)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    inv.vendor = lines[0] if lines else None
    for f, pat in LABELS.items():
        matches = re.findall(pat, text, re.I | re.M)
        if not matches:
            continue
        val = matches[-1] if f == "total" else matches[0]  # grand total is usually last
        if f in ("subtotal", "tax", "total"):
            setattr(inv, f, money(val))
        elif f.endswith("date"):
            setattr(inv, f, norm_date(val))
        else:
            setattr(inv, f, val.strip())
    for sym, code in CURRENCY.items():
        if sym in text:
            inv.currency = code
            break
    validate(inv)
    return inv
