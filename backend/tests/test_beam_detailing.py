"""Tests for the Structural beam-detailing POC (clean-room implementation).

The worked example is computed by hand in the comments below, independently
of the implementation, so the expected values do not merely mirror the code.
"""
import io

import pytest
from ezdxf import read as dxf_read
from pydantic import ValidationError
from sqlalchemy import select
from uuid import uuid4

from app.schemas.bbs import BeamDetailingRequest
from app.utils.beam_detailing import detail_beam

EXAMPLE = {
    "member_name": "B1",
    "clear_span_m": 4.0,
    "width_mm": 250,
    "depth_mm": 500,
    "cover_mm": 40,
    "bottom_bar_diameter_mm": 16,
    "bottom_bar_count": 4,
    "top_bar_diameter_mm": 12,
    "top_bar_count": 2,
    "stirrup_diameter_mm": 8,
    "stirrup_spacing_mm": 200,
    "section": "SUPERSTRUCTURE",
    "standard": "EBCS_3",
}


def detail(**overrides):
    return detail_beam(BeamDetailingRequest(**{**EXAMPLE, **overrides}))


def test_hand_computed_beam_quantities():
    # Bottom 4Ø16, STRAIGHT: 4000 + 2*40 = 4080mm = 4.080m
    #   weight/unit = 4.080 * 1.578 = 6.438kg;  x4 = 25.752kg
    # Top 2Ø12: cutting 4.080m; 4.080 * 0.888 = 3.623kg;  x2 = 7.246kg
    # Links Ø8 @200, 50mm end inset: floor((4000-100)/200)+1 = 20 links
    #   centreline dims: (250-80-8)=162, (500-80-8)=412 -> perimeter 1148mm
    #   cutting = 1148 + 2 hooks*(10*8) - 4 bends*(2*8) = 1148+160-64 = 1244mm
    #   weight/unit = 1.244 * 0.395 = 0.491kg;  x20 = 9.820kg
    # Total = 25.752 + 7.246 + 9.820 = 42.818kg
    result = detail()
    lines = {line["role"]: line for line in result["lines"]}

    bottom = lines["BOTTOM"]
    assert bottom["cutting_length_m"] == 4.08
    assert bottom["weight_per_unit_kg"] == 6.438
    assert bottom["total_weight_kg"] == 25.752
    assert bottom["lap_length_mm"] == 800  # EBCS 50d

    top = lines["TOP"]
    assert top["cutting_length_m"] == 4.08
    assert top["total_weight_kg"] == 7.246

    stirrup = lines["STIRRUP"]
    assert stirrup["perimeter_mm"] == 1148
    assert stirrup["cutting_length_m"] == 1.244
    assert stirrup["quantity"] == 20
    assert stirrup["total_weight_kg"] == 9.82
    assert stirrup["lap_length_mm"] is None

    assert result["stirrup_count"] == 20
    assert result["stirrup_positions_mm"][0] == 50
    assert result["stirrup_positions_mm"][-1] == 3850
    assert result["total_weight_kg"] == 42.818
    assert result["warnings"] == []


def test_no_top_bars_and_warnings():
    result = detail(top_bar_count=0, stirrup_spacing_mm=400)
    assert [line["role"] for line in result["lines"]] == ["BOTTOM", "STIRRUP"]
    assert any("spacing" in w.lower() for w in result["warnings"])
    assert any("top bars" in w.lower() for w in result["warnings"])


def test_validation_rejects_impossible_geometry():
    with pytest.raises(ValidationError):
        detail(cover_mm=200)  # cover >= half of 250mm width
    with pytest.raises(ValidationError):
        # 4Ø25 cannot fit inside links across a 150mm wide beam at 40mm cover
        detail(width_mm=150, bottom_bar_diameter_mm=25, bottom_bar_count=4)
    with pytest.raises(ValidationError):
        detail(bottom_bar_diameter_mm=14)  # not in the supported diameter set
    with pytest.raises(ValidationError):
        detail(stirrup_spacing_mm=0)


def test_drawing_primitives_and_dxf():
    result = detail()
    prims = result["drawing"]["primitives"]
    assert any(p["type"] == "rect" and p["role"] == "BEAM" for p in prims)
    assert any(p["type"] == "text" and "B1" in (p["text"] or "") for p in prims)

    doc = dxf_read(io.StringIO(result["dxf_content"]))
    layers = {layer.dxf.name for layer in doc.layers}
    assert {"BEAM_SECTION", "REBAR_LONGITUDINAL", "STIRRUPS", "ANNOTATION"} <= layers
    msp = doc.modelspace()
    stirrup_entities = [e for e in msp if e.dxf.layer == "STIRRUPS"]
    # 20 elevation link lines (all sampled in) + 1 cross-section link rectangle
    assert len(stirrup_entities) >= 21
    texts = " ".join(e.dxf.text for e in msp.query("TEXT"))
    assert "B1 BEAM ELEVATION" in texts


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "beam@example.com",
        "password": "Password123!",
        "full_name": "Beam User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "beam@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def test_project(db_session, auth_header):
    from app.db.models import User

    res = await db_session.execute(select(User).where(User.email == "beam@example.com"))
    user = res.scalar_one()
    from app.db.models import Project

    project = Project(id=uuid4(), user_id=user.id, name="Beam Project", location="Addis Ababa")
    db_session.add(project)
    await db_session.commit()
    return project


@pytest.mark.asyncio
async def test_preview_save_and_sync_flow(client, auth_header, test_project, db_session):
    base = f"/api/v1/projects/{test_project.id}/bbs"

    # Preview persists nothing.
    resp = await client.post(f"{base}/beam-detailing/preview", json=EXAMPLE, headers=auth_header)
    assert resp.status_code == 200, resp.text
    assert resp.json()["total_weight_kg"] == 42.818
    bars_resp = await client.get(base, headers=auth_header)
    assert bars_resp.json() == []

    # Save creates one BBS bar per detailing line.
    resp = await client.post(f"{base}/beam-detailing", json=EXAMPLE, headers=auth_header)
    assert resp.status_code == 201, resp.text
    assert resp.json()["bars_created"] == 3
    bars = (await client.get(base, headers=auth_header)).json()
    assert len(bars) == 3
    assert {b["member_name"] for b in bars} == {"B1"}
    stirrup_bar = next(b for b in bars if b["bar_shape"] == "CLOSED_LINK")
    assert stirrup_bar["quantity"] == 20
    assert stirrup_bar["cutting_length_m"] == 1.244

    # Existing sync flow turns the beam steel into PENDING QS-review suggestions.
    sync = await client.post(
        f"{base}/sync-to-boq?section=SUPERSTRUCTURE", headers=auth_header
    )
    assert sync.status_code == 201, sync.text
    assert sync.json()["count"] == 3

    from app.db.models import SuggestedQuantity
    from app.db.models_phase2 import AuditLog

    res = await db_session.execute(
        select(SuggestedQuantity).where(SuggestedQuantity.project_id == test_project.id)
    )
    suggestions = res.scalars().all()
    assert len(suggestions) == 3
    assert all(s.status == "PENDING" and s.discipline == "STRUCTURAL" for s in suggestions)
    assert {s.description for s in suggestions} >= {
        "High yield deformed bar Ø16mm (from BBS)",
        "High yield deformed bar Ø12mm (from BBS)",
        "High yield deformed bar Ø8mm (from BBS)",
    }

    res = await db_session.execute(
        select(AuditLog).where(
            AuditLog.project_id == test_project.id,
            AuditLog.action == "BEAM_DETAILING_SAVED_TO_BBS",
        )
    )
    assert len(res.scalars().all()) == 1
