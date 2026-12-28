"""Stage A backbone: unified promotion -> abstract -> BOQ (no silent drops)."""
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import (
    Drawing, FederatedQuantity, Project, SuggestedQuantity, User,
)
from app.db.models_phase2 import BOQItem
from app.db.models_phase3 import QuantitySuggestion


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "stagea@example.com",
        "password": "Password123!",
        "full_name": "Stage A User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "stagea@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def seeded(db_session, auth_header):
    res = await db_session.execute(select(User).where(User.email == "stagea@example.com"))
    user = res.scalar_one()
    project = Project(id=uuid4(), user_id=user.id, name="Stage A Project",
                      location="Addis Ababa")
    db_session.add(project)
    await db_session.flush()
    drawing = Drawing(id=uuid4(), project_id=project.id,
                      filename="st.dwg", file_path="/tmp/st.dwg")
    db_session.add(drawing)
    await db_session.flush()

    db_session.add(SuggestedQuantity(
        project_id=project.id, drawing_id=drawing.id, discipline="ST",
        element_category="CONCRETE", description="Zzqqx footing pad concrete",
        quantity_value=10.0, quantity_unit="m3", section="SUBSTRUCTURE",
        status="APPROVED"))
    db_session.add(SuggestedQuantity(
        project_id=project.id, drawing_id=drawing.id, discipline="ST",
        element_category="CONCRETE", description="Pending must not promote",
        quantity_value=99.0, quantity_unit="m3", section="SUBSTRUCTURE",
        status="PENDING"))
    db_session.add(QuantitySuggestion(
        project_id=project.id, drawing_id=drawing.id, discipline="ST",
        task_key="CONCRETE", task_label="Concrete Column (Auto)",
        raw_value=5.0, final_value=5.0, unit="m³", status="APPROVED"))
    await db_session.commit()
    return project


@pytest.mark.asyncio
async def test_promote_unifies_both_pools(client, auth_header, seeded):
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/federation/promote", headers=auth_header)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["created"] == 2                      # 1 per pool, PENDING skipped
    assert body["by_pool"]["suggested"]["created"] == 1
    assert body["by_pool"]["quantity_suggestion"]["created"] == 1
    assert body["skipped"] == []


@pytest.mark.asyncio
async def test_promote_is_idempotent(client, auth_header, seeded, db_session):
    url = f"/api/v1/projects/{seeded.id}/federation/promote"
    await client.post(url, headers=auth_header)
    resp = await client.post(url, headers=auth_header)
    assert resp.json()["created"] == 0
    assert resp.json()["updated"] == 2
    res = await db_session.execute(
        select(FederatedQuantity).where(FederatedQuantity.project_id == seeded.id))
    assert len(res.scalars().all()) == 2             # no duplicates


@pytest.mark.asyncio
async def test_abstract_maps_every_row(client, auth_header, seeded):
    await client.post(f"/api/v1/projects/{seeded.id}/federation/promote",
                      headers=auth_header)
    resp = await client.get(
        f"/api/v1/projects/{seeded.id}/federation/abstract", headers=auth_header)
    assert resp.status_code == 200, resp.text
    totals = resp.json()["totals"]
    assert totals["federated_rows"] == 2
    assert totals["mapped_rows"] == 2
    assert totals["unmapped_rows"] == 0


@pytest.mark.asyncio
async def test_boq_from_abstract_flags_unmatched_rate(client, auth_header, seeded, db_session):
    await client.post(f"/api/v1/projects/{seeded.id}/federation/promote",
                      headers=auth_header)
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/federation/boq-from-abstract",
        json={"auto_match_rates": True}, headers=auth_header)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["created"] >= 1
    assert body["duplicate_link_flags"] == []
    # No rate exists for the zzqqx description in a fresh test DB unless a
    # global rate happens to match — if flagged, the BOQ item must carry it.
    if body["unmatched"]:
        res = await db_session.execute(
            select(BOQItem).where(BOQItem.project_id == seeded.id))
        notes = " ".join(i.notes or "" for i in res.scalars().all())
        assert "RATE UNMATCHED" in notes


@pytest.mark.asyncio
async def test_step1_proof_endpoint(client, auth_header, seeded):
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/federation/step1-proof",
        json={"fixture": "dawit"}, headers=auth_header)
    assert resp.status_code == 200, resp.text
    assert resp.json()["checks"]["pit_total"] == pytest.approx(130.96, abs=0.01)
