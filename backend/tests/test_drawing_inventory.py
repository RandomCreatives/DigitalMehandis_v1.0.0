"""Drawing element inventory — discipline differentiation + element census."""
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.services.inventory_service import analyze_drawing, _detect_discipline
from app.db.models import Drawing, Project, User
from app.db.models_phase3 import DXFBlock, DXFEntity, DXFLayer


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "inventory@example.com",
        "password": "Password123!",
        "full_name": "Inventory User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "inventory@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def seeded(db_session, auth_header):
    res = await db_session.execute(
        select(User).where(User.email == "inventory@example.com"))
    user = res.scalar_one()
    project = Project(id=uuid4(), user_id=user.id, name="Inv Project",
                      location="Addis Ababa")
    db_session.add(project)
    await db_session.flush()
    return project, user


def _add_dxf_data(db_session, drawing, layer_names, block_summary, texts=()):
    for name in layer_names:
        db_session.add(DXFLayer(drawing_id=drawing.id, layer_name=name,
                               entity_count=10, classified_as="X"))
    for bname, count in block_summary.items():
        db_session.add(DXFBlock(drawing_id=drawing.id, block_name=bname, count=count))
    for i, t in enumerate(texts):
        db_session.add(DXFEntity(
            drawing_id=drawing.id, layer_name="TEXT", entity_type="MTEXT",
            text_content=t, geometry_json=None))


def test_detect_discipline_structural():
    d = _detect_discipline("ST_01.dwg", "STRUCTURAL",
                           "STRUCTURAL PLAN — FOUNDATIONS, COLUMN PLAN",
                           ["COLUMN", "BEAM", "FOUNDATION"], ["COL-1"])
    assert d["discipline"] == "STRUCTURAL"
    assert d["confidence"] > 0.5


def test_detect_discipline_architectural():
    d = _detect_discipline("AR_plan.dwg", "ARCHITECTURAL",
                           "ARCHITECTURAL FLOOR PLAN",
                           ["WALL", "WINDOW", "DOOR"], ["DOOR-1"])
    assert d["discipline"] == "ARCHITECTURAL"


def test_detect_discipline_content_beats_filename():
    # Filename says AR, content is structural → content wins.
    d = _detect_discipline("AR_file.dwg", "ARCHITECTURAL", None,
                           ["COLUMN", "BEAM", "SLAB", "FOUNDATION"], ["FOOTING-1"])
    assert d["discipline"] == "STRUCTURAL"


@pytest.mark.asyncio
async def test_analyze_structural_census(db_session, seeded):
    project, _ = seeded
    drawing = Drawing(id=uuid4(), project_id=project.id, filename="ST_building.dwg",
                      file_path="/tmp/st.dwg", category="STRUCTURAL",
                      title_block_text="STRUCTURAL PLAN — COLUMN PLAN")
    db_session.add(drawing)
    await db_session.flush()
    _add_dxf_data(
        db_session, drawing,
        layer_names=["COLUMN", "BEAM", "SLAB", "FOUNDATION", "SHEARWALL", "STAIR"],
        block_summary={"COLUMN": 12, "BEAM": 8, "FOUNDATION_PAD": 6,
                       "SLAB": 3, "SHEAR_WALL": 2, "STAIR": 1},
        texts=["G+1", "G+2", "ROOF"])
    await db_session.commit()

    inventory = await analyze_drawing(drawing, db_session)
    assert inventory["discipline"] == "STRUCTURAL"
    assert inventory["elements"]["columns"]["count"] == 12
    assert inventory["elements"]["beams"]["count"] == 8
    assert inventory["elements"]["foundation_pads"]["count"] == 6
    assert inventory["elements"]["slabs"]["count"] == 3
    assert inventory["elements"]["shear_walls"]["count"] == 2
    assert inventory["elements"]["staircases"]["count"] == 1
    assert "G+1" in inventory["levels_detected"]
    assert "ROOF" in inventory["levels_detected"]


@pytest.mark.asyncio
async def test_analyze_architectural_census(db_session, seeded):
    project, _ = seeded
    drawing = Drawing(id=uuid4(), project_id=project.id, filename="AR_plan.dwg",
                      file_path="/tmp/ar.dwg", category="ARCHITECTURAL",
                      title_block_text="ARCHITECTURAL FLOOR PLAN")
    db_session.add(drawing)
    await db_session.flush()
    _add_dxf_data(
        db_session, drawing,
        layer_names=["EXT_WALL", "INT_WALL", "WINDOW", "DOOR", "ROOM"],
        block_summary={"WIN-1": 14, "DOOR-1": 9, "ROOM": 6},
        texts=["R1", "R2", "W1", "W2", "D1"])
    await db_session.commit()

    inventory = await analyze_drawing(drawing, db_session)
    assert inventory["discipline"] == "ARCHITECTURAL"
    assert inventory["elements"]["windows"]["count"] == 14
    assert inventory["elements"]["doors"]["count"] == 9
    assert inventory["elements"]["rooms"]["count"] == 6


@pytest.mark.asyncio
async def test_no_dxf_data_status(db_session, seeded):
    project, _ = seeded
    drawing = Drawing(id=uuid4(), project_id=project.id, filename="x.dwg",
                      file_path="/tmp/x.dwg")
    db_session.add(drawing)
    await db_session.commit()
    inventory = await analyze_drawing(drawing, db_session)
    assert inventory["status"] == "NO_DXF_DATA"


@pytest.mark.asyncio
async def test_inventory_endpoints(client, auth_header, seeded, db_session):
    project, user = seeded
    drawing = Drawing(id=uuid4(), project_id=project.id, filename="ST_01.dwg",
                      file_path="/tmp/st.dwg", category="STRUCTURAL")
    db_session.add(drawing)
    await db_session.flush()
    _add_dxf_data(
        db_session, drawing,
        layer_names=["COLUMN", "BEAM"],
        block_summary={"COLUMN": 10, "BEAM": 4})
    await db_session.commit()

    # Before analysis: NOT_ANALYZED
    resp = await client.get(
        f"/api/v1/projects/{project.id}/drawings/{drawing.id}/inventory",
        headers=auth_header)
    assert resp.status_code == 200
    assert resp.json()["status"] == "NOT_ANALYZED"

    # Run analysis
    resp = await client.post(
        f"/api/v1/projects/{project.id}/drawings/{drawing.id}/inventory/analyze",
        headers=auth_header)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["discipline"] == "STRUCTURAL"
    assert body["elements"]["columns"]["count"] == 10
    assert body["elements"]["beams"]["count"] == 4

    # Now stored
    resp = await client.get(
        f"/api/v1/projects/{project.id}/drawings/{drawing.id}/inventory",
        headers=auth_header)
    assert resp.json()["status"] == "COMPLETED"
    assert resp.json()["elements"]["columns"]["count"] == 10
