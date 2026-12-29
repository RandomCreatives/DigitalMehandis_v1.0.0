"""Upload → Define Parameter → Import & Extract flow (wizard).

The upload wizard stores a drawing first (auto_process=false), lets the QS
define parameters (PUT /metadata), then runs extraction on demand
(POST /extract). These tests prove each stage: store-only upload does not
extract, metadata is persisted, and extract runs the full DXF pipeline with
the defined parameters.
"""
import json
import uuid

import ezdxf
import pytest
from sqlalchemy import select

from app.db.models import Drawing, Project, User
from app.db.models_phase3 import DXFAnalysisJob, QuantitySuggestion


@pytest.fixture
async def auth(client, db_session):
    email = f"wizard{uuid.uuid4().hex[:8]}@example.com"
    await client.post("/api/v1/auth/register", json={
        "email": email, "password": "Password123!", "full_name": "Wizard User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": email, "password": "Password123!",
    })
    res = await db_session.execute(select(User).where(User.email == email))
    user = res.scalar_one()
    return {
        "header": {"Authorization": f"Bearer {resp.json()['access_token']}"},
        "user": user,
    }


@pytest.fixture
async def auth_header(auth):
    return auth["header"]


@pytest.fixture
async def seeded(auth, db_session):
    project = Project(id=uuid.uuid4(), user_id=auth["user"].id,
                      name="Wizard Project", location="Addis Ababa")
    db_session.add(project)
    await db_session.commit()
    return project


def _dxf_bytes(path, *, layer="A-WALL", length=10000.0):
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_line(start=(0, 0), end=(length, 0), dxfattribs={"layer": layer})
    doc.saveas(str(path))
    return path.read_bytes()


def _metadata(clear_height=3.2):
    return {
        "discipline": "architectural",
        "sheet_subtype": "floor_plan",
        "level": {"name": "Ground Floor", "zone": "Block A",
                  "clear_height_m": clear_height},
        "geometry_rules": {"units": "mm", "scale_ratio": 100},
        "defaults": {"standard": "MOWUD_ETH", "revision": "R01"},
        "layer_map": {"walls": ["A-WALL"]},
    }


@pytest.mark.asyncio
async def test_upload_auto_process_false_stores_without_extraction(
    client, auth_header, seeded, db_session, tmp_path
):
    dxf = tmp_path / "plan.dxf"
    body = _dxf_bytes(dxf)
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload",
        params={"category": "ARCHITECTURAL", "discipline": "ARCHITECTURAL",
                "auto_process": "false"},
        files={"file": ("plan.dxf", body, "image/vnd.dxf")},
        headers=auth_header,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["auto_process"] is False
    drawing_id = data["drawing"]["id"]

    # Stored, but nothing extracted yet.
    res = await db_session.execute(
        select(DXFAnalysisJob).where(DXFAnalysisJob.drawing_id == drawing_id))
    assert res.scalars().all() == []
    res = await db_session.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id))
    assert res.scalars().all() == []


@pytest.mark.asyncio
async def test_set_metadata_persists_on_drawing(
    client, auth_header, seeded, db_session, tmp_path
):
    dxf = tmp_path / "plan.dxf"
    body = _dxf_bytes(dxf)
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload",
        params={"category": "ARCHITECTURAL", "discipline": "ARCHITECTURAL",
                "auto_process": "false"},
        files={"file": ("plan.dxf", body, "image/vnd.dxf")},
        headers=auth_header,
    )
    drawing_id = resp.json()["drawing"]["id"]

    meta = _metadata(clear_height=3.2)
    resp = await client.put(
        f"/api/v1/projects/{seeded.id}/drawings/{drawing_id}/metadata",
        json={"upload_metadata": meta},
        headers=auth_header,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["upload_metadata"]["level"]["clear_height_m"] == 3.2

    res = await db_session.execute(
        select(Drawing).where(Drawing.id == drawing_id))
    assert res.scalar_one().upload_metadata["level"]["zone"] == "Block A"


@pytest.mark.asyncio
async def test_extract_runs_pipeline_with_parameters(
    client, auth_header, seeded, db_session, tmp_path
):
    dxf = tmp_path / "plan.dxf"
    body = _dxf_bytes(dxf, length=10000.0)
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload",
        params={"category": "ARCHITECTURAL", "discipline": "ARCHITECTURAL",
                "auto_process": "false"},
        files={"file": ("plan.dxf", body, "image/vnd.dxf")},
        headers=auth_header,
    )
    drawing_id = resp.json()["drawing"]["id"]

    await client.put(
        f"/api/v1/projects/{seeded.id}/drawings/{drawing_id}/metadata",
        json={"upload_metadata": _metadata(clear_height=3.2)},
        headers=auth_header,
    )

    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/{drawing_id}/extract",
        headers=auth_header,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["suggestions_count"] >= 1

    # The metadata-aware ConversionService ran: a MASONRY suggestion shaped
    # by the clear height (10 m wall × 3.2 m = 32 m²).
    res = await db_session.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id))
    suggestions = res.scalars().all()
    assert len(suggestions) == 1
    assert suggestions[0].task_key == "MASONRY"
    assert suggestions[0].final_value == pytest.approx(32.0)
    assert suggestions[0].boq_location == "Ground Floor / Block A"

    # The analysis job reflects completion.
    res = await db_session.execute(
        select(DXFAnalysisJob).where(DXFAnalysisJob.drawing_id == drawing_id)
        .order_by(DXFAnalysisJob.created_at.desc()).limit(1))
    job = res.scalar_one()
    assert job.status == "COMPLETED"
    assert job.suggestions_generated >= 1
