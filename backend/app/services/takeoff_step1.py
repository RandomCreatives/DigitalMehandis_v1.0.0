"""Step 1 proof — earthwork (BaTCoDA §02) dimension-paper calculator.

Proof-first (TAKEOFF_STRUCTURE §6): hand-fed dimensions in, dimension
lines out (Timising -> Dimension-with-considerations -> Squaring ->
Description+clause), reproducing real QS oracle targets BEFORE any
CAD-fed machinery. Angles covered:

- Ambaye (Set 2): bulk staging 1500 mm, topsoil, backfill strip,
  §02315 disposal identity BREAK (QS cart-away vs identity) — must flag.
- Yordanos (Set 3): bulk stages on working-space area; stage cells
  double-linked to two BOQ soil lines — must flag; pit block with blank
  counts — must flag, never compute silent 0.
- Dawit (Set 4): per-type pit lines with counts present — computes.

Rounding: 3dp per line in this proof (Ambaye style); office ROUND(..,2)
sheets (Sets 3–4) agree within 0.01 — tolerance is asserted in tests.
"""
from app.services.abstract_service import find_duplicate_links

STAGE_DEPTH = 1.5          # §023132 successive 1500 mm stages
PIT_WORKING = 0.25         # §023134 +250 mm/side pit/trench
BULK_WORKING_CAP = 0.5     # §023133 bulk working-space cap 500 mm/side


def _r3(x: float) -> float:
    return round(float(x), 3)


def line(timising, description, clause, unit, expression, quantity, flags=None, note=""):
    return {
        "timising": timising,
        "description": description,
        "clause": clause,
        "unit": unit,
        "expression": expression,
        "quantity": quantity,
        "flags": flags or [],
        "note": note,
    }


def clearance_line(area: float, timising="Site Plan"):
    return line(timising, "Site clearance (by area occupied)",
                "§023121", "m2", f"1 × {area}", _r3(area),
                note="measured by area; no working-space addition")


def topsoil_line(area: float, depth: float):
    return line("Site Plan", "Topsoil strip (200–300 mm spec)",
                "§023131", "m3", f"{area} × {depth}", _r3(area * depth))


def bulk_stage_lines(area_after_working: float, total_depth: float,
                     timising="Bulk excavation"):
    """Stage lines of §023132: successive 1500 mm stages, last partial."""
    lines, remaining, stage_no = [], total_depth, 1
    while remaining > 1e-9:
        d = min(STAGE_DEPTH, remaining)
        expr = f"{area_after_working} × {d}"
        lines.append(line(
            f"{timising} — stage {stage_no}",
            f"Bulk excavation, stage {stage_no} ({(stage_no-1)*1.5:.1f}–{stage_no*1.5:.1f} m band)",
            "§023132/§023133", "m3", expr, _r3(area_after_working * d),
            note=f"area incl. working space (cap +{BULK_WORKING_CAP} m/side, §023133)"))
        remaining -= d
        stage_no += 1
    return lines


def pit_line(mark: str, count, length: float, breadth: float, depth: float):
    """Isolated footing pit: (L+2×0.25)(B+2×0.25)×D per footing (§023134).

    count=None mirrors the Set 3 broken block: dims present, count blank.
    Must FLAG (MISSING_COUNT) — never emit a silent zero quantity.
    """
    flags = []
    if count is None:
        flags.append("MISSING_COUNT")
        qty = None
    else:
        qty = _r3(count * (length + 2 * PIT_WORKING) * (breadth + 2 * PIT_WORKING) * depth)
    expr = (f"{count} × ({length}+0.25+0.25) × ({breadth}+0.25+0.25) × {depth}"
            if count is not None else
            f"count MISSING × ({length}+0.25+0.25) × ({breadth}+0.25+0.25) × {depth}")
    return line(f"{mark} @ grids", f"Pit excavation — footing {mark}",
                "§023134", "m3", expr, qty, flags=flags,
                note="working space +250 mm/side shown in dims")


