"""
File upload handling — validates, stores, and extracts metadata from drawing files (PDF, DXF, DWG).
"""
import logging
import os
import tempfile
import uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/vnd.dxf",
    "application/dxf",
    "application/acad",
    "image/vnd.dwg",
    "application/octet-stream",
}
ALLOWED_EXTENSIONS = {".pdf", ".dxf", ".dwg"}


async def save_upload(file: UploadFile, project_id: str) -> dict:
    """
    Validates and saves an uploaded file.
    Returns metadata dict.
    """
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}. Supported: PDF, DXF, DWG.")

    content = await file.read()
    size_mb = len(content) / (1024 * 1024)

    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.")

    file_id = str(uuid.uuid4())

    # Disk is a best-effort cache only: serverless filesystems are
    # read-only outside /tmp (this write used to 500 every prod upload).
    # The bytes are returned in meta and persisted on the Drawing row;
    # extraction/viewing materialize from there when the path is gone.
    stored_path = ""
    disk_dirs = [
        Path(settings.UPLOAD_DIR) / project_id,
        Path(tempfile.gettempdir()) / "dm-uploads" / project_id,
    ]
    for disk_dir in disk_dirs:
        try:
            disk_dir.mkdir(parents=True, exist_ok=True)
            dest = disk_dir / f"{file_id}{ext}"
            dest.write_bytes(content)
            stored_path = str(dest)
            break
        except OSError:
            continue
    if not stored_path:
        logger.warning("Upload %s kept in DB only (no writable disk dir)", file.filename)

    if ext == ".pdf":
        page_count = _count_pdf_pages(content)
    else:
        page_count = 1

    return {
        "file_path": stored_path,
        "content": content,
        "file_size_mb": round(size_mb, 2),
        "page_count": page_count,
        "original_filename": file.filename,
    }


def _count_pdf_pages(content: bytes) -> int:
    """Quick page count by scanning PDF cross-reference."""
    try:
        count = content.count(b"/Page\n") + content.count(b"/Page ")
        return max(count, 1)
    except Exception:
        return 1


def delete_file(file_path: str) -> None:
    try:
        os.remove(file_path)
    except FileNotFoundError:
        pass
