"""Drawing deletion: endpoint exists, cascades, ownership-checked.

Regression: the frontend called DELETE /projects/{id}/drawings/{id} but
no such route existed, so delete silently failed (404).
"""
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import Drawing, Project, User


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "drawingdel@example.com",
        "password": "Password123!",
        "full_name": "Delete User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "drawingdel@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def seeded(db_session):
    res = await db_session.execute(
        select(User).where(User.email == "drawingdel@example.com"))
    user = res.scalar_one()
    project = Project(id=uuid4(), user_id=user.id, name="Delete Project",
                      location="Addis Ababa")
    db_session.add(project)
    await db_session.flush()
    keep = Drawing(id=uuid4(), project_id=project.id, filename="keep.dxf",
                   file_path="/tmp/keep.dxf")
    drop = Drawing(id=uuid4(), project_id=project.id, filename="drop.dwg",
                   file_path="/tmp/drop.dwg")
    db_session.add_all([keep, drop])
    await db_session.commit()
    return project, keep, drop


@pytest.mark.asyncio
async def test_delete_drawing_removes_only_that_row(client, auth_header, seeded, db_session):
    project, keep, drop = seeded
    resp = await client.delete(
        f"/api/v1/projects/{project.id}/drawings/{drop.id}", headers=auth_header)
    assert resp.status_code == 200, resp.text
    assert "drop.dwg" in resp.json()["message"]

    res = await db_session.execute(select(Drawing).where(Drawing.project_id == project.id))
    remaining = [d.filename for d in res.scalars().all()]
    assert remaining == ["keep.dxf"]


@pytest.mark.asyncio
async def test_delete_missing_drawing_404(client, auth_header, seeded):
    project, _, _ = seeded
    resp = await client.delete(
        f"/api/v1/projects/{project.id}/drawings/{uuid4()}", headers=auth_header)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_in_other_project_404(client, auth_header, seeded):
    project, _, drop = seeded
    resp = await client.delete(
        f"/api/v1/projects/{uuid4()}/drawings/{drop.id}", headers=auth_header)
    assert resp.status_code == 404
