from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.db.models import Rate, Project, User
from app.dependencies import get_current_user
from app.utils.exporters import export_rates_excel
from app.utils.direct_cost import (
    edition_label,
    parse_edition,
    rate_source_for,
    validate_direct_cost_items,
)
from pydantic import BaseModel, Field
from uuid import UUID
from typing import Any
import openpyxl
import io

router = APIRouter(tags=["rates"])


class RateCreate(BaseModel):
    item_code: str | None = None
    description: str
    unit: str
    rate_per_unit: float
    rate_source: str | None = None
    region: str | None = "Addis Ababa"


class RateUpdate(BaseModel):
    description: str | None = None
    unit: str | None = None
    rate_per_unit: float | None = None
    rate_source: str | None = None
    region: str | None = None


class RateOutFull(BaseModel):
    id: UUID
    project_id: UUID | None
    item_code: str | None
    description: str
    unit: str
    rate_per_unit: float
    rate_source: str | None
    region: str | None
    created_at: Any
    model_config = {"from_attributes": True}


async def _check_project(project_id: UUID, user: User, db: AsyncSession) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(404, "Project not found")
    return project


class DirectCostItemIn(BaseModel):
    item_code: str
    description: str
    unit: str
    rate_per_unit: float


class DirectCostImportIn(BaseModel):
    year_ec: int = Field(ge=2000, le=2100)
    quarter: int = Field(ge=1, le=4)
    source_document: str | None = None
    region: str = "Addis Ababa"
    items: list[DirectCostItemIn] = Field(min_length=1)


class DirectCostImportOut(BaseModel):
    edition: str
    created: int
    updated: int
    skipped: int


class RateEditionOut(BaseModel):
    edition: str
    region: str | None
    items: int


# ── Global rate database ─────────────────────────────────────────────────────

