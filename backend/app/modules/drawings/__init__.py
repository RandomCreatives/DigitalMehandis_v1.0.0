"""
Drawings API — updated for Phase 3 CAD automation.
"""
import json
import tempfile
import uuid
from pathlib import Path
from uuid import UUID
from datetime import datetime, timezone
from typing import Dict, List
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status, BackgroundTasks
from starlette.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db, get_session_local
from app.db.models import Drawing, Project, User, DrawingUploadChunk
from app.db.models_phase2 import BOQItem
from app.db.models_phase3 import (
    DXFLayer, DXFBlock, DXFAnalysisJob, LayerMapping, BlockMapping,
    QuantitySuggestion, DXFEntity, LayerMappingTemplate, DrawingRevision
)
from app.schemas.drawing import (
    DrawingOut, DXFLayerOut, DXFBlockOut, DXFLayerUpdate,
    DXFBlockUpdate, ConversionRequest, DrawingMetadataUpdate,
    QuantitySuggestionOut, QuantitySuggestionReview
)
from app.dependencies import get_current_user
from app.core.config import get_settings
from app.utils.file_handler import save_upload, delete_file, _count_pdf_pages
from app.utils.dxf_svg import build_dxf_svg
from app.services.extraction_service import ExtractionService
from app.services.conversion_service import ConversionService
from app.services.dwg_converter_service import DwgConverterService, DwgConversionError
from app.services.bbs_extraction_service import BBSExtractionService
from app.services.revision_service import RevisionService

settings = get_settings()

router = APIRouter(tags=["drawings"])

async def _get_project(project_id: UUID, user: User, db: AsyncSession) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id, Project.user_id == user.id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

async def _get_drawing(drawing_id: UUID, project_id: UUID, db: AsyncSession) -> Drawing:
    result = await db.execute(select(Drawing).where(Drawing.id == drawing_id, Drawing.project_id == project_id))
    drawing = result.scalar_one_or_none()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
    return drawing

def _materialize_drawing_file(drawing: Drawing) -> str | None:
    """Return a readable local path for a drawing, restoring DB bytes to
    /tmp when the original disk path is gone (serverless ephemeral FS)."""
    if drawing.file_path and Path(drawing.file_path).exists():
        return drawing.file_path
    if drawing.file_content:
        ext = Path(drawing.filename or "").suffix.lower() or ".bin"
        tmp_dir = Path(tempfile.gettempdir()) / "dm-uploads"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        path = tmp_dir / f"{drawing.id}{ext}"
        path.write_bytes(drawing.file_content)
        return str(path)
    return None

async def _ensure_dwg_converted(drawing: Drawing, db) -> str:
    """Convert a DWG to DXF (GNU libredwg) and persist the outcome.

    Reuses the DXF from a previous conversion when it is still on disk,
    so manual ``/process`` re-runs do not convert again. Raises
    ``DwgConversionError`` on failure after recording it on the drawing.
    """
    effective = _materialize_drawing_file(drawing)
    if not effective:
        raise DwgConversionError(
            "DWG bytes are not available on disk for conversion. "
            "The upload may be on an ephemeral filesystem; re-upload the file."
        )

    # Reuse a previous conversion if the DXF is still around.
    if drawing.converted_dxf_path and Path(drawing.converted_dxf_path).exists():
        drawing.conversion_status = "converted"
        drawing.conversion_error = None
        await db.commit()
        return drawing.converted_dxf_path

    dxf_path = DwgConverterService.default_output_path(effective)
    result = DwgConverterService.convert(effective, output_path=dxf_path)

    drawing.converted_dxf_path = result.dxf_path
    drawing.conversion_status = "converted"
    drawing.conversion_error = None
    await db.commit()
    return result.dxf_path


