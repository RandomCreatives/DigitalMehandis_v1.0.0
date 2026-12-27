"""Upload validation: PDF, DXF and DWG accepted; anything else rejected.

Regression guard for the Phase-1 whitelist that rejected `.dwg` uploads
after the DWG viewer shipped (KB-W16).
"""
import io

import pytest
from fastapi import HTTPException, UploadFile

from app.utils import file_handler


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(file_handler.settings, "UPLOAD_DIR", str(tmp_path))
    return tmp_path


def make_upload(name: str, content: bytes = b"data") -> UploadFile:
    return UploadFile(file=io.BytesIO(content), filename=name)


@pytest.mark.asyncio
@pytest.mark.parametrize("filename", ["plan.dwg", "plan.dxf", "plan.pdf", "PLAN.DWG"])
async def test_supported_extensions_accepted(filename, upload_dir):
    meta = await file_handler.save_upload(make_upload(filename), "proj-1")
    assert meta["original_filename"] == filename
    assert meta["file_path"].endswith(filename.rsplit(".", 1)[-1].lower())
    # DWG/DXF are single "page" drawings; only PDFs get a page count scan.
    assert meta["page_count"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("filename", ["evil.exe", "notes.txt", "archive.zip"])
async def test_unsupported_extensions_rejected(filename, upload_dir):
    with pytest.raises(HTTPException) as excinfo:
        await file_handler.save_upload(make_upload(filename), "proj-1")
    assert excinfo.value.status_code == 400
    assert "Supported: PDF, DXF, DWG" in excinfo.value.detail


@pytest.mark.asyncio
async def test_bytes_returned_for_db_persistence(upload_dir):
    payload = b"AC1032" + b"\x00" * 64
    meta = await file_handler.save_upload(make_upload("plan.dwg", payload), "proj-1")
    assert meta["content"] == payload
    assert meta["file_path"]  # local disk write still best-effort cached


@pytest.mark.asyncio
async def test_unwritable_upload_dir_falls_back_without_raising(tmp_path, monkeypatch):
    """Prod regression: Vercel FS is read-only outside /tmp — the upload
    must not 500 when the configured dir cannot be created."""
    blocker = tmp_path / "blocker"
    blocker.write_bytes(b"x")  # a FILE where a directory is expected
    monkeypatch.setattr(file_handler.settings, "UPLOAD_DIR", str(blocker / "uploads"))
    meta = await file_handler.save_upload(make_upload("plan.dwg", b"dwgbytes"), "proj-1")
    assert meta["content"] == b"dwgbytes"
    assert meta["file_path"]  # fell back to the tempdir cache


@pytest.mark.asyncio
async def test_get_drawing_file_serves_db_bytes(client, db_session):
    """The /file endpoint the viewers fetch: DB bytes when disk is gone."""
    from uuid import uuid4

    from app.db.models import Drawing, Project, User
    from app.dependencies import get_current_user
    from app.main import app

    user = User(email=f"dwg-{uuid4().hex[:8]}@test.local", password_hash="x")
    db_session.add(user)
    await db_session.flush()
    project = Project(user_id=user.id, name="P1", location="Addis Ababa")
    db_session.add(project)
    await db_session.flush()
    drawing = Drawing(
        project_id=project.id,
        filename="TIRINGO AR (2).dwg",
        file_path="",
        file_content=b"AC1032fakebytes",
        file_size_mb=0.01,
        category="ARCHITECTURAL",
        page_count=1,
    )
    db_session.add(drawing)
    await db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: user
    try:
        r = await client.get(f"/api/v1/projects/{project.id}/drawings/{drawing.id}/file")
        assert r.status_code == 200
        assert r.content == b"AC1032fakebytes"

        r2 = await client.get(f"/api/v1/projects/{uuid4()}/drawings/{drawing.id}/file")
        assert r2.status_code == 404
    finally:
        app.dependency_overrides.pop(get_current_user, None)
