"""In-Browser CAD 1.0: DXFEntity -> SVG builder (pure function)."""

from types import SimpleNamespace

import pytest

from app.utils.dxf_svg import build_dxf_svg


def ent(id_, etype, layer, geom, text=None, block=None, handle="H1"):
    return SimpleNamespace(
        id=id_, entity_type=etype, layer_name=layer, geometry_json=geom,
        text_content=text, block_name=block, handle=handle,
        position_x=None, position_y=None,
    )


FIXTURE = [
    ent("e1", "LINE", "A-WALL", {"start": [0, 0], "end": [100, 0]}),
    ent("e2", "CIRCLE", "A-COLS", {"center": [50, 50], "radius": 10}),
    ent("e3", "LWPOLYLINE", "A-WALL", {"points": [[0, 0], [10, 0], [10, 10], [0, 10]], "is_closed": True}),
    ent("e4", "TEXT", "A-ANNO", {"position": [10, 20], "height": 25}, text="Grid A ጠቅታ"),
    ent("e5", "INSERT", "A-DOOR", {"position": [5, 5], "rotation": 0}, block="DOOR1"),
    ent("e6", "HATCH", "A-WALL", {}),
    ent("e7", "ARC", "A-WALL", {}),
]


def test_builds_grouped_svg_with_ids():
    svg, meta = build_dxf_svg(FIXTURE)
    assert svg.startswith("<svg")
    assert 'data-layer="A-WALL"' in svg
    assert 'data-layer="A-COLS"' in svg
    assert 'data-eid="e1"' in svg and 'data-type="LINE"' in svg
    assert "<polygon" in svg  # closed polyline + insert marker
    assert "DOOR1" in svg     # insert label
    assert "Grid A ጠቅታ" in svg  # Amharic text preserved
    assert meta["entity_count"] == 7
    assert meta["skipped"] == {"HATCH": 1, "ARC": 1}
    layers = {l["name"]: l["count"] for l in meta["layers"]}
    assert layers == {"A-WALL": 2, "A-COLS": 1, "A-ANNO": 1, "A-DOOR": 1}
    # insert renders marker + label = 2 elements; total rendered = 5 shapes/texts(job) +label
    assert meta["rendered_count"] == 6


def test_text_y_is_flipped_into_svg_space():
    svg, meta = build_dxf_svg(FIXTURE)
    vb = meta["viewbox"]
    expected_y = f"{vb['min_y'] + vb['max_y'] - 20:.3f}"
    assert f'y="{expected_y}"' in svg


def test_accepts_dict_rows():
    rows = [{
        "id": "d1", "entity_type": "LINE", "layer_name": "0",
        "geometry_json": {"start": [0, 0], "end": [5, 5]},
        "text_content": None, "block_name": None, "handle": "AB",
        "position_x": None, "position_y": None,
    }]
    svg, meta = build_dxf_svg(rows)
    assert 'data-eid="d1"' in svg
    assert meta["layers"] == [{"name": "0", "count": 1}]


def test_empty_raises():
    with pytest.raises(ValueError):
        build_dxf_svg([])
    with pytest.raises(ValueError):
        build_dxf_svg([ent("x", "HATCH", "L", {})])
