"""Ethiopian-format Bar Bending Schedule presentation.

Takes enriched BBS rows (``BBSCalculator.enrich_bar`` output via the BBS
module's ``_enrich``) and arranges them the way Ethiopian consultants,
contractors, and steel suppliers expect on a bar bending schedule:

- rows grouped by section (SUBSTRUCTURE before SUPERSTRUCTURE), each group
  subtotalled;
- deterministic row order inside a group (member, diameter, mark);
- a summary by bar diameter (total quantity + total weight) for supplier
  ordering and BOQ cross-checking;
- a grand total weight.

This is presentation only: values are read from the rows, never recomputed
differently here, so the screen table, the API, and the Excel export always
agree with the authoritative BBS bars. (Table format follows the Ethiopian
industry layout also used by ET Detail; values remain DM-calculated.)
"""

from typing import Any

SECTION_ORDER = ["SUBSTRUCTURE", "SUPERSTRUCTURE"]


def _row_sort_key(row: dict) -> tuple:
    return (
        str(row.get("member_name") or "").lower(),
        int(row.get("bar_diameter_mm") or 0),
        str(row.get("bar_mark") or ""),
    )


def build_bbs_schedule(rows: list[dict]) -> dict[str, Any]:
    """Arrange enriched BBS rows into the Ethiopian-format schedule structure."""
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        section = str(row.get("section") or "SUPERSTRUCTURE").upper()
        grouped.setdefault(section, []).append(row)

    ordered_sections = [s for s in SECTION_ORDER if s in grouped]
    ordered_sections += sorted(s for s in grouped if s not in SECTION_ORDER)

    sections = []
    by_diameter: dict[int, dict[str, Any]] = {}
    grand_total_kg = 0.0
    total_qty = 0

    for section in ordered_sections:
        section_rows = sorted(grouped[section], key=_row_sort_key)
        subtotal_kg = 0.0
        section_qty = 0
        for row in section_rows:
            weight = float(row.get("total_weight_kg") or 0.0)
            qty = int(row.get("quantity") or 0)
            subtotal_kg += weight
            section_qty += qty

            diameter = int(row.get("bar_diameter_mm") or 0)
            entry = by_diameter.setdefault(
                diameter,
                {"diameter_mm": diameter, "total_qty": 0, "total_weight_kg": 0.0},
            )
            entry["total_qty"] += qty
            entry["total_weight_kg"] = round(entry["total_weight_kg"] + weight, 3)

        sections.append({
            "section": section,
            "rows": section_rows,
            "subtotal_kg": round(subtotal_kg, 3),
            "total_qty": section_qty,
        })
        grand_total_kg += subtotal_kg
        total_qty += section_qty

    return {
        "sections": sections,
        "by_diameter": [by_diameter[d] for d in sorted(by_diameter)],
        "grand_total_kg": round(grand_total_kg, 3),
        "total_qty": total_qty,
    }
