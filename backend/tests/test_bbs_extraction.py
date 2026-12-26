"""Regression tests for BBSExtractionService safety rules.

The previous MVP persisted BBSBar rows with bar_shape="00" and a fabricated
clear_length_m=3.0, which crashed BBSCalculator.enrich_bar and invented
quantities. Extraction must now only create trustworthy STRAIGHT bars from
longitudinal callouts with a derivable member length.
"""

from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import BBSBar, Drawing, Project, User
from app.db.models_phase3 import DXFEntity
from app.services.bbs_extraction_service import BBSExtractionService
from app.utils.bbs_calculator import BBSCalculator


# ── Pure parsing ──────────────────────────────────────────────────────────────

def test_parse_count_diameter_callout():
    assert BBSExtractionService._parse_callout("4Y16") == {
        "kind": "longitudinal", "count": 4, "diameter": 16,
    }
    assert BBSExtractionService._parse_callout("2T12")["diameter"] == 12


def test_parse_autocad_diameter_code():
    assert BBSExtractionService._parse_callout("4%%c16") == {
        "kind": "longitudinal", "count": 4, "diameter": 16,
    }


def test_parse_link_spacing_callout_is_not_longitudinal():
    parsed = BBSExtractionService._parse_callout("Y8@150")
    assert parsed["kind"] == "link"
    assert parsed["diameter"] == 8
    assert parsed["spacing"] == 150


def test_parse_diameter_only_callout_has_unknown_count():
    parsed = BBSExtractionService._parse_callout("Ø12")
    assert parsed["kind"] == "longitudinal"
    assert parsed["count"] is None
    assert parsed["diameter"] == 12


def test_parse_non_callout_text():
    assert BBSExtractionService._parse_callout("BEAM B1") is None
    assert BBSExtractionService._parse_callout("") is None


# ── Member length derivation ──────────────────────────────────────────────────

def _member(points, is_closed=False, length=None):
    return DXFEntity(
        drawing_id=uuid4(),
        entity_type="LWPOLYLINE",
        layer_name="BEAM",
        geometry_json={"points": points, "is_closed": is_closed},
        length=length,
    )


def test_member_length_open_polyline_in_metres():
    member = _member([(0, 0), (4000, 0)])
    assert BBSExtractionService._member_length_m(member) == 4.0


def test_member_length_closed_outline_uses_longest_edge_not_perimeter():
    member = _member([(0, 0), (4000, 0), (4000, 250), (0, 250)], is_closed=True)
    assert BBSExtractionService._member_length_m(member) == 4.0


def test_member_length_missing_geometry_is_none():
    assert BBSExtractionService._member_length_m(_member([])) is None
    assert BBSExtractionService._member_length_m(None) is None


def test_member_length_implausible_is_none():
    # 50 drawing units assumed mm -> 0.05 m, below minimum clear length
    assert BBSExtractionService._member_length_m(_member([(0, 0), (50, 0)])) is None


# ── DB integration ────────────────────────────────────────────────────────────

@pytest.fixture
async def drawing_with_callouts(db_session):
    user = User(email="extract@example.com", password_hash="x", full_name="Extract User")
    db_session.add(user)
    await db_session.flush()

    project = Project(id=uuid4(), user_id=user.id, name="Extraction Project", location="Addis Ababa")
    db_session.add(project)
    await db_session.flush()

    drawing = Drawing(
        id=uuid4(), project_id=project.id,
        filename="structural.dxf", file_path="structural.dxf",
    )
    db_session.add(drawing)
    await db_session.flush()

    # Beam member: closed rectangle 4000 x 250 (mm assumed)
    db_session.add(DXFEntity(
        drawing_id=drawing.id, entity_type="LWPOLYLINE", layer_name="S-BEAM",
        geometry_json={"points": [[0, 0], [4000, 0], [4000, 250], [0, 250]], "is_closed": True},
        length=8500.0, position_x=0.0, position_y=0.0, handle="BEAM1",
    ))
    # Longitudinal callout near the beam
    db_session.add(DXFEntity(
        drawing_id=drawing.id, entity_type="TEXT", layer_name="S-BEAM-TEXT",
        text_content="4Y16", position_x=100.0, position_y=300.0, handle="TXT1",
    ))
    # Link callout — must be skipped for now (needs detailing step)
    db_session.add(DXFEntity(
        drawing_id=drawing.id, entity_type="TEXT", layer_name="S-BEAM-TEXT",
        text_content="Y8@200", position_x=200.0, position_y=300.0, handle="TXT2",
    ))
    # Diameter-only callout — count unknown, must be skipped
    db_session.add(DXFEntity(
        drawing_id=drawing.id, entity_type="TEXT", layer_name="S-BEAM-TEXT",
        text_content="Ø12", position_x=300.0, position_y=300.0, handle="TXT3",
    ))
    await db_session.commit()
    return project, drawing


@pytest.mark.asyncio
async def test_extract_bbs_creates_only_valid_straight_bars(drawing_with_callouts, db_session):
    project, drawing = drawing_with_callouts

    created = await BBSExtractionService.extract_bbs_from_drawing(drawing.id, project.id, db_session)
    assert created == 1

    bars = (await db_session.execute(
        select(BBSBar).where(BBSBar.project_id == project.id)
    )).scalars().all()
    assert len(bars) == 1

    bar = bars[0]
    assert bar.bar_shape == "STRAIGHT"  # never the old "00"
    assert bar.bar_diameter_mm == 16
    assert bar.quantity == 4
    assert bar.clear_length_m == 4.0  # longest edge of the closed outline, /1000

    # The enriched BBS read path must not crash on extracted bars.
    enriched = BBSCalculator.enrich_bar({
        "bar_shape": bar.bar_shape,
        "clear_length_m": float(bar.clear_length_m),
        "bar_diameter_mm": bar.bar_diameter_mm,
        "hook_length_mm": bar.hook_length_mm or 0,
        "cover_top_mm": bar.cover_top_mm or 50,
        "cover_bottom_mm": bar.cover_bottom_mm or 50,
        "quantity": bar.quantity,
    })
    assert enriched["total_weight_kg"] > 0
