"""Drawing upload dialogue metadata (Dev Concepts) — captured on upload."""
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import Drawing, Project, User
from app.modules.drawings import _parse_upload_metadata


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "metadata@example.com",
        "password": "Password123!",
        "full_name": "Metadata User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "metadata@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def seeded(db_session, auth_header):
    res = await db_session.execute(
        select(User).where(User.email == "metadata@example.com"))
    user = res.scalar_one()
    project = Project(id=uuid4(), user_id=user.id, name="Metadata Project",
                      location="Addis Ababa")
    db_session.add(project)
    await db_session.commit()
    return project


def _dxf_bytes(size: int = 1000) -> bytes:
    return b"0\nSECTION\n2\nENTITIES\n" + b"x" * size


@pytest.mark.asyncio
async def test_parse_metadata_valid(seeded):
    raw = (
        '{"discipline":"architectural","sheet_subtype":"floor_plan",'
        '"level":{"name":"Ground Floor","zone":"Block A","clear_height_m":3.0},'
        '"geometry_rules":{"units":"mm","scale_ratio":100,'
        '"default_wall_thickness_mm":200,'
        '"opening_deduction_mode":"area_threshold","deduction_min_area_m2":0.5},'
        '"defaults":{"wall_material":"HCB_200","standard":"MOWUD_ETH","revision":"R01"},'
        '"layer_map":{"walls":["A-WALL"],"doors":["A-DOOR"]}}'
    )
    parsed = _parse_upload_metadata(raw)
    assert parsed is not None
    assert parsed["discipline"] == "architectural"
    assert parsed["sheet_subtype"] == "floor_plan"
    assert parsed["level"]["clear_height_m"] == 3.0
    assert parsed["geometry_rules"]["units"] == "mm"


@pytest.mark.asyncio
async def test_parse_metadata_strips_unknown_fields(seeded):
    raw = '{"discipline":"architectural","evil_field":"drop me"}'
    parsed = _parse_upload_metadata(raw)
    assert parsed == {"discipline": "architectural"}


@pytest.mark.asyncio
async def test_parse_metadata_malformed(seeded):
    assert _parse_upload_metadata("not json") is None
    assert _parse_upload_metadata("[1,2,3]") is None
    assert _parse_upload_metadata(None) is None


@pytest.mark.asyncio
async def test_upload_stores_metadata(client, auth_header, seeded, db_session):
    raw = (
        '{"discipline":"architectural","sheet_subtype":"floor_plan",'
        '"level":{"name":"Ground Floor","zone":"Block A","clear_height_m":3.0},'
        '"geometry_rules":{"units":"mm","scale_ratio":100},'
        '"defaults":{"standard":"MOWUD_ETH","revision":"R01"},'
        '"layer_map":{"walls":["A-WALL"]}}'
    )
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload",
        params={"category": "ARCHITECTURAL", "discipline": "ARCHITECTURAL"},
        files={"file": ("AR_plan.dwg", _dxf_bytes(), "application/octet-stream")},
        data={"metadata": raw},
        headers=auth_header,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["drawing"]["upload_metadata"]["sheet_subtype"] == "floor_plan"
    assert body["drawing"]["upload_metadata"]["level"]["name"] == "Ground Floor"

    res = await db_session.execute(
        select(Drawing).where(Drawing.project_id == seeded.id))
    drawing = res.scalar_one()
    assert drawing.upload_metadata["geometry_rules"]["scale_ratio"] == 100


@pytest.mark.asyncio
async def test_upload_without_metadata_ok(client, auth_header, seeded, db_session):
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload",
        params={"category": "STRUCTURAL", "discipline": "STRUCTURAL"},
        files={"file": ("ST_01.dwg", _dxf_bytes(), "application/octet-stream")},
        headers=auth_header,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["drawing"]["upload_metadata"] is None


@pytest.mark.asyncio
async def test_chunked_complete_stores_metadata(client, auth_header, seeded, db_session):
    raw = (
        '{"discipline":"structural","sheet_subtype":"foundation_plan",'
        '"level":{"name":"Basement","zone":"Zone A","clear_height_m":3.0},'
        '"geometry_rules":{"units":"mm","scale_ratio":100},'
        '"defaults":{"standard":"MOWUD_ETH","revision":"R01"},'
        '"layer_map":{"foundations":["S-FOUND"]}}'
    )
    session = "meta-session-0001"
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload-chunk",
        params={"session_id": session, "chunk_index": 0},
        files={"file": ("a.bin", b"chunk-bytes", "application/octet-stream")},
        headers=auth_header,
    )
    assert resp.status_code == 201

    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload-complete",
        params={
            "session_id": session,
            "filename": "ST_foundation.dwg",
            "category": "STRUCTURAL",
            "discipline": "STRUCTURAL",
            "metadata": raw,
        },
        headers=auth_header,
    )
    assert resp.status_code == 201, resp.text
    drawing_meta = resp.json()["drawing"]["upload_metadata"]
    assert drawing_meta["sheet_subtype"] == "foundation_plan"
    assert drawing_meta["level"]["name"] == "Basement"
