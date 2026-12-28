"""PR #93 — upload_metadata (Dev Concepts dialogue) drives the takeoff.

These tests prove the captured dialogue parameters actually shape the
generated quantities, rather than being stored and ignored.

Resolution order under test:
    explicit payload override  >  upload_metadata  >  hardcoded default
"""
import uuid

import pytest
from sqlalchemy import select

from app.db.models import Drawing, Project
from app.db.models_phase3 import DXFEntity, DXFLayer, QuantitySuggestion
from app.services.conversion_service import ConversionService


def _meta(**overrides) -> dict:
    base = {
        "discipline": "architectural",
        "sheet_subtype": "floor_plan",
        "level": {"name": "Ground Floor", "zone": "Block A", "clear_height_m": 3.0},
        "geometry_rules": {"units": "mm", "scale_ratio": 100},
        "defaults": {"standard": "MOWUD_ETH", "revision": "R01"},
        "layer_map": {"walls": ["A-WALL"]},
    }
    base.update(overrides)
    return base


async def _seed_drawing(db, project_id, *, wall_layers, block_layers=None, metadata=None):
    drawing = Drawing(
        id=uuid.uuid4(), project_id=project_id,
        filename="plan.dwg", file_path="/tmp/plan.dwg",
        category="ARCHITECTURAL",
        upload_metadata=metadata,
    )
    db.add(drawing)
    await db.flush()

    for layer_name, classification, entities in wall_layers:
        db.add(DXFLayer(
            drawing_id=drawing.id, layer_name=layer_name,
            classified_as=classification, confidence=0.9, is_ignored=False,
        ))
        for ent in entities:
            db.add(DXFEntity(
                drawing_id=drawing.id, layer_name=layer_name,
                entity_type=ent["type"], length=ent.get("length"),
                area=ent.get("area"), handle=ent.get("handle"),
            ))

    for block_name, classification, entities in (block_layers or []):
        db.add(__import__("app.db.models_phase3", fromlist=["DXFBlock"]).DXFBlock(
            drawing_id=drawing.id, block_name=block_name,
            classified_as=classification, confidence=0.9,
        ))
        for ent in entities:
            db.add(DXFEntity(
                drawing_id=drawing.id, block_name=block_name,
                entity_type="INSERT", handle=ent.get("handle"),
            ))

    await db.flush()
    return drawing


async def _run_conversion(db, project_id, drawing):
    return await ConversionService.process_drawing_to_suggestions(
        project_id=project_id, drawing_id=drawing.id, db=db,
    )


async def _suggestions(db, drawing_id):
    res = await db.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id)
    )
    return {s.task_label: s for s in res.scalars().all()}


# --- clear_height_m drives wall/column height -----------------------------

@pytest.mark.asyncio
async def test_clear_height_metadata_replaces_default(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(level={"name": "Ground Floor", "zone": "Block A",
                              "clear_height_m": 3.2}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 10000.0, "handle": "1"}])],
    )
    count = await _run_conversion(db_session, pid, drawing)
    assert count == 1

    s = await _suggestions(db_session, drawing.id)
    wall = s["HCB Wall (Auto)"]
    # mm → m: 10000/1000 = 10m length; × 3.2m clear height (not 3.0 default)
    assert wall.final_value == pytest.approx(32.0)
    assert wall.multiplier == pytest.approx(3.2)
    assert "3.2m" in wall.formula_applied


@pytest.mark.asyncio
async def test_explicit_multiplier_overrides_metadata(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(level={"name": "Ground Floor", "zone": "Block A",
                              "clear_height_m": 3.2}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 10000.0, "handle": "1"}])],
    )
    count = await ConversionService.process_drawing_to_suggestions(
        project_id=pid, drawing_id=drawing.id, db=db_session,
        multipliers={"wall_height": 2.5},
    )
    assert count == 1
    s = await _suggestions(db_session, drawing.id)
    # explicit 2.5 beats metadata 3.2
    assert s["HCB Wall (Auto)"].multiplier == pytest.approx(2.5)
    assert s["HCB Wall (Auto)"].final_value == pytest.approx(25.0)


# --- units: mm coordinates normalized to meters ---------------------------

@pytest.mark.asyncio
async def test_mm_units_normalize_to_meters(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(geometry_rules={"units": "mm", "scale_ratio": 100}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 5000.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    wall = s["HCB Wall (Auto)"]
    # 5000 mm → 5 m; × 3.0 m height = 15 m²
    assert wall.raw_value == pytest.approx(5.0)
    assert wall.final_value == pytest.approx(15.0)


@pytest.mark.asyncio
async def test_meter_units_keep_values(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(geometry_rules={"units": "m", "scale_ratio": 100}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 5.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    # 5 m stays 5 m; × 3.0 m = 15 m²
    assert s["HCB Wall (Auto)"].raw_value == pytest.approx(5.0)
    assert s["HCB Wall (Auto)"].final_value == pytest.approx(15.0)


# --- scale_ratio recorded in the formula -----------------------------------

@pytest.mark.asyncio
async def test_scale_ratio_recorded(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(geometry_rules={"units": "mm", "scale_ratio": 50}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 10000.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    assert "scale 1:50" in s["HCB Wall (Auto)"].formula_applied


@pytest.mark.asyncio
async def test_null_scale_records_calibrate_not_guess(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(geometry_rules={"units": "mm", "scale_ratio": None}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 10000.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    assert "(scale: calibrate)" in s["HCB Wall (Auto)"].formula_applied


# --- wall thickness + deduction rule recorded on the formula ---------------

@pytest.mark.asyncio
async def test_wall_thickness_and_deduction_recorded(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(geometry_rules={
            "units": "mm", "scale_ratio": 100, "default_wall_thickness_mm": 200,
            "opening_deduction_mode": "area_threshold", "deduction_min_area_m2": 0.5,
        }),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 10000.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    f = s["HCB Wall (Auto)"].formula_applied
    assert "wall thickness 200mm" in f
    assert "openings > 0.5m2 deducted" in f


# --- level/zone → boq_location on every line -----------------------------

@pytest.mark.asyncio
async def test_boq_location_from_level_zone(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(level={"name": "First Floor", "zone": "Zone B",
                              "clear_height_m": 3.0}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 1000.0, "handle": "1"}])],
        block_layers=[("DOOR", "DOOR", [{"handle": "10"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    for label in ("HCB Wall (Auto)", "Door (Auto)"):
        assert s[label].boq_location == "First Floor / Zone B"


@pytest.mark.asyncio
async def test_boq_location_defaults_to_general(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid,
        metadata=_meta(level={"name": "", "zone": "", "clear_height_m": 3.0}),
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 1000.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    assert s["HCB Wall (Auto)"].boq_location == "General"


# --- no metadata → hardcoded defaults, location General --------------------

@pytest.mark.asyncio
async def test_no_metadata_uses_hardcoded_defaults(db_session):
    pid = uuid.uuid4()
    drawing = await _seed_drawing(
        db_session, pid, metadata=None,
        wall_layers=[("A-WALL", "WALL", [{"type": "LINE", "length": 1000.0, "handle": "1"}])],
    )
    await _run_conversion(db_session, pid, drawing)
    s = await _suggestions(db_session, drawing.id)
    wall = s["HCB Wall (Auto)"]
    assert wall.multiplier == pytest.approx(3.0)
    assert wall.boq_location == "General"
