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
