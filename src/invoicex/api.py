"""Upload invoices, get structured JSON; flagged invoices go to a review list."""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile

from .extract import extract

app = FastAPI(title="Invoice Extractor", version="1.0.0")
REVIEW: list[dict] = []
MAX_BYTES = 15 * 1024 * 1024


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/extract")
async def extract_endpoint(files: list[UploadFile] = File(...)) -> list[dict]:
    out = []
    for f in files:
        raw = await f.read()
        if len(raw) > MAX_BYTES:
            raise HTTPException(413, f"{f.filename} exceeds 15 MB")
        if not raw.startswith(b"%PDF"):
            raise HTTPException(415, f"{f.filename} is not a PDF")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / (f.filename or "upload.pdf")
            p.write_bytes(raw)
            inv = extract(p).to_dict()
        if inv["issues"]:
            REVIEW.append(inv)
        out.append(inv)
    return out


@app.get("/review")
def review() -> list[dict]:
    return REVIEW
