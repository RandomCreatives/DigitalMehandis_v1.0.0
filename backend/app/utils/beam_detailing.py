"""
Beam reinforcement detailing for the Structural section (clean-room POC).

This module was implemented independently for Digital Mehandis from the
product requirements for beam detailing (validated input -> cutting lengths
and weights -> BBS bars -> pending QS-review suggestions). It does not
contain or adapt any ET Detail code, assets, embedded data, or branding;
see docs/CODE_PROVENANCE.md and docs/ET_STRUCTURAL_REVIEW.md.

Scope and limitations (read before relying on output):
- Quantity detailing only. This is NOT structural design verification:
  bar sizes/counts are inputs chosen by the engineer/QS, never derived here.
- Longitudinal bars are modelled full-length top and bottom. Real beams may
  need curtailed/cranked bars, laps at supports, and anchorage detailing,
  which a QS must review before tender, fabrication, or construction use.
- Closed stirrup/link cutting length uses the documented assumptions in the
  constants below (centreline perimeter, 4 bends at the shared calculator's
  2d-per-bend deduction, two 10d hooks). Verify against the governing code
  and project specification.
"""

import io

import ezdxf

from app.core.constants import UNIT_WEIGHTS_KG_PER_M
from app.utils.bbs_calculator import BBSCalculator

# Documented detailing assumptions for this POC (not code-compliance claims).
END_INSET_MM = 50           # first/last link inset from each support face
HOOKS_PER_LINK = 2          # closed link end hooks
HOOK_LENGTH_FACTOR = 10     # hook allowance per hook, multiple of link diameter
BENDS_PER_LINK = 4          # rectangular closed link bends
STIRRUP_SPACING_WARNING_MM = 300
SPAN_DEPTH_WARNING_RATIO = 20

_DISCLAIMER = (
    "Preliminary quantity detailing only — not structural design verification. "
    "Independently check bar scheduling, laps, anchorage and code compliance "
    "before tender, fabrication, payment, or construction use."
)


def _sample_indices(count: int, max_items: int) -> list[int]:
    """Indices spread across range(count), for drawing only (never quantities)."""
    if count <= max_items:
        return list(range(count))
    step = (count - 1) / (max_items - 1)
    seen: list[int] = []
    for i in range(max_items):
        idx = round(i * step)
        if idx not in seen:
            seen.append(idx)
    return seen


def _spread_centres(count: int, low: float, high: float) -> list[float]:
    if count <= 1 or high <= low:
        return [(low + high) / 2] * max(count, 0)
    step = (high - low) / (count - 1)
    return [low + i * step for i in range(count)]


def _longitudinal_line(req, role: str, diameter_mm: int, count: int) -> dict:
    cutting_m = BBSCalculator.calculate_cutting_length(
        bar_shape="STRAIGHT",
        clear_length_m=float(req.clear_span_m),
        diameter_mm=diameter_mm,
        hook_length_mm=0,
        cover_deduction_mm=req.cover_mm,
    )
    weight_per_unit = BBSCalculator.calculate_weight(diameter_mm, cutting_m)
    return {
        "role": role,
        "bar_diameter_mm": diameter_mm,
        "quantity": count,
        "bar_shape": "STRAIGHT",
        "clear_length_m": round(float(req.clear_span_m), 3),
        "hook_length_mm": 0,
        "perimeter_mm": None,
        "cutting_length_m": cutting_m,
        "weight_per_unit_kg": weight_per_unit,
        "total_weight_kg": round(weight_per_unit * count, 3),
        "lap_length_mm": BBSCalculator.calculate_lap_length(diameter_mm, req.standard),
    }


