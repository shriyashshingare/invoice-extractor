from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from invoicex.api import app
from invoicex.export import to_excel
from invoicex.extract import extract, money, norm_date
from invoicex.samples import make_all


@pytest.fixture(scope="module")
def pdfs(tmp_path_factory):
    return {p.name: p for p in make_all(tmp_path_factory.mktemp("inv"))}


def test_money_and_dates():
    assert money("$1,234.50") == Decimal("1234.50")
    assert money("(45.00)") == Decimal("-45.00")
    assert norm_date("December 3, 2026") == "2026-12-03"
    assert norm_date("garbage") is None


def test_clean_invoice(pdfs):
    inv = extract(pdfs["northwind.pdf"])
    assert inv.vendor == "Northwind Office Supply LLC"
    assert inv.invoice_number == "NW-2026-0412" and inv.po_number == "PO-7781"
    assert inv.invoice_date == "2026-12-03" and inv.due_date == "2027-01-02"
    assert len(inv.line_items) == 3 and inv.subtotal == Decimal("2234.00")
    assert inv.total == inv.subtotal + inv.tax
    assert inv.issues == [] and inv.confidence == 1.0


def test_gbp_invoice(pdfs):
    inv = extract(pdfs["brightcloud.pdf"])
    assert inv.currency == "GBP" and inv.total == Decimal("630.00")


def test_bad_math_is_flagged(pdfs):
    inv = extract(pdfs["bad_math.pdf"])
    assert any("subtotal + tax" in i for i in inv.issues)
    assert "due date before invoice date" in inv.issues
    assert inv.confidence < 1.0


def test_excel_export(pdfs, tmp_path):
    out = to_excel([extract(p) for p in pdfs.values()], tmp_path / "x.xlsx")
    wb = load_workbook(out)
    assert wb["Invoices"].max_row == 4 and wb["Line items"].max_row == 8


def test_api(pdfs):
    c = TestClient(app)
    r = c.post("/extract", files=[("files", ("bad.pdf", pdfs["bad_math.pdf"].read_bytes()))])
    assert r.status_code == 200 and r.json()[0]["issues"]
    assert c.get("/review").json()[0]["invoice_number"] == "QF-104"
    assert c.post("/extract", files=[("files", ("x.pdf", b"hello"))]).status_code == 415
