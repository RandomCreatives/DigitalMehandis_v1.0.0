"""Parse bureau Direct Cost pages into item rows.

Pure line-based parser for the offline conversion tool
(``backend/tools/parse_direct_cost_pdf.py``). It expects OCR output that
preserves reading order per line — e.g. a PDF with a text layer produced by
ocrmypdf/Tesseract, or Tesseract stdout text — where each work item ends
with ``<unit> <rate>`` on the same logical line, e.g.:

    4.16.6 dia. 16 mm deformed Bars Super structure (Ethiopia) Grade-40 kg 4,173.49
    2.2.1 Bulk excavation in loose & dry soil to a depth not exceeding 1.5m m3 512.75

Descriptions may wrap over several lines until the unit+rate tail appears.
Callers must still validate the result (see ``direct_cost.validate_*``) and
spot-check against the source pages: OCR column association is the risky
step, never silently trusted.
"""

import re

ITEM_START_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)\s+(.*)$")
ROW_TAIL_RE = re.compile(
    r"\b(m²|m³|m2|m3|sqm|cum|kg|pcs|quintal|qtl|lsum|ls|ml|m|no|nr)\.?\s+"
    r"([\d,]+(?:\.\d{1,2})?)\s*$",
    re.IGNORECASE,
)

# Lines that are furniture, not work items.
_SKIP_PREFIXES = (
    "prepared by",
    "checked by",
    "approved by",
    "scanned with",
    "item no",
    "description",
    "unit rate",
    "direct cost",
    "quarter",
)


def _is_noise(line: str) -> bool:
    lowered = line.strip().lower()
    if not lowered:
        return True
    if lowered.startswith(_SKIP_PREFIXES):
        return True
    if re.fullmatch(r"[\d\s.,-]{1,6}", lowered):  # lone page numbers / rules
        return True
    return False


def parse_direct_cost_lines(lines: list[str]) -> tuple[list[dict], list[str]]:
    """Parse OCR/text lines into direct-cost item dicts.

    Returns ``(items, issues)`` where items are
    ``{item_code, description, unit, rate_per_unit}`` and issues describe
    rows that could not be completed (missing rate tail, trailing fragment).
    """
    items: list[dict] = []
    issues: list[str] = []
    current_code: str | None = None
    current_parts: list[str] = []

    def flush_unfinished(reason: str):
        nonlocal current_code, current_parts
        if current_code is not None:
            joined = " ".join(current_parts).strip()
            issues.append(f"{reason}: item {current_code} — {joined[:90]!r}")
        current_code = None
        current_parts = []

    for raw_line in lines:
        line = raw_line.strip()
        if _is_noise(line):
            continue

        start = ITEM_START_RE.match(line)
        if start and (current_code is None or current_code != start.group(1) or not _looks_like_tail(" ".join(current_parts))):
            # A new item code begins; any unfinished previous row is an issue
            # (often a section header with no rate — expected, but reported).
            if current_code is not None:
                flush_unfinished("Unparsed row (no unit/rate tail)")
            current_code = start.group(1)
            current_parts = [start.group(2).strip()]
        elif current_code is not None:
            current_parts.append(line)
        else:
            issues.append(f"Ignored text without item code: {line[:90]!r}")
            continue

        tail = ROW_TAIL_RE.search(" ".join(current_parts))
        if tail:
            joined = " ".join(current_parts)
            description = joined[: tail.start()].strip(" .-")
            rate_match = tail.group(2)
            try:
                rate = float(rate_match.replace(",", ""))
            except ValueError:
                issues.append(f"Unparsable rate for item {current_code}: {rate_match!r}")
                current_code = None
                current_parts = []
                continue
            if len(description) >= 3:
                items.append({
                    "item_code": current_code,
                    "description": description,
                    "unit": tail.group(1),
                    "rate_per_unit": rate,
                })
            else:
                issues.append(f"Item {current_code}: description too short after tail strip")
            current_code = None
            current_parts = []

    flush_unfinished("Trailing unparsed row")
    return items, issues


def _looks_like_tail(joined: str) -> bool:
    return bool(joined) and ROW_TAIL_RE.search(joined) is not None
