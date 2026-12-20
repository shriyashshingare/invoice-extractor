# Invoice Extractor

Turns vendor invoice PDFs into clean, validated data: header fields, line items, and arithmetic checks that catch mistakes before they reach your accounting system. Output is JSON (API) or Excel.

## What it extracts
Vendor, invoice #, invoice date, due date, PO #, currency (USD/EUR/GBP/INR), subtotal, tax, total, and every line item (description, qty, unit price, amount).

## Validation (the part clients pay for)
- qty × unit price = amount on every line
- Σ line items = subtotal
- subtotal + tax = total
- due date ≥ invoice date
- Required fields present
- Each invoice gets a **confidence score**. Anything with issues lands in `/review` and is highlighted red in Excel.

Money uses `Decimal` throughout, so there are no float rounding errors. Negative and parenthesised amounts (credit notes) are supported.

## Quick start
```bash
pip install -e ".[dev]"
invoice-extractor examples/ --make-samples -o output/invoices.xlsx
uvicorn invoicex.api:app --reload        # POST /extract (multipart, many files), GET /review
```
```
OK   brightcloud.pdf    BC-88213       GBP     630.00  conf=1.0
FLAG bad_math.pdf       QF-104         USD     546.25  conf=0.8  subtotal + tax ≠ total (425.00+21.25≠546.25); due date before invoice date
OK   northwind.pdf      NW-2026-0412   USD   2,418.31  conf=1.0
```

## Hardening
The upload API rejects non-PDFs (415) and files over 15 MB (413), and processes each file in a temp directory. Line-item tables are detected by their header text, so column order doesn't matter.

## Extending
Scanned invoices: add an OCR pass (`ocrmypdf`) before `extract()`. Odd layouts: add a vendor-specific regex to `LABELS` or route low-confidence invoices to an LLM fallback.

## Tests
`pytest -q` runs 6 tests against generated sample invoices: field accuracy, GBP detection, bad-maths flagging, Excel export and API errors.