@router.get("/rates/database", response_model=list[RateOutFull])
async def get_global_rates(
    edition: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return the pre-loaded global rate database (project_id IS NULL).

    Optional ``edition`` filter (e.g. ``AA-DC 2019-Q1``) selects one
    quarterly Direct Cost edition; without it all editions are returned.
    """
    stmt = select(Rate).where(Rate.project_id.is_(None))
    if edition:
        stmt = stmt.where(Rate.rate_source.ilike(f"%{edition}%"))
    result = await db.execute(stmt.order_by(Rate.item_code))
    return result.scalars().all()


@router.get("/rates/editions", response_model=list[RateEditionOut])
async def list_rate_editions(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """List imported Direct Cost editions with item counts (for selection UI)."""
    result = await db.execute(select(Rate).where(Rate.project_id.is_(None)))
    counts: dict[tuple[str, str | None], int] = {}
    for rate in result.scalars().all():
        edition = parse_edition(rate.rate_source)
        if edition:
            counts[(edition, rate.region)] = counts.get((edition, rate.region), 0) + 1
    return [
        RateEditionOut(edition=edition, region=region, items=count)
        for (edition, region), count in sorted(counts.items(), reverse=True)
    ]


@router.post("/rates/import-direct-cost", response_model=DirectCostImportOut, status_code=status.HTTP_201_CREATED)
async def import_direct_cost(
    payload: DirectCostImportIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Import one quarterly Direct Cost edition as global rates (ADMIN only).

    All-or-nothing validation: any invalid row rejects the whole import with
    row-level errors. Re-importing the same edition is idempotent — unchanged
    rows are skipped, changed rates updated. Different quarters coexist as
    separate editions (history is never overwritten).
    """
    if user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Only ADMIN users can import government rate editions")

    edition = edition_label(payload.year_ec, payload.quarter)
    rate_source = rate_source_for(edition, payload.source_document)
    items = [item.model_dump() for item in payload.items]
    valid, errors = validate_direct_cost_items(items)
    if errors:
        raise HTTPException(
            status_code=422,
            detail={"message": "Direct Cost validation failed; nothing imported", "errors": errors},
        )

    existing_result = await db.execute(
        select(Rate).where(
            Rate.project_id.is_(None),
            Rate.rate_source == rate_source,
            Rate.region == payload.region,
        )
    )
    existing = {r.item_code: r for r in existing_result.scalars().all()}

    created = updated = skipped = 0
    for item in valid:
        current = existing.get(item["item_code"])
        if current is None:
            db.add(Rate(
                project_id=None,
                item_code=item["item_code"],
                description=item["description"],
                unit=item["unit"],
                rate_per_unit=item["rate_per_unit"],
                rate_source=rate_source,
                region=payload.region,
            ))
            created += 1
        elif abs(float(current.rate_per_unit) - item["rate_per_unit"]) < 0.005 \
                and current.description == item["description"] and current.unit == item["unit"]:
            skipped += 1
        else:
            current.description = item["description"]
            current.unit = item["unit"]
            current.rate_per_unit = item["rate_per_unit"]
            updated += 1

    await db.commit()
    return DirectCostImportOut(edition=edition, created=created, updated=updated, skipped=skipped)


# ── Project-specific rate library ─────────────────────────────────────────────

@router.get("/projects/{project_id}/rates", response_model=list[RateOutFull])
async def list_project_rates(
    project_id: UUID,
    region: str | None = None,
    search: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all rates for a project (project-specific + global)."""
    await _check_project(project_id, user, db)
    stmt = select(Rate).where(
        (Rate.project_id == project_id) | (Rate.project_id.is_(None))
    )
    if region:
        stmt = stmt.where(Rate.region == region)
    if search:
        stmt = stmt.where(Rate.description.ilike(f"%{search}%"))
    result = await db.execute(stmt.order_by(Rate.item_code))
    return result.scalars().all()


@router.post(
    "/projects/{project_id}/rates",
    response_model=RateOutFull,
    status_code=status.HTTP_201_CREATED,
)
async def create_project_rate(
    project_id: UUID,
    payload: RateCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a project-specific rate."""
    await _check_project(project_id, user, db)
    rate = Rate(
        project_id=project_id,
        item_code=payload.item_code,
        description=payload.description,
        unit=payload.unit,
        rate_per_unit=payload.rate_per_unit,
        rate_source=payload.rate_source,
        region=payload.region,
    )
    db.add(rate)
    await db.commit()
    await db.refresh(rate)
    return rate


@router.put("/projects/{project_id}/rates/{rate_id}", response_model=RateOutFull)
async def update_project_rate(
    project_id: UUID,
    rate_id: UUID,
    payload: RateUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_project(project_id, user, db)
    result = await db.execute(
        select(Rate).where(Rate.id == rate_id, Rate.project_id == project_id)
    )
    rate = result.scalar_one_or_none()
    if not rate:
        raise HTTPException(404, "Rate not found or is a global rate (cannot edit)")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(rate, field, value)
    await db.commit()
    await db.refresh(rate)
    return rate


@router.delete("/projects/{project_id}/rates/{rate_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_rate(
    project_id: UUID,
    rate_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_project(project_id, user, db)
    result = await db.execute(
        select(Rate).where(Rate.id == rate_id, Rate.project_id == project_id)
    )
    rate = result.scalar_one_or_none()
    if not rate:
        raise HTTPException(404, "Rate not found or is a global rate (cannot delete)")
    await db.delete(rate)
    await db.commit()


@router.get("/projects/{project_id}/rates/export-excel")
async def export_project_rates_to_excel(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await _check_project(project_id, user, db)
    result = await db.execute(
        select(Rate).where(Rate.project_id == project_id).order_by(Rate.item_code)
    )
    rates = result.scalars().all()
    rate_dicts = [
        {
            "item_code": r.item_code,
            "description": r.description,
            "unit": r.unit,
            "rate_per_unit": float(r.rate_per_unit),
            "rate_source": r.rate_source,
            "region": r.region,
        }
        for r in rates
    ]
    xlsx_bytes = export_rates_excel(rate_dicts, project.name)
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="Rates_{project.name}.xlsx"'},
    )


@router.post("/projects/{project_id}/rates/import-excel", status_code=status.HTTP_201_CREATED)
async def import_project_rates_from_excel(
    project_id: UUID,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_project(project_id, user, db)

    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(400, "Invalid file format. Please upload an Excel file.")

    content = await file.read()
    wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    ws = wb.active

    imported_count = 0
    # Expected headers: Item Code, Description, Unit, Rate (ETB), Source, Region
    # Skip rows until we find headers or data. Let's assume headers are on row 4 as per export.
    for row in ws.iter_rows(min_row=5, values_only=True):
        if not row or not any(row):
            continue

        # Robust column unpacking
        item_code = row[0] if len(row) > 0 else None
        description = row[1] if len(row) > 1 else None
        unit = row[2] if len(row) > 2 else "Nr"
        rate_val = row[3] if len(row) > 3 else None
        source = row[4] if len(row) > 4 else "Imported"
        region = row[5] if len(row) > 5 else "Addis Ababa"

        if not description or rate_val is None:
            continue

        try:
            rate_numeric = float(rate_val)
        except (ValueError, TypeError):
            continue

        rate = Rate(
            project_id=project_id,
            item_code=str(item_code) if item_code else None,
            description=str(description),
            unit=str(unit) if unit else "Nr",
            rate_per_unit=rate_numeric,
            rate_source=str(source) if source else "Imported",
            region=str(region) if region else "Addis Ababa",
        )
        db.add(rate)
        imported_count += 1

    await db.commit()
    return {"message": f"Successfully imported {imported_count} rates", "imported": imported_count}
