from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.db.models import BBSBar, Project, User, SuggestedQuantity
from app.schemas.bbs import (
    BBSBarCreate, BBSBarUpdate, BBSBarOut, CuttingListItem, BBSScheduleOut,
    BeamDetailingRequest, BeamDetailingOut, BeamDetailingSaveOut,
)
from app.dependencies import get_current_user
from app.utils.bbs_calculator import BBSCalculator
from app.utils.bbs_schedule import build_bbs_schedule
from app.utils.beam_detailing import detail_beam

router = APIRouter(prefix="/projects/{project_id}/bbs", tags=["bbs"])


async def _check_project(project_id: UUID, user: User, db: AsyncSession):
    result = await db.execute(select(Project).where(Project.id == project_id, Project.user_id == user.id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")


def _bar_mark(index: int) -> str:
    return f"B{index}"


def _enrich(bar: BBSBar, standard: str = "EBCS_3") -> dict:
    raw = {
        "bar_shape": bar.bar_shape,
        "clear_length_m": float(bar.clear_length_m),
        "bar_diameter_mm": bar.bar_diameter_mm,
        "hook_length_mm": bar.hook_length_mm or 0,
        "cover_top_mm": bar.cover_top_mm or 50,
        "cover_bottom_mm": bar.cover_bottom_mm or 50,
        "quantity": bar.quantity,
    }
    enriched = BBSCalculator.enrich_bar(raw, standard)
    return {
        "id": bar.id,
        "project_id": bar.project_id,
        "bar_mark": bar.bar_mark,
        "member_name": bar.member_name,
        "bar_diameter_mm": bar.bar_diameter_mm,
        "bar_shape": bar.bar_shape,
        "quantity": bar.quantity,
        "clear_length_m": float(bar.clear_length_m),
        "hook_length_mm": bar.hook_length_mm,
        "cover_top_mm": bar.cover_top_mm,
        "cover_bottom_mm": bar.cover_bottom_mm,
        "lap_length_mm": enriched["lap_length_mm"],
        "cutting_length_m": enriched["cutting_length_m"],
        "weight_per_unit_kg": enriched["weight_per_unit_kg"],
        "total_weight_kg": enriched["total_weight_kg"],
        "section": bar.section,
        "notes": bar.notes,
        "created_at": bar.created_at,
    }


@router.get("", response_model=list[BBSBarOut])
async def list_bars(project_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _check_project(project_id, user, db)
    result = await db.execute(select(BBSBar).where(BBSBar.project_id == project_id))
    bars = result.scalars().all()
    return [_enrich(b) for b in bars]


@router.post("", response_model=BBSBarOut, status_code=status.HTTP_201_CREATED)
async def add_bar(project_id: UUID, payload: BBSBarCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _check_project(project_id, user, db)

    # Auto-generate bar mark
    count_result = await db.execute(select(BBSBar).where(BBSBar.project_id == project_id))
    count = len(count_result.scalars().all())

    lap = BBSCalculator.calculate_lap_length(payload.bar_diameter_mm, payload.standard)

    bar = BBSBar(
        project_id=project_id,
        bar_mark=_bar_mark(count + 1),
        member_name=payload.member_name,
        bar_diameter_mm=payload.bar_diameter_mm,
        bar_shape=payload.bar_shape,
        quantity=payload.quantity,
        clear_length_m=payload.clear_length_m,
        hook_length_mm=payload.hook_length_mm,
        bend_deduction_mm=payload.bend_deduction_mm,
        cover_top_mm=payload.cover_top_mm,
        cover_bottom_mm=payload.cover_bottom_mm,
        lap_length_mm=lap,
        section=payload.section,
        notes=payload.notes,
    )
    db.add(bar)
    await db.commit()
    await db.refresh(bar)
    return _enrich(bar)


@router.put("/{bar_id}", response_model=BBSBarOut)
async def update_bar(project_id: UUID, bar_id: UUID, payload: BBSBarUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _check_project(project_id, user, db)
    result = await db.execute(select(BBSBar).where(BBSBar.id == bar_id, BBSBar.project_id == project_id))
    bar = result.scalar_one_or_none()
    if not bar:
        raise HTTPException(status_code=404, detail="Bar not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(bar, field, value)
    await db.commit()
    await db.refresh(bar)
    return _enrich(bar)


@router.delete("/{bar_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bar(project_id: UUID, bar_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _check_project(project_id, user, db)
    result = await db.execute(select(BBSBar).where(BBSBar.id == bar_id, BBSBar.project_id == project_id))
    bar = result.scalar_one_or_none()
    if not bar:
        raise HTTPException(status_code=404, detail="Bar not found")
    await db.delete(bar)
    await db.commit()


@router.get("/cutting-list", response_model=list[CuttingListItem])
async def cutting_list(project_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _check_project(project_id, user, db)
    result = await db.execute(select(BBSBar).where(BBSBar.project_id == project_id))
    bars = result.scalars().all()

    groups: dict[tuple, dict] = {}
    for bar in bars:
        enriched = _enrich(bar)
        key = (bar.bar_diameter_mm, enriched["cutting_length_m"])
        if key not in groups:
            groups[key] = {"diameter_mm": bar.bar_diameter_mm, "cutting_length_m": enriched["cutting_length_m"], "total_qty": 0, "total_weight_kg": 0.0}
        groups[key]["total_qty"] += bar.quantity
        groups[key]["total_weight_kg"] = round(groups[key]["total_weight_kg"] + enriched["total_weight_kg"], 3)

    return list(groups.values())


@router.get("/schedule", response_model=BBSScheduleOut)
async def bbs_schedule(project_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Ethiopian-format Bar Bending Schedule: rows grouped by section with
    subtotals, summary by diameter, and grand total (presentation of the
    same enriched BBS bars — no separate calculation)."""
    await _check_project(project_id, user, db)
    result = await db.execute(select(BBSBar).where(BBSBar.project_id == project_id))
    bars = result.scalars().all()
    return build_bbs_schedule([_enrich(b) for b in bars])


@router.post("/beam-detailing/preview", response_model=BeamDetailingOut)
async def beam_detailing_preview(
    project_id: UUID,
    payload: BeamDetailingRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Validate a beam and compute preliminary quantities. Persists nothing;
    use /beam-detailing to save bars into the BBS for QS review sync."""
    await _check_project(project_id, user, db)
    return detail_beam(payload)


@router.post(
    "/beam-detailing",
    response_model=BeamDetailingSaveOut,
    status_code=status.HTTP_201_CREATED,
)
async def beam_detailing_save(
    project_id: UUID,
    payload: BeamDetailingRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save a detailed beam as BBS bars (member = beam mark) with an audit
    record. Quantities only reach BOQ suggestions after the existing
    sync-to-boq step creates PENDING suggestions for QS review."""
    from app.db.models_phase2 import AuditLog

    await _check_project(project_id, user, db)
    beam = detail_beam(payload)

    count_result = await db.execute(select(BBSBar).where(BBSBar.project_id == project_id))
    next_mark = len(count_result.scalars().all()) + 1

    created: list[BBSBar] = []
    for line in beam["lines"]:
        bar = BBSBar(
            project_id=project_id,
            bar_mark=_bar_mark(next_mark),
            member_name=payload.member_name,
            bar_diameter_mm=line["bar_diameter_mm"],
            bar_shape=line["bar_shape"],
            quantity=line["quantity"],
            clear_length_m=line["clear_length_m"],
            hook_length_mm=line["hook_length_mm"],
            bend_deduction_mm=0,
            cover_top_mm=payload.cover_mm,
            cover_bottom_mm=payload.cover_mm,
            lap_length_mm=line["lap_length_mm"] or 0,
            section=payload.section,
            notes=(
                f"Beam detailing {payload.member_name} ({line['role']}): "
                f"cutting {line['cutting_length_m']} m/bar — preliminary, QS check required"
            ),
        )
        db.add(bar)
        created.append(bar)
        next_mark += 1

    db.add(AuditLog(
        project_id=project_id,
        user_id=user.id,
        action="BEAM_DETAILING_SAVED_TO_BBS",
        entity_type="BBSBar",
        description=(
            f"Beam {payload.member_name} ({payload.width_mm}x{payload.depth_mm}mm, "
            f"span {payload.clear_span_m}m) saved as {len(created)} BBS bars, "
            f"preliminary total {beam['total_weight_kg']} kg"
        ),
    ))
    await db.commit()
    for bar in created:
        await db.refresh(bar)

    return {
        "message": f"Saved beam {payload.member_name} as {len(created)} BBS bars",
        "bars_created": len(created),
        "bars": [_enrich(bar) for bar in created],
        "beam": beam,
    }


@router.post("/sync-to-boq", status_code=status.HTTP_201_CREATED)
async def sync_to_boq(
    project_id: UUID,
    section: str = Query(default="SUBSTRUCTURE"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create or update pending BBS suggestions, grouped by bar diameter."""
    from app.db.models_phase2 import AuditLog

    section = section.upper()
    await _check_project(project_id, user, db)

    result = await db.execute(
        select(BBSBar).where(
            BBSBar.project_id == project_id,
            BBSBar.section == section,
        )
    )
    bars = result.scalars().all()
    if not bars:
        return {
            "message": f"No BBS bars found for section {section}",
            "count": 0,
            "created": 0,
            "updated": 0,
            "section": section,
        }

    totals: dict[int, float] = {}
    for bar in bars:
        raw = {
            "bar_shape": bar.bar_shape,
            "clear_length_m": float(bar.clear_length_m),
            "bar_diameter_mm": bar.bar_diameter_mm,
            "hook_length_mm": bar.hook_length_mm or 0,
            "cover_top_mm": bar.cover_top_mm or 50,
            "cover_bottom_mm": bar.cover_bottom_mm or 50,
            "quantity": bar.quantity,
        }
        enriched = BBSCalculator.enrich_bar(raw)
        diameter = bar.bar_diameter_mm
        totals[diameter] = totals.get(diameter, 0.0) + enriched["total_weight_kg"]

    # Reuse pending suggestions produced by either historical sync implementation.
    # Approved, rejected, and edited review decisions are never overwritten.
    pending_result = await db.execute(
        select(SuggestedQuantity)
        .where(
            SuggestedQuantity.project_id == project_id,
            SuggestedQuantity.section == section,
            SuggestedQuantity.status == "PENDING",
        )
        .order_by(SuggestedQuantity.created_at)
    )
    pending_bbs = [
        suggestion
        for suggestion in pending_result.scalars().all()
        if suggestion.source_layer == "BBS"
        or (suggestion.notes or "").startswith(
            ("Source: BBS sync", "Auto-synced from BBS total")
        )
    ]

    created_count = 0
    updated_count = 0
    for diameter, weight_kg in sorted(totals.items()):
        values = {
            "discipline": "STRUCTURAL",
            "element_category": "REINFORCEMENT",
            "description": f"High yield deformed bar Ø{diameter}mm (from BBS)",
            "quantity_value": round(weight_kg, 3),
            "quantity_unit": "kg",
            "section": section,
            "source_layer": "BBS",
            "confidence": 1.0,
            "notes": f"Source: BBS sync — {section} — Ø{diameter}mm",
            "status": "PENDING",
        }
        suggestion = next(
            (
                item
                for item in pending_bbs
                if f"Ø{diameter}mm" in (item.description or "")
            ),
            None,
        )
        if suggestion is None:
            db.add(SuggestedQuantity(project_id=project_id, **values))
            created_count += 1
        else:
            for field, value in values.items():
                setattr(suggestion, field, value)
            updated_count += 1

    db.add(AuditLog(
        project_id=project_id,
        user_id=user.id,
        action="BBS_SYNCED_TO_SUGGESTIONS",
        entity_type="SuggestedQuantity",
        description=(
            f"BBS steel totals synced for {section}: {len(totals)} groups, "
            f"{created_count} created, {updated_count} updated"
        ),
    ))
    await db.commit()

    return {
        "message": f"Synced {len(totals)} reinforcement totals to suggestions",
        "count": len(totals),
        "created": created_count,
        "updated": updated_count,
        "section": section,
    }