def _stirrup_line(req, span_mm: float) -> tuple[dict, list[float], float]:
    """Closed-link quantities. Returns (line, link_positions_mm, perimeter_mm)."""
    width_cl = req.width_mm - 2 * req.cover_mm - req.stirrup_diameter_mm
    depth_cl = req.depth_mm - 2 * req.cover_mm - req.stirrup_diameter_mm
    perimeter_mm = 2 * (width_cl + depth_cl)
    hooks_mm = HOOKS_PER_LINK * HOOK_LENGTH_FACTOR * req.stirrup_diameter_mm

    cutting_m = BBSCalculator.calculate_cutting_length(
        bar_shape="CLOSED_LINK",
        clear_length_m=perimeter_mm / 1000,
        diameter_mm=req.stirrup_diameter_mm,
        hook_length_mm=hooks_mm,
        bend_count=BENDS_PER_LINK,
        cover_deduction_mm=0,
    )
    available_mm = span_mm - 2 * END_INSET_MM
    count = int(available_mm // req.stirrup_spacing_mm) + 1
    positions_mm = [END_INSET_MM + i * req.stirrup_spacing_mm for i in range(count)]
    weight_per_unit = BBSCalculator.calculate_weight(req.stirrup_diameter_mm, cutting_m)
    line = {
        "role": "STIRRUP",
        "bar_diameter_mm": req.stirrup_diameter_mm,
        "quantity": count,
        "bar_shape": "CLOSED_LINK",
        "clear_length_m": round(perimeter_mm / 1000, 3),
        "hook_length_mm": hooks_mm,
        "perimeter_mm": round(perimeter_mm, 3),
        "cutting_length_m": cutting_m,
        "weight_per_unit_kg": weight_per_unit,
        "total_weight_kg": round(weight_per_unit * count, 3),
        "lap_length_mm": None,
    }
    return line, positions_mm, perimeter_mm


def _warnings(req, span_mm: float) -> list[str]:
    warnings: list[str] = []
    if req.stirrup_spacing_mm > STIRRUP_SPACING_WARNING_MM:
        warnings.append(
            f"Link spacing {req.stirrup_spacing_mm} mm exceeds "
            f"{STIRRUP_SPACING_WARNING_MM} mm — confirm against the governing code."
        )
    if span_mm / req.depth_mm > SPAN_DEPTH_WARNING_RATIO:
        warnings.append(
            "Clear span/depth ratio exceeds "
            f"{SPAN_DEPTH_WARNING_RATIO} — check deflection/serviceability inputs with the designer."
        )
    if req.top_bar_count == 0:
        warnings.append(
            "No top bars specified — confirm support/hanging reinforcement requirements."
        )
    if req.cover_mm < 25:
        warnings.append(
            "Cover below 25 mm — confirm exposure, durability and fire requirements."
        )
    return warnings


def _drawing(req, span_mm: float, depth_mm: float, positions_mm: list[float]) -> dict:
    """Elevation schematic as typed primitives (rendered as real SVG elements
    by the frontend; never injected as HTML). Coordinates are viewBox units."""
    view_w, view_h = 960, 300
    margin_x, top_y = 60, 56
    scale = min(840 / span_mm, 150 / depth_mm) if span_mm > 0 and depth_mm > 0 else 0.1
    beam_w = span_mm * scale
    beam_h = max(depth_mm * scale, 18)
    x1, y1 = margin_x, top_y
    x2, y2 = x1 + beam_w, y1 + beam_h

    prims: list[dict] = [
        {"type": "rect", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "text": None, "role": "BEAM"},
        {"type": "text", "x1": margin_x, "y1": 32, "x2": None, "y2": None,
         "text": f"{req.member_name}  \u2014  {req.width_mm} \u00d7 {req.depth_mm} mm, "
                 f"clear span {float(req.clear_span_m):.2f} m (schematic elevation, not a design drawing)",
         "role": "ANNOTATION"},
    ]
    # Bottom longitudinal bars (near soffit) and top bars (near top face).
    bottom_y = y2 - max(5.0, (req.cover_mm + req.stirrup_diameter_mm) * scale)
    prims.append({"type": "line", "x1": x1, "y1": bottom_y, "x2": x2, "y2": bottom_y,
                  "text": None, "role": "LONGITUDINAL"})
    if req.top_bar_count > 0:
        top_y_bar = y1 + max(5.0, (req.cover_mm + req.stirrup_diameter_mm) * scale)
        prims.append({"type": "line", "x1": x1, "y1": top_y_bar, "x2": x2, "y2": top_y_bar,
                      "text": None, "role": "LONGITUDINAL"})
    # Link ticks along the elevation (sampled for legibility when numerous).
    for idx in _sample_indices(len(positions_mm), 25):
        x = x1 + positions_mm[idx] * scale
        prims.append({"type": "line", "x1": x, "y1": y1, "x2": x, "y2": y2,
                      "text": None, "role": "STIRRUP"})
    # Span dimension below the beam.
    dim_y = y2 + 24
    prims.append({"type": "line", "x1": x1, "y1": dim_y, "x2": x2, "y2": dim_y,
                  "text": None, "role": "ANNOTATION"})
    prims.append({"type": "line", "x1": x1, "y1": y1, "x2": x1, "y2": dim_y + 4,
                  "text": None, "role": "ANNOTATION"})
    prims.append({"type": "line", "x1": x2, "y1": y1, "x2": x2, "y2": dim_y + 4,
                  "text": None, "role": "ANNOTATION"})
    prims.append({"type": "text", "x1": (x1 + x2) / 2, "y1": dim_y + 18, "x2": None, "y2": None,
                  "text": f"{float(req.clear_span_m):.2f} m clear", "role": "ANNOTATION"})
    depth_text_x = x2 + 12
    if depth_text_x < view_w - 60:
        prims.append({"type": "text", "x1": depth_text_x, "y1": (y1 + y2) / 2, "x2": None, "y2": None,
                      "text": f"{req.depth_mm} mm", "role": "ANNOTATION"})
    return {"width": view_w, "height": view_h, "primitives": prims}


def _build_dxf(req, span_mm: float, positions_mm: list[float]) -> str:
    """Small ASCII DXF (mm): beam elevation + cross-section, for QS checking.
    Production drawings must still be independently checked and labelled."""
    doc = ezdxf.new("R2010")
    doc.layers.add("BEAM_SECTION", color=8)
    doc.layers.add("REBAR_LONGITUDINAL", color=1)
    doc.layers.add("STIRRUPS", color=5)
    doc.layers.add("ANNOTATION", color=7)
    msp = doc.modelspace()
    depth = float(req.depth_mm)
    width = float(req.width_mm)
    cover = float(req.cover_mm)
    stirrup_d = float(req.stirrup_diameter_mm)

    # Elevation outline.
    msp.add_lwpolyline(
        [(0, 0), (span_mm, 0), (span_mm, depth), (0, depth)],
        close=True, dxfattribs={"layer": "BEAM_SECTION"},
    )
    bottom_y = cover + stirrup_d + req.bottom_bar_diameter_mm / 2
    msp.add_line((0, bottom_y), (span_mm, bottom_y),
                 dxfattribs={"layer": "REBAR_LONGITUDINAL"})
    if req.top_bar_count > 0:
        top_y = depth - (cover + stirrup_d + req.top_bar_diameter_mm / 2)
        msp.add_line((0, top_y), (span_mm, top_y),
                     dxfattribs={"layer": "REBAR_LONGITUDINAL"})
    for idx in _sample_indices(len(positions_mm), 25):
        x = positions_mm[idx]
        msp.add_line((x, cover), (x, depth - cover),
                     dxfattribs={"layer": "STIRRUPS"})

    title = msp.add_text(
        f"{req.member_name} BEAM ELEVATION {req.width_mm}x{req.depth_mm} SPAN {float(req.clear_span_m):.2f}m (mm)",
        dxfattribs={"layer": "ANNOTATION", "height": 60},
    )
    title.dxf.insert = (0, depth + 120)

    # Cross-section to the right of the elevation.
    ox = span_mm + 500
    msp.add_lwpolyline(
        [(ox, 0), (ox + width, 0), (ox + width, depth), (ox, depth)],
        close=True, dxfattribs={"layer": "BEAM_SECTION"},
    )
    inset = cover
    msp.add_lwpolyline(
        [(ox + inset, inset), (ox + width - inset, inset),
         (ox + width - inset, depth - inset), (ox + inset, depth - inset)],
        close=True, dxfattribs={"layer": "STIRRUPS"},
    )
    inner_low = cover + stirrup_d + req.bottom_bar_diameter_mm / 2
    inner_high = width - cover - stirrup_d - req.bottom_bar_diameter_mm / 2
    bottom_cy = cover + stirrup_d + req.bottom_bar_diameter_mm / 2
    for cx in _spread_centres(req.bottom_bar_count, inner_low, inner_high):
        msp.add_circle((ox + cx, bottom_cy), req.bottom_bar_diameter_mm / 2,
                       dxfattribs={"layer": "REBAR_LONGITUDINAL"})
    if req.top_bar_count > 0:
        top_cy = depth - (cover + stirrup_d + req.top_bar_diameter_mm / 2)
        t_low = cover + stirrup_d + req.top_bar_diameter_mm / 2
        t_high = width - cover - stirrup_d - req.top_bar_diameter_mm / 2
        for cx in _spread_centres(req.top_bar_count, t_low, t_high):
            msp.add_circle((ox + cx, top_cy), req.top_bar_diameter_mm / 2,
                           dxfattribs={"layer": "REBAR_LONGITUDINAL"})
    label = msp.add_text(
        f"{req.member_name} CROSS-SECTION (mm) - PRELIMINARY, CHECK BEFORE USE",
        dxfattribs={"layer": "ANNOTATION", "height": 45},
    )
    label.dxf.insert = (ox, depth + 120)

    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue()


def detail_beam(req) -> dict:
    """Compute a validated beam detailing from a BeamDetailingRequest."""
    span_mm = float(req.clear_span_m) * 1000
    depth_mm = float(req.depth_mm)

    lines: list[dict] = [
        _longitudinal_line(req, "BOTTOM", req.bottom_bar_diameter_mm, req.bottom_bar_count)
    ]
    if req.top_bar_count > 0:
        lines.append(
            _longitudinal_line(req, "TOP", req.top_bar_diameter_mm, req.top_bar_count)
        )
    stirrup, positions_mm, _perimeter = _stirrup_line(req, span_mm)
    lines.append(stirrup)

    return {
        "member_name": req.member_name,
        "clear_span_m": round(float(req.clear_span_m), 3),
        "width_mm": req.width_mm,
        "depth_mm": req.depth_mm,
        "cover_mm": req.cover_mm,
        "section": req.section,
        "standard": req.standard,
        "lines": lines,
        "total_weight_kg": round(sum(line["total_weight_kg"] for line in lines), 3),
        "stirrup_count": stirrup["quantity"],
        "stirrup_positions_mm": [round(float(p), 3) for p in positions_mm],
        "warnings": _warnings(req, span_mm),
        "drawing": _drawing(req, span_mm, depth_mm, positions_mm),
        "dxf_content": _build_dxf(req, span_mm, positions_mm),
        "disclaimer": _DISCLAIMER,
    }
