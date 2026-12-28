"""
Stage A Federation API — the spine: review pools -> abstract -> BOQ.

POST /projects/{id}/federation/promote            unify pools -> FederatedQuantity
GET  /projects/{id}/federation/abstract           FederatedQuantity -> abstract items
POST /projects/{id}/federation/boq-from-abstract  abstract -> BOQ items (unmatched reported, never silent)
POST /projects/{id}/federation/step1-proof        Step-1 earthwork proof fixtures (dimension paper)

Design rules (TAKEOFF_STRUCTURE §2–§4): engine reads federated only;
one source feeds exactly one BOQ line; unmatched rates are listed,
never silently zero-priced without a flag; promotion is idempotent.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import Project, User, FederatedQuantity, Rate
from app.db.models_phase2 import BOQItem, BOQItemSource
from app.dependencies import get_current_user
from app.services.promotion_service import promote_approved_quantities
from app.services.abstract_service import build_abstract, find_duplicate_links
from app.services import takeoff_step1

router = APIRouter(tags=["federation"])


async def _check_project(project_id: UUID, user: User, db: AsyncSession) -> None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Project not found")


def _norm_unit(unit: str) -> str:
    return (unit or "").strip().lower().replace("m²", "m2").replace("m³", "m3")


def _find_rate(description: str, unit: str, rates: list[Rate]) -> Rate | None:
    """Unit-strict substring match (same spirit as legacy, but explicit)."""
    desc_lower = description.lower()
    want = _norm_unit(unit)
    for rate in rates:
        if _norm_unit(rate.unit) != want:
            continue
        words = [w for w in rate.description.lower().split() if len(w) > 3]
        if words and any(w in desc_lower for w in words):
            return rate
    return None


class BoqFromAbstractPayload(BaseModel):
    section: str | None = None
    auto_match_rates: bool = True


class Step1ProofPayload(BaseModel):
    fixture: str = "ambaye"  # ambaye | yordanos | dawit | all


@router.post("/projects/{project_id}/federation/promote")
async def promote(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Promote QS-approved quantities from BOTH review pools (idempotent)."""
    await _check_project(project_id, user, db)
    return await promote_approved_quantities(db, project_id)


@router.get("/projects/{project_id}/federation/abstract")
async def abstract(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Abstracting: grouped totals + completeness flags."""
    await _check_project(project_id, user, db)
    return await build_abstract(db, project_id)


@router.post("/projects/{project_id}/federation/boq-from-abstract")
async def boq_from_abstract(
    project_id: UUID,
    payload: BoqFromAbstractPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create BOQ items from abstract totals, one source -> one BOQ line.

    Unmatched rates are returned in `unmatched` and stamped on the item
    notes — never silently priced at zero without a flag.
    """
    await _check_project(project_id, user, db)
    abstract = await build_abstract(db, project_id)
    items = abstract["items"]
    if payload.section:
        want = payload.section.upper()
        items = [i for i in items if i["section"].upper() == want]

    rates: list[Rate] = []
    if payload.auto_match_rates:
        res = await db.execute(
            select(Rate).where(
                (Rate.project_id == project_id) | (Rate.project_id.is_(None))
            )
        )
        rates = list(res.scalars().all())

    # Duplicate-link guard: each source ref may feed only one BOQ item.
    fed_res = await db.execute(
        select(FederatedQuantity).where(FederatedQuantity.project_id == project_id)
    )
    fed_by_id = {str(r.id): r for r in fed_res.scalars().all()}

    created, unmatched, links = [], [], {}
    for n, group in enumerate(items, start=1):
        rate_obj = _find_rate(group["description"], group["unit"], rates) if rates else None
        rate_value = float(rate_obj.rate_per_unit) if rate_obj else 0.0
        notes = None
        if payload.auto_match_rates and rate_obj is None:
            notes = "RATE UNMATCHED — QS to price (Stage A: never silent)"
            unmatched.append({
                "item_key": group["item_key"],
                "description": group["description"],
                "unit": group["unit"],
                "quantity": group["total_quantity"],
            })
        item = BOQItem(
            project_id=project_id,
            item_no=str(n),
            section=group["section"] or "UNSECTIONED",
            trade=group["category"],
            description=group["description"],
            unit=group["unit"],
            quantity=group["total_quantity"],
            rate=rate_value,
            amount=round(group["total_quantity"] * rate_value, 2),
            notes=notes,
            created_by=user.id,
        )
        db.add(item)
        await db.flush()
        for fid in group["federated_ids"]:
            row = fed_by_id.get(fid)
            if row is None:
                continue
            ref = f"{row.source_pool}:{row.source_ref}"
            links.setdefault(ref, []).append(item.item_no)
            db.add(BOQItemSource(
                boq_item_id=item.id,
                suggested_quantity_id=row.suggested_quantity_id,
                contribution_quantity=float(row.quantity_value),
                unit=row.quantity_unit,
                notes=ref if row.source_pool else None,
            ))
        created.append(str(item.id))

    await db.commit()
    return {
        "created": len(created),
        "item_ids": created,
        "unmatched": unmatched,
        "duplicate_link_flags": find_duplicate_links(links),
        "abstract_totals": abstract["totals"],
    }


@router.post("/projects/{project_id}/federation/step1-proof")
async def step1_proof(
    project_id: UUID,
    payload: Step1ProofPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Step-1 earthwork proof fixtures (dimension paper + checks)."""
    await _check_project(project_id, user, db)
    name = (payload.fixture or "ambaye").lower()
    if name == "all":
        return {k: fn() for k, fn in takeoff_step1.FIXTURES.items()}
    fn = takeoff_step1.FIXTURES.get(name)
    if fn is None:
        raise HTTPException(404, f"Unknown fixture '{name}' (ambaye|yordanos|dawit|all)")
    return fn()
