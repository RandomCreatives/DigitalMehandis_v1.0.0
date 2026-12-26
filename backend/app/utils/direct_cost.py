"""Government Direct Cost quarterly rate editions: validation + identity.

The Addis Ababa Design & Construction Works Bureau publishes quarterly
Direct Cost reports (item no | description | unit | ETB rate). Each quarterly
issue is imported into DM as a distinct, immutable *edition* of global rates
(project_id IS NULL):

- edition label: ``AA-DC 2019-Q1`` (Ethiopian calendar year + quarter)
- stored inside the existing ``rate_source`` field (no schema migration):
  ``Addis Ababa DC Bureau Direct Cost AA-DC 2019-Q1 | <source ref>``

Re-importing the same edition is idempotent: unchanged rows are skipped,
changed rows are updated and counted. New quarters create new rows — history
is never overwritten, which keeps price-trend analytics possible.
"""

import math
import re
from typing import Any

BUREAURATE_SOURCE_PREFIX = "Addis Ababa DC Bureau Direct Cost"
EDITION_RE = re.compile(r"(AA-DC \d{4}-Q[1-4])")
ITEM_CODE_RE = re.compile(r"^\d+(\.\d+)*$")

_UNIT_ALIASES = {
    "m": "m",
    "m1": "m",
    "ml": "m",  # OCR misread of linear "m" in bureau scans; book has no millilitre items
    "m2": "m²",
    "sqm": "m²",
    "sq.m": "m²",
    "m²": "m²",
    "m3": "m³",
    "cum": "m³",
    "m³": "m³",
    "kg": "kg",
    "pcs": "pcs",
    "pc": "pcs",
    "no": "pcs",
    "nr": "pcs",
    "nos": "pcs",
    "quintal": "quintal",
    "qt": "quintal",
    "qtl": "quintal",
    "tonne": "tonne",
    "ton": "tonne",
    "lsum": "lsum",
    "ls": "lsum",
    "item": "lsum",
    "day": "day",
    "hr": "hour",
    "hour": "hour",
    "month": "month",
}

KNOWN_UNITS = set(_UNIT_ALIASES.values())


def normalize_unit(raw: str) -> str:
    """Canonical DM unit for bureau/OCR unit spellings (m2, cum, Kg, QT…)."""
    key = str(raw or "").strip().lower().rstrip(".")
    return _UNIT_ALIASES.get(key, str(raw or "").strip())


def edition_label(year_ec: int, quarter: int) -> str:
    return f"AA-DC {int(year_ec)}-Q{int(quarter)}"


def rate_source_for(edition: str, source_document: str | None = None) -> str:
    source = f"{BUREAURATE_SOURCE_PREFIX} {edition}"
    if source_document:
        source += f" | {source_document}"
    return source[:255]


def parse_edition(rate_source: str | None) -> str | None:
    if not rate_source:
        return None
    match = EDITION_RE.search(rate_source)
    return match.group(1) if match else None


def validate_direct_cost_items(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Validate + normalize parsed direct-cost rows.

    Returns (valid_items, errors). Rules: bureau item code pattern,
    non-trivial description, known unit (normalized), positive finite rate,
    no duplicate item codes inside one payload.
    """
    valid: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set[str] = set()

    for index, raw in enumerate(items, 1):
        label = f"row {index} ({raw.get('item_code', '?')})"
        code = str(raw.get("item_code") or "").strip()
        description = str(raw.get("description") or "").strip()
        unit = normalize_unit(str(raw.get("unit") or ""))
        try:
            rate = float(raw.get("rate_per_unit"))
        except (TypeError, ValueError):
            errors.append(f"{label}: rate_per_unit is not a number")
            continue

        if not ITEM_CODE_RE.match(code):
            errors.append(f"{label}: invalid item code {code!r} (expected e.g. 4.16.6)")
            continue
        if code in seen:
            errors.append(f"{label}: duplicate item code in payload")
            continue
        if len(description) < 3:
            errors.append(f"{label}: description too short")
            continue
        if unit not in KNOWN_UNITS:
            errors.append(f"{label}: unknown unit {raw.get('unit')!r}")
            continue
        if not math.isfinite(rate) or rate <= 0:
            errors.append(f"{label}: rate must be a positive number")
            continue

        seen.add(code)
        valid.append({
            "item_code": code,
            "description": description,
            "unit": unit,
            "rate_per_unit": rate,
        })

    return valid, errors