async def _process_dwg_drawing(project_id: UUID, drawing_id: UUID, file_path: str, discipline: str):
    """DWG upload pipeline: convert DWG→DXF, then run the DXF extraction.

    The converted DXF goes through the exact same path as a DXF upload —
    entity extraction, classification and the metadata-aware ConversionService
    takeoff — so DWG users get auto-quantities with zero extra logic.
    """
    async with get_session_local()() as db:
        try:
            stored = await db.get(Drawing, drawing_id)
            if stored is None:
                print(f"DWG processing skipped: drawing {drawing_id} not found")
                return
            try:
                dxf_path = await _ensure_dwg_converted(stored, db)
            except DwgConversionError as e:
                stored.conversion_status = "failed"
                stored.conversion_error = e.message
                await db.commit()
                print(f"DWG→DXF conversion failed for drawing {drawing_id}: {e.message}")
                return
            await ExtractionService.extract_from_drawing(
                project_id=project_id,
                drawing_id=drawing_id,
                file_path=dxf_path,
                discipline=discipline,
                is_dxf=True,
                db=db,
            )
        except Exception as e:
            print(f"DWG background task failed: {e}")


async def process_drawing_task(project_id: UUID, drawing_id: UUID, file_path: str, discipline: str, is_dxf: bool, is_dwg: bool = False):
    if is_dwg:
        await _process_dwg_drawing(project_id, drawing_id, file_path, discipline)
        return
    async with get_session_local()() as db:
        try:
            effective_path = file_path
            stored = await db.get(Drawing, drawing_id)
            if stored is not None:
                materialized = _materialize_drawing_file(stored)
                if materialized:
                    effective_path = materialized
            await ExtractionService.extract_from_drawing(
                project_id=project_id,
                drawing_id=drawing_id,
                file_path=effective_path,
                discipline=discipline,
                is_dxf=is_dxf,
                db=db
            )
        except Exception as e:
            print(f"Background task failed: {e}")

