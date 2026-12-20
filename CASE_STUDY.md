# Case Study — Invoice Extractor

**Upwork job type:** PDF data extraction / invoice processing / AP automation
**Typical brief:** "Extract data from hundreds of supplier invoices (PDF) into Excel, including line items. It must be accurate."

## Problem
Finance teams re-key invoice data by hand. Generic PDF-to-Excel tools lose the table structure, and nobody checks whether the supplier's maths adds up.

## Solution
A pipeline and API that pulls header fields and line-item tables from invoice PDFs, then validates the arithmetic at three levels (line, subtotal, total) plus the date logic. Each invoice gets a confidence score, and exceptions go to a review queue, so a person only looks at what needs looking at.

## Engineering highlights
- `Decimal` money handling and credit-note sign conventions, so the figures are accounting-grade.
- Table detection by header text, which copes with varying column orders across vendors.
- Reproducible test fixtures: sample invoices are generated in code (reportlab), including a deliberately wrong one.

## Demo results
- 3 sample invoices: 2 extracted perfectly (confidence 1.0). The third was correctly flagged for a $100 total discrepancy and a due date before the invoice date.
- Excel output with summary and line-item sheets and exceptions highlighted.
- 6 automated tests.

## Stack
Python, pdfplumber, Decimal, openpyxl, FastAPI, reportlab (fixtures), Docker, GitHub Actions
