"""Render stored DXF entities to an interactive SVG for the CAD 1.0 viewer.

Input is the persisted ``DXFEntity`` rows (geometry_json written by
``DXFEntityExtractor.extract_all_for_persistence``), so rendering never
re-reads the uploaded file — important on serverless/ephemeral filesystems.

Output SVG structure (frontend ``CadViewer`` relies on it):
- one ``<g data-layer="NAME">`` per layer for geometry (inside a Y-flipped
  group, since SVG y grows downward while DXF y grows upward) and a matching
  unflipped ``<g data-layer="NAME">`` for text (kept readable);
- every rendered element carries ``data-eid`` (entity id), ``data-type``,
  ``data-layer`` and optionally ``data-handle`` / ``data-text`` so clicks can
  be bound back to DM records (suggestions, BBS bars, ...).

Stored types without geometry (HATCH paths, ARC/ELLIPSE/SPLINE — the parser
does not persist their paths) are skipped and reported in meta.
"""

from typing import Any, Iterable
from xml.sax.saxutils import escape, quoteattr

RENDERABLE = {"LINE", "LWPOLYLINE", "POLYLINE", "CIRCLE", "TEXT", "MTEXT", "INSERT"}

_FONT_STACK = "'Noto Sans Ethiopic','Noto Sans','Segoe UI',Arial,sans-serif"


def _get(entity: Any, name: str, default=None):
    if isinstance(entity, dict):
        return entity.get(name, default)
    return getattr(entity, name, default)


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _fmt(v: float) -> str:
    return f"{v:.3f}"


