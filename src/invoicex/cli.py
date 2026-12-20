"""CLI: invoice-extractor ./invoices -o output/invoices.xlsx [--json]"""
import argparse
import json
from pathlib import Path

from .export import to_excel
from .extract import extract
from .samples import make_all


def main() -> None:
    ap = argparse.ArgumentParser(prog="invoice-extractor")
    ap.add_argument("folder", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("output/invoices.xlsx"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--make-samples", action="store_true", help="write demo PDFs into folder")
    a = ap.parse_args()
    if a.make_samples:
        make_all(a.folder)
    invs = [extract(p) for p in sorted(a.folder.glob("*.pdf"))]
    if a.json:
        print(json.dumps([i.to_dict() for i in invs], indent=2))
    to_excel(invs, a.out)
    for i in invs:
        status = "OK " if not i.issues else "FLAG"
        print(f"{status} {i.source:<18} {i.invoice_number or '?':<14} {i.currency} "
              f"{i.total or 0:>10,.2f}  conf={i.confidence}  {'; '.join(i.issues)}")
    print(f"→ {a.out}")


if __name__ == "__main__":
    main()