def pit_area_line(mark: str, count, plan_area: float, depth: float):
    """CAD-area style pit (Sets 3–4 QS habit): area × depth × count."""
    flags = []
    if count is None:
        flags.append("MISSING_COUNT")
        qty = None
    else:
        qty = _r3(count * plan_area * depth)
    return line(f"{mark}", f"Pit excavation — {mark} (CAD-area style)",
                "§023134", "m3", f"{count} × {plan_area} × {depth}", qty, flags=flags)


def strip_line(description: str, clause: str, unit: str, timising: str,
               factors: list[float], note=""):
    qty = 1.0
    for f in factors:
        qty *= float(f)
    expr = " × ".join(str(f) for f in factors)
    return line(timising, description, clause, unit, expr, _r3(qty), note=note)


def disposal_check(excavation_total: float, backfill: float,
                   cart_away_qs: float, stockpile_reused: float = 0.0,
                   tolerance: float = 0.01) -> dict:
    """§02315 identity: disposal = void − backfill − stockpiled/reused."""
    expected = _r3(excavation_total - backfill - stockpile_reused)
    delta = _r3(cart_away_qs - expected)
    flags = []
    if abs(delta) > tolerance:
        flags.append("IDENTITY_BREAK")
    return {
        "expected_disposal": expected,
        "qs_cart_away": cart_away_qs,
        "delta": delta,
        "flags": flags,
        "clause": "§02315",
    }


# ── Oracle fixtures (verbatim QS targets) ────────────────────────────────────

def ambaye_step1() -> dict:
    area, depth = 1277.94, 13.3
    bulk = bulk_stage_lines(area, depth)
    bulk_total = _r3(sum(l["quantity"] for l in bulk))
    topsoil = topsoil_line(area, 0.20)
    backfill = strip_line("Backfill around retaining walls (perimeter strip)",
                          "§023141", "m3", "Perimeter strip",
                          [154.54, 0.5, 14.8])
    lines = [clearance_line(area), topsoil, *bulk, backfill]
    disposal = disposal_check(_r3(bulk_total + topsoil["quantity"]),
                              backfill["quantity"], 17507.778)
    return {
        "oracle": "Set 2 — Ambaye (CAD test 003)",
        "lines": lines,
        "checks": {"disposal": disposal,
                   "bulk_total": bulk_total,
                   "excavation_plus_topsoil": _r3(bulk_total + topsoil["quantity"])},
    }


def yordanos_step1() -> dict:
    area_after_working, depth = 247.16, 3.3
    bulk = bulk_stage_lines(area_after_working, depth)
    # Set 3 BOQ links: C18 once, C22 twice, C26 twice (double-billed stages)
    links = {
        "Take off!C18": ["BoQ 1.021 ordinary ≤1500"],
        "Take off!C22": ["BoQ 1.022 soft ≤1500", "BoQ 1.024 ordinary ≤3000"],
        "Take off!C26": ["BoQ 1.027 ordinary ≤4500", "BoQ 1.029 hard ≤4500"],
    }
    pit = pit_line("F1", count=None, length=3.0, breadth=3.0, depth=1.25)
    lines = [clearance_line(281.17), *bulk, pit]
    return {
        "oracle": "Set 3 — Yordanos (CAD test 004)",
        "lines": lines,
        "checks": {
            "bulk_total": _r3(sum(l["quantity"] for l in bulk)),
            "duplicate_links": find_duplicate_links(links),
        },
    }


def dawit_step1() -> dict:
    bulk = bulk_stage_lines(130.6173246649, 3.0)
    pits = [
        pit_area_line("LM-1", 1, 41.0358270921, 0.95),
        pit_area_line("F1", 4, 15.0, 1.25),
        pit_area_line("STB-1", 2, 5.6609999472, 1.5),
    ]
    lines = [clearance_line(154.9470390851), *bulk, *pits]
    return {
        "oracle": "Set 4 — Dawit (CAD test 005)",
        "lines": lines,
        "checks": {"pit_total": _r3(sum(l["quantity"] for l in pits))},
    }


FIXTURES = {"ambaye": ambaye_step1, "yordanos": yordanos_step1, "dawit": dawit_step1}
