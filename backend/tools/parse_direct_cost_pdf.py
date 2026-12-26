#!/usr/bin/env python3
"""Offline Direct Cost PDF -> validated JSON converter (run locally, not on server).

The bureau quarterly PDFs are CamScanner image scans. Convert one first to a
text-layer PDF with ocrmypdf (Tesseract), e.g.:

    ocrmypdf --deskew --clean paper-scan.pdf paper-ocr.pdf

then run:

    python -m tools.parse_direct_cost_pdf paper-ocr.pdf \
        --year-ec 2019 --quarter 1 \
        --source-document "Drive:2019 1st Direct Cost.pdf (id ...)" \
        --out aa-dc-2019-q1.json

Or parse plain OCR text directly (e.g. Tesseract stdout / Google Doc export
with --input-txt). Output JSON matches the system import endpoint
(POST /rates/import-direct-cost). Always review the printed validation
summary and spot-check rows against the PDF pages before importing.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.utils.direct_cost import validate_direct_cost_items  # noqa: E402
from app.utils.direct_cost_parser import parse_direct_cost_lines  # noqa: E402


def extract_pdf_lines(pdf_path: Path) -> list[str]:
    import pdfplumber  # local tool only; not in the serverless bundle

    lines: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            lines.extend(text.splitlines())
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="OCR'd PDF (text layer) or .txt OCR output")
    parser.add_argument("--year-ec", type=int, required=True, help="Ethiopian calendar year, e.g. 2019")
    parser.add_argument("--quarter", type=int, required=True, choices=[1, 2, 3, 4])
    parser.add_argument("--source-document", default=None, help="Drive link/id or file name for provenance")
    parser.add_argument("--region", default="Addis Ababa")
    parser.add_argument("--input-txt", action="store_true", help="Treat input as plain OCR text, not PDF")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path")
    args = parser.parse_args(argv)

    if args.input_txt or args.input.suffix.lower() == ".txt":
        lines = args.input.read_text(encoding="utf-8", errors="replace").splitlines()
    else:
        lines = extract_pdf_lines(args.input)
        if sum(len(l) for l in lines) < 1000:
            print(
                "WARNING: almost no embedded text found — this looks like a scanned-image PDF.\n"
                "Run ocrmypdf first, or use --input-txt with Tesseract/Google-Doc OCR text.",
                file=sys.stderr,
            )
            return 2

    items, issues = parse_direct_cost_lines(lines)
    valid, errors = validate_direct_cost_items(items)

    payload = {
        "year_ec": args.year_ec,
        "quarter": args.quarter,
        "source_document": args.source_document,
        "region": args.region,
        "items": valid,
    }
    out = args.out or Path(f"aa-dc-{args.year_ec}-q{args.quarter}.json")
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Parsed rows: {len(items)} | valid: {len(valid)} | validation errors: {len(errors)} | parse issues: {len(issues)}")
    for issue in (issues + errors)[:25]:
        print(f"  ! {issue}")
    if len(issues) + len(errors) > 25:
        print(f"  ! … and {len(issues) + len(errors) - 25} more (see JSON/import report)")
    print(f"Wrote {out} — spot-check against PDF pages before importing via POST /rates/import-direct-cost")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