@router.post("/projects/{project_id}/drawings/upload", status_code=status.HTTP_201_CREATED)
async def upload_drawing(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    metadata: str | None = Form(default=None),
    category: str = Query(default="ARCHITECTURAL"),
    discipline: str = Query(default="ARCHITECTURAL"),
    auto_process: bool = Query(default=True),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await _get_project(project_id, user, db)
    filename = (file.filename or "").lower()
    is_dxf = filename.endswith(".dxf")
    is_dwg = filename.endswith(".dwg")

    upload_meta = _parse_upload_metadata(metadata)

    meta = await save_upload(file, str(project_id))
    drawing = Drawing(
        project_id=project_id,
        filename=meta["original_filename"],
        file_path=meta["file_path"],
        file_size_mb=meta["file_size_mb"],
        category=category.upper(),
        page_count=meta.get("page_count", 1),
        file_content=meta.get("content"),
        upload_metadata=upload_meta,
    )
    db.add(drawing)
    await db.commit()
    await db.refresh(drawing)

    if auto_process:
        background_tasks.add_task(
            process_drawing_task,
            project_id,
            drawing.id,
            meta["file_path"],
            discipline,
            is_dxf,
            is_dwg
        )
        message = "Drawing uploaded and analysis started in background (Beta)."
    else:
        # Store-only upload: the file is saved but not extracted yet. The
        # caller defines parameters and triggers extraction separately
        # (POST /extract). Lets the upload happen before parameters are known.
        message = "Drawing uploaded. Define parameters, then import & extract."

    return {
        "drawing": DrawingOut.model_validate(drawing),
        "is_dxf": is_dxf,
        "is_dwg": is_dwg,
        "auto_process": auto_process,
        "message": message,
    }


def _parse_upload_metadata(raw: str | None) -> dict | None:
    """Validate the Dev Concepts upload dialogue payload.

    Unknown fields are dropped, malformed JSON is ignored with the metadata
    left unset (the upload itself must not fail because of a bad dialogue).
    """
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    allowed = {
        "discipline", "sheet_subtype", "level", "geometry_rules",
        "defaults", "layer_map",
    }
    return {k: v for k, v in data.items() if k in allowed}

@router.post("/projects/{project_id}/drawings/upload-chunk", status_code=status.HTTP_201_CREATED)
async def upload_drawing_chunk(
    project_id: UUID,
    session_id: str = Query(..., min_length=8),
    chunk_index: int = Query(..., ge=0),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Receive one chunk of a multi-chunk drawing upload.

    The browser splits large files (Vercel caps function request bodies
    at 4.5 MB) and posts each piece here; `upload-complete` reassembles.
    """
    await _get_project(project_id, user, db)
    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty chunk")
    db.add(DrawingUploadChunk(
        project_id=project_id,
        session_id=session_id,
        chunk_index=chunk_index,
        content=content,
    ))
    await db.commit()
    return {"session_id": session_id, "chunk_index": chunk_index, "bytes": len(content)}


@router.post("/projects/{project_id}/drawings/upload-complete", status_code=status.HTTP_201_CREATED)
async def upload_drawing_complete(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    session_id: str = Query(""),
    filename: str = Query(""),
    metadata: str | None = Query(default=None),
    category: str = Query(default="ARCHITECTURAL"),
    discipline: str = Query(default="ARCHITECTURAL"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Reassemble chunked upload into a Drawing and start analysis."""
    await _get_project(project_id, user, db)
    if not session_id or not filename:
        raise HTTPException(400, "session_id and filename are required")

    upload_meta = _parse_upload_metadata(metadata)

    result = await db.execute(
        select(DrawingUploadChunk)
        .where(DrawingUploadChunk.project_id == project_id,
               DrawingUploadChunk.session_id == session_id)
        .order_by(DrawingUploadChunk.chunk_index)
    )
    chunks = result.scalars().all()
    if not chunks:
        raise HTTPException(400, "No chunks found for this session")

    content = b"".join(c.content for c in chunks)
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        # Drop the orphaned chunks so the session can be retried cleanly.
        for c in chunks:
            await db.delete(c)
        await db.commit()
        raise HTTPException(413, f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.")

    name = filename.lower()
    is_dxf = name.endswith(".dxf")
    is_dwg = name.endswith(".dwg")
    if not (is_dxf or is_dwg or name.endswith(".pdf")):
        for c in chunks:
            await db.delete(c)
        await db.commit()
        raise HTTPException(400, f"Unsupported file type: {name}. Supported: PDF, DXF, DWG.")

    stored_path = ""
    disk_dirs = [
        Path(settings.UPLOAD_DIR) / str(project_id),
        Path(tempfile.gettempdir()) / "dm-uploads" / str(project_id),
    ]
    for disk_dir in disk_dirs:
        try:
            disk_dir.mkdir(parents=True, exist_ok=True)
            dest = disk_dir / f"{uuid.uuid4()}{Path(name).suffix.lower()}"
            dest.write_bytes(content)
            stored_path = str(dest)
            break
        except OSError:
            continue

    drawing = Drawing(
        project_id=project_id,
        filename=filename,
        file_path=stored_path,
        file_size_mb=round(size_mb, 2),
        category=category.upper(),
        file_content=content,
        upload_metadata=upload_meta,
        page_count=_count_pdf_pages(content) if name.endswith(".pdf") else 1,
    )
    db.add(drawing)
    for c in chunks:
        await db.delete(c)
    await db.commit()
    await db.refresh(drawing)

    background_tasks.add_task(
        process_drawing_task,
        project_id,
        drawing.id,
        stored_path,
        discipline,
        is_dxf,
        is_dwg,
    )
    return {
        "drawing": DrawingOut.model_validate(drawing),
        "is_dxf": is_dxf,
        "is_dwg": is_dwg,
        "message": "Drawing uploaded in chunks and analysis started in background (Beta).",
    }


@router.delete("/projects/{project_id}/drawings/upload-session/{session_id}")
async def delete_upload_session(
    project_id: UUID,
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Discard chunks of an interrupted multi-chunk upload."""
    await _get_project(project_id, user, db)
    result = await db.execute(
        select(DrawingUploadChunk).where(
            DrawingUploadChunk.project_id == project_id,
            DrawingUploadChunk.session_id == session_id,
        )
    )
    chunks = result.scalars().all()
    for c in chunks:
        await db.delete(c)
    await db.commit()
    return {"message": "Upload session discarded", "chunks_deleted": len(chunks)}


@router.post("/projects/{project_id}/drawings/{drawing_id}/inventory/analyze")
async def analyze_drawing_inventory(
    project_id: UUID,
    drawing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Re-run the element census (discipline + element counts) for a drawing."""
    await _get_project(project_id, user, db)
    result = await db.execute(select(Drawing).where(Drawing.id == drawing_id, Drawing.project_id == project_id))
    drawing = result.scalar_one_or_none()
    if not drawing:
        raise HTTPException(404, "Drawing not found")
    from app.services.inventory_service import analyze_drawing, persist_inventory
    inventory = await analyze_drawing(drawing, db)
    await persist_inventory(drawing_id, inventory, db)
    return inventory


@router.get("/projects/{project_id}/drawings/{drawing_id}/inventory")
async def get_drawing_inventory(
    project_id: UUID,
    drawing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Stored element census (auto-generated after DXF extraction; None if not analyzed)."""
    await _get_project(project_id, user, db)
    result = await db.execute(select(Drawing).where(Drawing.id == drawing_id, Drawing.project_id == project_id))
    drawing = result.scalar_one_or_none()
    if not drawing:
        raise HTTPException(404, "Drawing not found")
    from app.db.models_phase3 import DrawingInventory
    inv_res = await db.execute(
        select(DrawingInventory).where(DrawingInventory.drawing_id == drawing_id))
    inv = inv_res.scalar_one_or_none()
    if inv is None:
        return {"drawing_id": str(drawing_id), "filename": drawing.filename,
                "status": "NOT_ANALYZED",
                "detail": "No inventory yet — run analyze (DXF only; DWG is view-only until server extraction lands)."}
    import json
    elements = inv.elements_json
    levels = inv.levels_json
    totals = inv.totals_json
    evidence = inv.discipline_evidence_json
    return {
        "drawing_id": str(drawing_id),
        "filename": drawing.filename,
        "discipline": inv.discipline,
        "discipline_confidence": inv.discipline_confidence,
        "discipline_evidence": evidence or [],
        "elements": elements or {},
        "levels_detected": levels or [],
        "totals": totals or {},
        "status": inv.status,
        "detail": inv.detail,
    }


@router.get("/projects/{project_id}/drawings", response_model=list[DrawingOut])
async def list_drawings(project_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    result = await db.execute(select(Drawing).where(Drawing.project_id == project_id).order_by(Drawing.uploaded_at.desc()))
    return result.scalars().all()

@router.delete("/projects/{project_id}/drawings/{drawing_id}")
async def delete_drawing(project_id: UUID, drawing_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Delete an uploaded drawing.

    Child rows cascade at DB level (DXF layers/blocks/entities, quantity
    suggestions, revisions, analysis jobs); Suggested/Federated quantities
    keep their history with drawing_id set NULL by FK.
    """
    await _get_project(project_id, user, db)
    result = await db.execute(select(Drawing).where(Drawing.id == drawing_id, Drawing.project_id == project_id))
    drawing = result.scalar_one_or_none()
    if not drawing: raise HTTPException(404, "Drawing not found")
    filename = drawing.filename
    await db.delete(drawing)
    await db.commit()
    return {"message": f"Drawing '{filename}' deleted"}

@router.get("/projects/{project_id}/drawings/{drawing_id}/layers", response_model=list[DXFLayerOut])
async def get_drawing_layers(project_id: UUID, drawing_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    result = await db.execute(select(DXFLayer).where(DXFLayer.drawing_id == drawing_id).order_by(DXFLayer.layer_name))
    return result.scalars().all()

@router.patch("/projects/{project_id}/drawings/{drawing_id}/layers/{layer_id}", response_model=DXFLayerOut)
async def update_layer_mapping(project_id: UUID, drawing_id: UUID, layer_id: UUID, payload: DXFLayerUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    result = await db.execute(select(DXFLayer).where(DXFLayer.id == layer_id, DXFLayer.drawing_id == drawing_id))
    layer = result.scalar_one_or_none()
    if not layer: raise HTTPException(404, "Layer not found")

    if payload.user_override is not None:
        layer.user_override = payload.user_override
        map_res = await db.execute(select(LayerMapping).where(LayerMapping.project_id == project_id, LayerMapping.layer_name == layer.layer_name))
        m = map_res.scalar_one_or_none()
        if not m:
            m = LayerMapping(project_id=project_id, layer_name=layer.layer_name, discipline="AR", task_key=payload.user_override, mapped_by="user")
            db.add(m)
        else:
            m.task_key = payload.user_override
            m.mapped_by = "user"

    if payload.is_ignored is not None: layer.is_ignored = payload.is_ignored

    await db.commit()
    await db.refresh(layer)
    return layer

@router.get("/projects/{project_id}/drawings/{drawing_id}/blocks", response_model=list[DXFBlockOut])
async def get_drawing_blocks(project_id: UUID, drawing_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    result = await db.execute(select(DXFBlock).where(DXFBlock.drawing_id == drawing_id).order_by(DXFBlock.block_name))
    return result.scalars().all()

@router.patch("/projects/{project_id}/drawings/{drawing_id}/blocks/{block_id}", response_model=DXFBlockOut)
async def update_block_mapping(project_id: UUID, drawing_id: UUID, block_id: UUID, payload: DXFBlockUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    result = await db.execute(select(DXFBlock).where(DXFBlock.id == block_id, DXFBlock.drawing_id == drawing_id))
    block = result.scalar_one_or_none()
    if not block: raise HTTPException(404, "Block not found")

    if payload.user_override is not None:
        block.user_override = payload.user_override
        map_res = await db.execute(select(BlockMapping).where(BlockMapping.project_id == project_id, BlockMapping.block_name == block.block_name))
        m = map_res.scalar_one_or_none()
        if not m:
            m = BlockMapping(project_id=project_id, block_name=block.block_name, discipline="AR", task_key=payload.user_override, mapped_by="user")
            db.add(m)
        else:
            m.task_key = payload.user_override
            m.mapped_by = "user"

    await db.commit()
    await db.refresh(block)
    return block

@router.post("/projects/{project_id}/drawings/{drawing_id}/process")
async def process_drawing_to_suggestions(
    project_id: UUID,
    drawing_id: UUID,
    payload: ConversionRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await _get_project(project_id, user, db)
    drawing = await db.get(Drawing, drawing_id)

    if drawing is not None and (drawing.filename or "").lower().endswith(".dwg"):
        # DWG re-processing: convert to DXF first (reusing a previous
        # conversion when possible), then run the full DXF pipeline —
        # extraction, classification and metadata-aware takeoff.
        try:
            dxf_path = await _ensure_dwg_converted(drawing, db)
        except DwgConversionError as e:
            raise HTTPException(status_code=422, detail=e.message) from None
        result = await ExtractionService.extract_from_drawing(
            project_id=project_id,
            drawing_id=drawing_id,
            file_path=dxf_path,
            discipline="ARCHITECTURAL",
            is_dxf=True,
            db=db,
        )
        count = result.get("suggestions_count", 0)
        return {"message": f"DWG converted to DXF and processed: {count} suggestions generated.", "count": count}

    multipliers = payload.model_dump()
    count = await ConversionService.process_drawing_to_suggestions(project_id, drawing_id, db, multipliers)
    return {"message": f"Successfully generated {count} suggestions.", "count": count}

@router.put("/projects/{project_id}/drawings/{drawing_id}/metadata", response_model=DrawingOut)
async def set_drawing_metadata(
    project_id: UUID,
    drawing_id: UUID,
    payload: DrawingMetadataUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Save the Dev Concepts parameters (Define Parameter step).

    Persisted on the drawing so the later Import & Extract runs the
    metadata-aware takeoff with exactly what the QS defined.
    """
    await _get_project(project_id, user, db)
    drawing = await _get_drawing(drawing_id, project_id, db)
    drawing.upload_metadata = payload.upload_metadata
    await db.commit()
    await db.refresh(drawing)
    return drawing

@router.post("/projects/{project_id}/drawings/{drawing_id}/extract")
async def extract_drawing(
    project_id: UUID,
    drawing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Import & Extract: run the full extraction pipeline on demand.

    Used by the upload flow where the file is stored first (auto_process=
    false) and extraction is triggered after parameters are defined. DWG
    files are converted to DXF first (reusing a previous conversion when
    available), then run through the same pipeline as a DXF upload.
    """
    await _get_project(project_id, user, db)
    drawing = await _get_drawing(drawing_id, project_id, db)

    effective = _materialize_drawing_file(drawing)
    if not effective:
        raise HTTPException(status_code=422, detail="Drawing file is not available on disk. Please re-upload the file.")

    try:
        if (drawing.filename or "").lower().endswith(".dwg"):
            dxf_path = await _ensure_dwg_converted(drawing, db)
        else:
            dxf_path = effective
        discipline = (drawing.category or "ARCHITECTURAL").lower()
        result = await ExtractionService.extract_from_drawing(
            project_id=project_id,
            drawing_id=drawing_id,
            file_path=dxf_path,
            discipline=discipline,
            is_dxf=not (drawing.filename or "").lower().endswith(".pdf"),
            db=db,
        )
    except DwgConversionError as e:
        raise HTTPException(status_code=422, detail=e.message) from None

    return {
        "message": f"Extraction complete: {result.get('suggestions_count', 0)} suggestions generated.",
        "suggestions_count": result.get("suggestions_count", 0),
        "entities": result.get("canvas_json", {}).get("layers", {}) if isinstance(result.get("canvas_json"), dict) else {},
    }

@router.post("/projects/{project_id}/drawings/{drawing_id}/extract-bbs")
async def extract_bbs(
    project_id: UUID,
    drawing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await _get_project(project_id, user, db)
    count = await BBSExtractionService.extract_bbs_from_drawing(drawing_id, project_id, db)
    return {"message": f"Successfully extracted {count} BBS entries.", "count": count}

@router.get("/projects/{project_id}/suggestions", response_model=list[QuantitySuggestionOut])
async def list_suggestions(
    project_id: UUID,
    status: str = Query(default="PENDING"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await _get_project(project_id, user, db)
    result = await db.execute(select(QuantitySuggestion).where(
        QuantitySuggestion.project_id == project_id,
        QuantitySuggestion.status == status.upper()
    ))
    return result.scalars().all()

@router.post("/projects/{project_id}/suggestions/{suggestion_id}/review")
async def review_suggestion(
    project_id: UUID,
    suggestion_id: UUID,
    payload: QuantitySuggestionReview,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await _get_project(project_id, user, db)
    result = await db.execute(select(QuantitySuggestion).where(QuantitySuggestion.id == suggestion_id))
    sq = result.scalar_one_or_none()
    if not sq: raise HTTPException(404, "Suggestion not found")

    sq.status = payload.status.upper()
    sq.reviewed_at = datetime.now(timezone.utc)
    sq.reviewed_by = user.id
    if payload.final_quantity is not None: sq.final_quantity = payload.final_quantity
    if payload.notes: sq.notes = payload.notes

    if sq.status in ("APPROVED", "EDITED"):
        # Create actual BOQ item
        final_qty = sq.final_quantity if sq.final_quantity is not None else sq.final_value
        boq_item = BOQItem(
            project_id=project_id,
            item_no="AUTO", # Will be assigned by BOQ sequencer
            section=sq.discipline,
            description=f"{sq.task_label} (Auto from {sq.source_layer or sq.source_block})",
            unit=sq.unit,
            quantity=final_qty,
            rate=0.0, # Will be filled if rate_id exists
            amount=0.0
        )
        db.add(boq_item)

    await db.commit()
    return {"message": f"Suggestion {sq.status.lower()} successfully."}

@router.get("/projects/{project_id}/suggestions/{suggestion_id}/source")
async def get_suggestion_source(
    project_id: UUID,
    suggestion_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await _get_project(project_id, user, db)
    result = await db.execute(select(QuantitySuggestion).where(QuantitySuggestion.id == suggestion_id))
    sq = result.scalar_one_or_none()
    if not sq: raise HTTPException(404, "Suggestion not found")

    handles = sq.entity_ids.get("handles", []) if sq.entity_ids else []
    entities_res = await db.execute(select(DXFEntity).where(
        DXFEntity.drawing_id == sq.drawing_id,
        DXFEntity.handle.in_(handles)
    ))
    return entities_res.scalars().all()

@router.get("/projects/{project_id}/drawings/{drawing_id}/revisions")
async def list_revisions(
    project_id: UUID,
    drawing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await _get_project(project_id, user, db)
    result = await db.execute(select(DrawingRevision).where(DrawingRevision.drawing_id == drawing_id).order_by(DrawingRevision.revision_number.desc()))
    return result.scalars().all()

@router.get("/projects/{project_id}/drawings/{drawing_id}/canvas-data")
async def get_canvas_data(project_id: UUID, drawing_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    drawing = await _get_drawing(drawing_id, project_id, db)

    if drawing.filename.lower().endswith(".dxf"):
        local_path = _materialize_drawing_file(drawing)
        if not local_path:
            raise HTTPException(status_code=404, detail="Drawing file bytes are not available — please re-upload the file.")
        extractor = ExtractionService.get_extractor(local_path)
        return extractor.to_canvas_json()
    else:
        return {"type": "PDF"}

@router.get("/projects/{project_id}/drawings/{drawing_id}/viewer-svg")
async def get_drawing_viewer_svg(project_id: UUID, drawing_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """SVG rendering of the drawing's stored DXF entities for the CAD 1.0 viewer.

    Built from persisted DXFEntity rows (not the uploaded file), grouped by
    layer with per-element data attributes for click-through binding.
    """
    await _get_project(project_id, user, db)
    await _get_drawing(drawing_id, project_id, db)

    result = await db.execute(select(DXFEntity).where(DXFEntity.drawing_id == drawing_id))
    rows = result.scalars().all()
    if not rows:
        raise HTTPException(status_code=404, detail="No processed DXF entities for this drawing yet — process the drawing first (PDFs open in the measurement viewer).")
    try:
        svg, meta = build_dxf_svg(rows)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"svg": svg, "meta": meta}

@router.get("/projects/{project_id}/drawings/{drawing_id}/file")
async def get_drawing_file(
    project_id: UUID,
    drawing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Serve the stored drawing bytes (viewers fetch this blob).

    Disk first (best-effort cache), DB bytes otherwise — uploads survive
    serverless/ephemeral filesystems because the bytes live on the row.
    """
    await _get_project(project_id, user, db)
    drawing = await _get_drawing(drawing_id, project_id, db)
    ext = Path(drawing.filename or "").suffix.lower()
    media_type = {".pdf": "application/pdf", ".dxf": "image/vnd.dxf", ".dwg": "application/octet-stream"}.get(ext, "application/octet-stream")
    if drawing.file_path and Path(drawing.file_path).exists():
        return FileResponse(drawing.file_path, media_type=media_type, filename=drawing.filename)
    if drawing.file_content:
        return Response(
            content=drawing.file_content,
            media_type=media_type,
            headers={"Content-Disposition": f'inline; filename="{drawing.filename}"'},
        )
    raise HTTPException(status_code=404, detail="Drawing file bytes are not available — please re-upload the file.")

@router.get("/projects/{project_id}/drawings/{drawing_id}/analysis-status")
async def get_analysis_status(project_id: UUID, drawing_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _get_project(project_id, user, db)
    result = await db.execute(select(DXFAnalysisJob).where(DXFAnalysisJob.drawing_id == drawing_id).order_by(DXFAnalysisJob.created_at.desc()).limit(1))
    job = result.scalar_one_or_none()
    drawing_row = await db.get(Drawing, drawing_id)
    if not job:
        return {
            "status": "NOT_STARTED",
            "conversion_status": getattr(drawing_row, "conversion_status", None),
            "conversion_error": getattr(drawing_row, "conversion_error", None),
        }
    return {
        "status": job.status,
        "entities_found": job.entities_found,
        "layers_found": job.layers_found,
        "suggestions_generated": job.suggestions_generated,
        "conversion_status": drawing_row.conversion_status,
        "conversion_error": drawing_row.conversion_error,
    }

# Add templates router
from .templates import router as templates_router
router.include_router(templates_router)
