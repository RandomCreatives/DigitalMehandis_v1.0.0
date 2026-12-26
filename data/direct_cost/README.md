# Direct Cost parsed editions — source of truth

Master copies of parsed Addis Ababa Bureau *Direct Cost* quarterly editions,
produced by `backend/tools/ocr_scan_pdf.py` → `backend/tools/parse_direct_cost_pdf.py`
from the scanned PDFs in Google Drive folder “Cost Data” (KB-D01).

| File | Contents |
|---|---|
| `aa-dc-2019-q1.json` | 2019 Q1 (EC) — 765 valid rows, import payload shape for `POST /rates/import-direct-cost` |
| `aa-dc-2019-q1.report.txt` | Parse/validation report: flagged rows for QS spot-check |

## Fix loop (QS checking in the Cost Data tab)

1. QS compares the app tab (grouped by bureau section §) against the PDF, section by section.
2. Corrections are reported (e.g. “item 4.2.1 should be 18,139.19”) and applied **here first**.
3. Re-sync the tab copy and re-import the edition:

```bash
cp data/direct_cost/aa-dc-<year>-q<n>.json frontend/public/cost-data/
# then POST the same JSON to /rates/import-direct-cost (ADMIN) — idempotent per edition
```

Never edit `frontend/public/cost-data/` copies directly; they are generated from this folder.
Flagged-row additions (from each `*.report.txt`) get appended to the edition JSON before re-import.