def build_dxf_svg(entities: Iterable[Any]) -> tuple[str, dict]:
    """Build (svg_markup, meta) from DXFEntity-like rows.

    Raises ValueError when there is nothing renderable.
    """
    rows = list(entities)
    shapes: list[dict] = []   # geometry in flipped group
    texts: list[dict] = []    # text in unflipped group
    layers: dict[str, int] = {}
    skipped: dict[str, int] = {}
    xs: list[float] = []
    ys: list[float] = []

    for e in rows:
        etype = str(_get(e, "entity_type") or "").upper()
        layer = str(_get(e, "layer_name") or "0")
        geom = _get(e, "geometry_json") or {}
        if not isinstance(geom, dict):
            geom = {}
        base = {
            "eid": str(_get(e, "id")),
            "type": etype,
            "layer": layer,
            "handle": _get(e, "handle") or "",
            "text": _get(e, "text_content") or _get(e, "block_name") or "",
        }

        if etype == "LINE":
            s, en = geom.get("start") or [], geom.get("end") or []
            if len(s) < 2 or len(en) < 2:
                skipped[etype] = skipped.get(etype, 0) + 1
                continue
            x1, y1, x2, y2 = _num(s[0]), _num(s[1]), _num(en[0]), _num(en[1])
            shapes.append({**base, "kind": "line", "p": (x1, y1, x2, y2)})
            xs += [x1, x2]; ys += [y1, y2]
        elif etype in ("LWPOLYLINE", "POLYLINE"):
            pts = [(_num(p[0]), _num(p[1])) for p in (geom.get("points") or []) if isinstance(p, (list, tuple)) and len(p) >= 2]
            if len(pts) < 2:
                skipped[etype] = skipped.get(etype, 0) + 1
                continue
            shapes.append({**base, "kind": "polyline", "pts": pts, "closed": bool(geom.get("is_closed"))})
            xs += [p[0] for p in pts]; ys += [p[1] for p in pts]
        elif etype == "CIRCLE":
            c, r = geom.get("center") or [], max(_num(geom.get("radius")), 0.0)
            if len(c) < 2 or r == 0:
                skipped[etype] = skipped.get(etype, 0) + 1
                continue
            cx, cy = _num(c[0]), _num(c[1])
            shapes.append({**base, "kind": "circle", "p": (cx, cy, r)})
            xs += [cx - r, cx + r]; ys += [cy - r, cy + r]
        elif etype in ("TEXT", "MTEXT"):
            pos = geom.get("position") or _get(e, "position_x") is not None and [_get(e, "position_x"), _get(e, "position_y")] or []
            if len(pos) < 2 or not base["text"]:
                skipped[etype] = skipped.get(etype, 0) + 1
                continue
            x, y = _num(pos[0]), _num(pos[1])
            texts.append({**base, "kind": "text", "p": (x, y), "height": max(_num(geom.get("height"), 2.5), 0.1)})
            xs.append(x); ys.append(y)
        elif etype == "INSERT":
            pos = geom.get("position") or []
            if len(pos) < 2:
                skipped[etype] = skipped.get(etype, 0) + 1
                continue
            x, y = _num(pos[0]), _num(pos[1])
            shapes.append({**base, "kind": "insert", "p": (x, y)})
            texts.append({**base, "kind": "label", "p": (x, y)})
            xs.append(x); ys.append(y)
        else:
            skipped[etype or "UNKNOWN"] = skipped.get(etype or "UNKNOWN", 0) + 1
            continue
        layers[layer] = layers.get(layer, 0) + 1

    if not xs or not ys or (not shapes and not texts):
        raise ValueError("No renderable DXF entities (drawing not processed yet, or only unsupported entity types stored)")

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    width = max(max_x - min_x, 1e-6)
    height = max(max_y - min_y, 1e-6)
    # 1.5% margin so geometry is not clipped by the viewBox edge
    pad_x, pad_y = width * 0.015, height * 0.015
    min_x -= pad_x; max_x += pad_x; min_y -= pad_y; max_y += pad_y
    width = max_x - min_x; height = max_y - min_y
    flip = min_y + max_y  # translate(0, flip) scale(1,-1) maps y -> flip - y
    marker_r = max(width, height) * 0.006

    def attrs(d: dict) -> str:
        out = f' data-eid={quoteattr(d["eid"])} data-type={quoteattr(d["type"])} data-layer={quoteattr(d["layer"])} class="ent"'
        if d["handle"]:
            out += f' data-handle={quoteattr(str(d["handle"]))}'
        if d["text"]:
            out += f' data-text={quoteattr(str(d["text"]))}'
        return out

    def shape_markup(d: dict) -> str:
        if d["kind"] == "line":
            x1, y1, x2, y2 = d["p"]
            return f'<line{attrs(d)} x1="{_fmt(x1)}" y1="{_fmt(y1)}" x2="{_fmt(x2)}" y2="{_fmt(y2)}" vector-effect="non-scaling-stroke"/>'
        if d["kind"] == "polyline":
            pts = " ".join(f"{_fmt(x)},{_fmt(y)}" for x, y in d["pts"])
            tag = "polygon" if d["closed"] else "polyline"
            return f'<{tag}{attrs(d)} points="{pts}" vector-effect="non-scaling-stroke"/>'
        if d["kind"] == "circle":
            cx, cy, r = d["p"]
            return f'<circle{attrs(d)} cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="{_fmt(r)}" vector-effect="non-scaling-stroke"/>'
        # insert marker: small diamond at insertion point
        x, y = d["p"]
        r = marker_r
        pts = f"{_fmt(x)},{_fmt(y - r)} {_fmt(x + r)},{_fmt(y)} {_fmt(x)},{_fmt(y + r)} {_fmt(x - r)},{_fmt(y)}"
        return f'<polygon{attrs(d)} points="{pts}" vector-effect="non-scaling-stroke"/>'

    def text_markup(d: dict) -> str:
        x, y = d["p"]
        fy = flip - y
        if d["kind"] == "label":
            size = marker_r * 1.6
            return (f'<text{attrs(d)} x="{_fmt(x + marker_r * 1.4)}" y="{_fmt(fy)}" '
                    f'font-size="{_fmt(size)}">{escape(str(d["text"]))}</text>')
        size = d["height"]
        raw = str(d["text"]).replace("\\P", "\n").replace("\\p", "\n")
        lines = [ln for ln in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        tspans = "".join(
            f'<tspan x="{_fmt(x)}" dy="{_fmt(0 if i == 0 else size * 1.25)}">{escape(ln)}</tspan>'
            for i, ln in enumerate(lines) if ln.strip()
        ) or f'<tspan x="{_fmt(x)}" dy="0">{escape(str(d["text"]))}</tspan>'
        return f'<text{attrs(d)} x="{_fmt(x)}" y="{_fmt(fy)}" font-size="{_fmt(size)}">{tspans}</text>'

    def grouped(items: list[dict], renderer) -> str:
        by_layer: dict[str, list[dict]] = {}
        for d in items:
            by_layer.setdefault(d["layer"], []).append(d)
        return "".join(
            f'<g data-layer={quoteattr(name)}>' + "".join(renderer(d) for d in ds) + "</g>"
            for name, ds in by_layer.items()
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="dm-cad-svg" '
        f'viewBox="{_fmt(min_x)} {_fmt(min_y)} {_fmt(width)} {_fmt(height)}" preserveAspectRatio="xMidYMid meet">'
        f"<style>.dm-cad-svg .ent{{fill:none;stroke:#243044;stroke-width:1.1}}"
        f".dm-cad-svg text.ent{{fill:#111827;stroke:none;font-family:{_FONT_STACK}}}</style>"
        f'<rect x="{_fmt(min_x)}" y="{_fmt(min_y)}" width="{_fmt(width)}" height="{_fmt(height)}" fill="#ffffff"/>'
        f'<g transform="translate(0 {_fmt(flip)}) scale(1 -1)">{grouped(shapes, shape_markup)}</g>'
        f"{grouped(texts, text_markup)}"
        "</svg>"
    )
    meta = {
        "viewbox": {"min_x": min_x, "min_y": min_y, "max_x": max_x, "max_y": max_y},
        "layers": [{"name": name, "count": count} for name, count in sorted(layers.items())],
        "entity_count": len(rows),
        "rendered_count": len(shapes) + len(texts),
        "skipped": skipped,
    }
    return svg, meta
