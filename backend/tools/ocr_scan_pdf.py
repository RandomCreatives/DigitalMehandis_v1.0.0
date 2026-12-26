#!/usr/bin/env python3
"""OCR a scanned (image-only) PDF into reading-order text lines.

Use when Tesseract/ocrmypdf is unavailable (e.g. sandboxed CI): renders each
page with PyMuPDF and OCRs it with RapidOCR (ONNX models bundled in the pip
package — no system packages needed). Detected word boxes are regrouped into
lines by vertical position, left-to-right, which preserves table rows well
enough for ``tools/parse_direct_cost_pdf.py --input-txt``.

Install (local machine or sandbox):
    pip install rapidocr-onnxruntime pymupdf opencv-python-headless

Usage:
    python tools/ocr_scan_pdf.py bureau-scan.pdf --out scan.ocr.txt [--dpi 200]

Output text is an intermediate artifact: feed it to the Direct Cost parser,
review the validation report, and spot-check rows against the PDF pages.
"""

import argparse
import sys
from pathlib import Path


def reconstruct_lines(result) -> list[str]:
    """Group RapidOCR boxes into lines: cluster by y-centre, sort by x."""
    if not result:
        return []
    boxes = []
    for box, text, _conf in result:
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        boxes.append((sum(ys) / len(ys), min(xs), text.strip()))
    boxes.sort(key=lambda b: b[0])

    rows: list[tuple[float, list[tuple[float, str]]]] = []
    for y, x, text in boxes:
        if rows and abs(y - rows[-1][0]) < 16:  # same printed line (≈200 dpi)
            rows[-1][1].append((x, text))
        else:
            rows.append((y, [(x, text)]))
    return [" ".join(t for _x, t in sorted(seg)) for _y, seg in rows]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args(argv)

    import numpy as np
    import pymupdf
    from rapidocr_onnxruntime import RapidOCR

    engine = RapidOCR()
    doc = pymupdf.open(args.pdf)
    all_lines: list[str] = []
    for index, page in enumerate(doc):
        pix = page.get_pixmap(dpi=args.dpi)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        if pix.n > 3:
            img = img[:, :, :3]
        result, _elapsed = engine(img)
        all_lines.extend(reconstruct_lines(result))
        all_lines.append("")  # page break: blank lines are parser noise
        if (index + 1) % 5 == 0 or index + 1 == doc.page_count:
            print(f"OCR page {index + 1}/{doc.page_count}", file=sys.stderr)

    args.out.write_text("\n".join(all_lines), encoding="utf-8")
    print(f"Wrote {args.out} ({len(all_lines)} lines from {doc.page_count} pages)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
