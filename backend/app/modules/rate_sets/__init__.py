"""
Rate sets — versioned, dated, lockable rate libraries.

  GET    /rate-sets                     — list sets with item counts and lock state
  GET    /rate-sets/active              — the set new tenders should price from
  POST   /rate-sets/import              — import a normalised payload (admin)
  POST   /rate-sets/{id}/lock           — freeze a set that priced a tender
  GET    /rate-sets/{id}/items          — browse items with provenance
  GET    /rate-sets/{id}/stats          — verified vs repaired counts

Why locking matters: a tender priced on Q3 rates must not silently repoint to
Q4 when someone re-imports. Once a set is used in a submitted tender it is
frozen, and changing it takes a deliberate override.
"""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_cost import RateItem, RateSource
from app.db.session import get_db
from app.dependencies import get_current_user
from app.db.models import User
from app.services.rate_library_service import (
    RateSetLockedError,
    RateSetNotFoundError,
    get_active_rate_set,
    import_normalized_rates,
    lock_rate_set,
    rate_set_stats,
)

router = APIRouter(prefix="/rate-sets", tags=["rate-sets"])

class RateSetOut(BaseModel):
    id: uuid.UUID
    title: str
    issuing_authority: str | None = None
    region: str | None = None
    fiscal_year: str | None = None
    quarter: str | None = None
    currency: str = "ETB"
    source_date: str | None = None
    is_active: bool = True
    is_locked: bool = False
    locked_reason: str | None = None
    item_count: int = 0

    model_config = {"from_attributes": True}


class ImportRequest(BaseModel):
    #: Path to a normalised payload produced by scripts/normalize_rates.py.
    path: str
    allow_locked: bool = False
    prune_missing: bool = False


class LockRequest(BaseModel):
    reason: str


class RateItemOut(BaseModel):
    id: uuid.UUID
    item_no: str | None
    description: str
    unit: str
    direct_cost: float
    currency: str = "ETB"
    confidence: float = 1.0
    is_verified: bool = False
    #: Which OCR repairs produced this amount; empty for a clean read.
    repairs: list[str] | None = None
    source_file: str | None = None

    model_config = {"from_attributes": True}


def _require_admin(user: User) -> None:
    """Importing and locking rates is an admin action, not a viewer action."""
    if getattr(user, "role", None) not in ("ADMIN", "QS_PROFESSIONAL"):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Only an ADMIN or QS_PROFESSIONAL may change the rate library.",
        )


async def _counts(db: AsyncSession) -> dict[uuid.UUID, int]:
    rows = await db.execute(
        select(RateItem.rate_source_id, func.count()).group_by(RateItem.rate_source_id)
    )
    return {source_id: count for source_id, count in rows.all()}


def _to_out(source: RateSource, count: int) -> RateSetOut:
    return RateSetOut(
        id=source.id,
        title=source.title,
        issuing_authority=source.issuing_authority,
        region=source.region,
        fiscal_year=source.fiscal_year,
        quarter=source.quarter,
        currency=source.currency or "ETB",
        source_date=source.source_date.isoformat() if source.source_date else None,
        is_active=source.is_active,
        is_locked=source.is_locked,
        locked_reason=source.locked_reason,
        item_count=count,
    )


@router.get("", response_model=list[RateSetOut])
async def list_rate_sets(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sources = (
        await db.execute(
            select(RateSource).order_by(
                RateSource.source_date.desc().nullslast(),
                RateSource.created_at.desc(),
            )
        )
    ).scalars().all()
    counts = await _counts(db)
    return [_to_out(s, counts.get(s.id, 0)) for s in sources]


@router.get("/active", response_model=RateSetOut | None)
async def active_rate_set(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """The set a new tender should price from: locked preferred, newest first."""
    source = await get_active_rate_set(db)
    if source is None:
        return None
    counts = await _counts(db)
    return _to_out(source, counts.get(source.id, 0))


@router.get("/{rate_set_id}/stats")
async def stats(
    rate_set_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    source = await db.get(RateSource, rate_set_id)
    if source is None:
        raise HTTPException(404, "Rate set not found")
    return {**(await rate_set_stats(db, rate_set_id)), "locked": source.is_locked}


@router.get("/{rate_set_id}/items", response_model=list[RateItemOut])
async def list_items(
    rate_set_id: uuid.UUID,
    q: str | None = Query(default=None, description="substring of the description"),
    verified_only: bool = Query(default=False),
    limit: int = Query(default=100, le=500),
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    statement = select(RateItem).where(RateItem.rate_source_id == rate_set_id)
    if q:
        statement = statement.where(RateItem.description.ilike(f"%{q}%"))
    if verified_only:
        statement = statement.where(RateItem.is_verified.is_(True))
    statement = statement.order_by(RateItem.item_no).limit(limit).offset(offset)

    items = (await db.execute(statement)).scalars().all()
    out = []
    for item in items:
        row = RateItemOut.model_validate(item)
        # JSON columns round-trip as either a list or {"repairs": [...]}.
        repairs = item.repairs
        row.repairs = repairs if isinstance(repairs, list) else None
        out.append(row)
    return out


@router.post("/import", status_code=status.HTTP_201_CREATED)
async def import_rates(
    payload: ImportRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Import a normalised payload. Re-running is safe (idempotent)."""
    _require_admin(user)
    if not Path(payload.path).exists():
        raise HTTPException(404, f"No such file: {payload.path}")
    try:
        report = await import_normalized_rates(
            db,
            payload.path,
            allow_locked=payload.allow_locked,
            prune_missing=payload.prune_missing,
        )
    except RateSetLockedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    await db.commit()
    return report.summary()


@router.post("/{rate_set_id}/lock", response_model=RateSetOut)
async def lock(
    rate_set_id: uuid.UUID,
    payload: LockRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Freeze a rate set. Call this the moment it prices a submitted tender."""
    _require_admin(user)
    if not payload.reason.strip():
        raise HTTPException(422, "A reason is required to lock a rate set.")
    try:
        source = await lock_rate_set(db, rate_set_id, reason=payload.reason.strip())
    except RateSetNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    await db.commit()
    counts = await _counts(db)
    return _to_out(source, counts.get(source.id, 0))
