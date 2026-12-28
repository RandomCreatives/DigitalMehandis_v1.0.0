"""Chunked drawing upload — reassembles pieces past platform body caps.

Vercel caps function request bodies at 4.5 MB; files above that must be
uploaded in chunks. These tests cover: chunk assemble + complete, DWG
completion, oversize rejection with orphan cleanup, and session discard.
"""
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import Drawing, DrawingUploadChunk, Project, User


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "chunkup@example.com",
        "password": "Password123!",
        "full_name": "Chunk User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "chunkup@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def seeded(db_session):
    res = await db_session.execute(
        select(User).where(User.email == "chunkup@example.com"))
    user = res.scalar_one()
    project = Project(id=uuid4(), user_id=user.id, name="Chunk Project",
                      location="Addis Ababa")
    db_session.add(project)
    await db_session.commit()
    return project


def _make_file(size: int) -> bytes:
    return b"dwg-binary-" + b"x" * (size - len(b"dwg-binary-"))


@pytest.mark.asyncio
async def test_chunked_upload_reassembles(client, auth_header, seeded, db_session):
    payload = _make_file(5_400_000)  # 5.4 MB — the exact failing case
    session = "test-session-0001"
    chunk_size = 1_500_000
    for i in range(0, len(payload), chunk_size):
        resp = await client.post(
            f"/api/v1/projects/{seeded.id}/drawings/upload-chunk",
            params={"session_id": session, "chunk_index": i // chunk_size},
            files={"file": (f"part{i // chunk_size}.bin", payload[i:i + chunk_size],
                            "application/octet-stream")},
            headers=auth_header,
        )
        assert resp.status_code == 201, resp.text

    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload-complete",
        params={"session_id": session, "filename": "AR_testbuilding.dwg",
                "category": "ARCHITECTURAL", "discipline": "ARCHITECTURAL"},
        headers=auth_header,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["is_dwg"] is True
    assert body["drawing"]["filename"] == "AR_testbuilding.dwg"

    res = await db_session.execute(
        select(Drawing).where(Drawing.project_id == seeded.id))
    drawing = res.scalar_one()
    assert drawing.file_content == payload
    assert float(round(drawing.file_size_mb, 2)) == 5.15

    # Chunks must be consumed on successful completion.
    res = await db_session.execute(
        select(DrawingUploadChunk).where(DrawingUploadChunk.session_id == session))
    assert len(res.scalars().all()) == 0


@pytest.mark.asyncio
async def test_chunked_upload_oversize_rejected_and_cleaned(client, auth_header, seeded, db_session):
    payload = _make_file(101 * 1024 * 1024)  # > MAX_UPLOAD_SIZE_MB (100)
    session = "test-session-oversize"
    chunk_size = 1_500_000
    for i in range(0, len(payload), chunk_size):
        resp = await client.post(
            f"/api/v1/projects/{seeded.id}/drawings/upload-chunk",
            params={"session_id": session, "chunk_index": i // chunk_size},
            files={"file": (f"part{i // chunk_size}.bin", payload[i:i + chunk_size],
                            "application/octet-stream")},
            headers=auth_header,
        )
        assert resp.status_code == 201, resp.text

    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload-complete",
        params={"session_id": session, "filename": "big.dwg"},
        headers=auth_header,
    )
    assert resp.status_code == 413

    # Orphaned chunks must be dropped so the session can be retried cleanly.
    res = await db_session.execute(
        select(DrawingUploadChunk).where(DrawingUploadChunk.session_id == session))
    assert len(res.scalars().all()) == 0


@pytest.mark.asyncio
async def test_session_discard_cleans_chunks(client, auth_header, seeded, db_session):
    session = "test-session-discard"
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload-chunk",
        params={"session_id": session, "chunk_index": 0},
        files={"file": ("a.bin", b"chunk-bytes", "application/octet-stream")},
        headers=auth_header,
    )
    assert resp.status_code == 201

    resp = await client.delete(
        f"/api/v1/projects/{seeded.id}/drawings/upload-session/{session}",
        headers=auth_header,
    )
    assert resp.status_code == 200
    assert resp.json()["chunks_deleted"] == 1

    res = await db_session.execute(
        select(DrawingUploadChunk).where(DrawingUploadChunk.session_id == session))
    assert len(res.scalars().all()) == 0


@pytest.mark.asyncio
async def test_complete_without_chunks_400(client, auth_header, seeded):
    resp = await client.post(
        f"/api/v1/projects/{seeded.id}/drawings/upload-complete",
        params={"session_id": "no-such-session", "filename": "x.dwg"},
        headers=auth_header,
    )
    assert resp.status_code == 400
