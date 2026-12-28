"""Stage A promotion writer — unified review pools -> FederatedQuantity.

Before Stage A there was NO code creating FederatedQuantity rows: the
measurements/BBS pool (`SuggestedQuantity`) and the extraction pool
(`QuantitySuggestion`) were reviewed separately, and BOQ generation read
a table nothing ever wrote. This service is the single promotion path:

- reads QS-approved rows from BOTH pools (status APPROVED / EDITED),
- upserts one FederatedQuantity per source row (idempotent: re-running
  promotion updates in place, never duplicates),
- stamps provenance (source_pool + source_ref + item_key) on every row,
- reports skips explicitly (approved row with no usable quantity) —
  nothing is dropped silently.
"""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import FederatedQuantity, SuggestedQuantity
from app.db.models_phase3 import QuantitySuggestion

APPROVED_STATUSES = ("APPROVED", "EDITED")
POOL_SUGGESTED = "suggested"
POOL_QS = "quantity_suggestion"


def _norm_unit(unit: str) -> str:
    return (unit or "").strip().lower().replace("m²", "m2").replace("m³", "m3")


def _item_key(section: str, category: str, unit: str) -> str:
    return f"{(section or '').strip().upper()}|{(category or '').strip().lower()}|{_norm_unit(unit)}"


async def _upsert(
    db: AsyncSession,
    project_id: UUID,
    *,
    pool: str,
    ref: str,
    discipline: str,
    category: str,
    description: str,
    quantity: float,
    unit: str,
    section: str,
    drawing_id,
    source_layer: str | None,
    suggested_quantity_id=None,
    quantity_suggestion_id=None,
    notes: str | None = None,
) -> str:
    """Insert or update the federated row for one source ref."""
    key = _item_key(section, category, unit)
    result = await db.execute(
        select(FederatedQuantity).where(
            FederatedQuantity.project_id == project_id,
            FederatedQuantity.source_pool == pool,
            FederatedQuantity.source_ref == ref,
        )
    )
    row = result.scalar_one_or_none()
    created = row is None
    if created:
        row = FederatedQuantity(project_id=project_id)
        db.add(row)
    row.drawing_id = drawing_id
    row.suggested_quantity_id = suggested_quantity_id
    row.quantity_suggestion_id = quantity_suggestion_id
    row.source_pool = pool
    row.source_ref = ref
    row.item_key = key
    row.discipline = discipline
    row.element_category = category
    row.element_description = description
    row.quantity_value = quantity
    row.quantity_unit = unit
    row.section = (section or "").strip().upper() or "UNSECTIONED"
    row.source_layer = source_layer
    row.is_verified = True
    row.notes = notes
    return "created" if created else "updated"


async def promote_approved_quantities(
    db: AsyncSession, project_id: UUID
) -> dict:
    """Promote every QS-approved row from both pools. Returns a report.

    Idempotent: safe to re-run. The writer is the ONLY path into
    FederatedQuantity (engine reads federated only — Stage A rule).
    """
    report = {
        "created": 0,
        "updated": 0,
        "skipped": [],
        "by_pool": {POOL_SUGGESTED: {"created": 0, "updated": 0},
                    POOL_QS: {"created": 0, "updated": 0}},
    }

    async def _apply(outcome: str, pool: str) -> None:
        report[outcome] += 1
        report["by_pool"][pool][outcome] += 1

    # Pool 1: measurements / BBS (SuggestedQuantity)
    res = await db.execute(
        select(SuggestedQuantity).where(
            SuggestedQuantity.project_id == project_id,
            SuggestedQuantity.status.in_(APPROVED_STATUSES),
        )
    )
    for sq in res.scalars().all():
        if sq.quantity_value is None:
            report["skipped"].append(
                {"pool": POOL_SUGGESTED, "ref": str(sq.id),
                 "reason": "approved but quantity_value is null"})
            continue
        outcome = await _upsert(
            db, project_id,
            pool=POOL_SUGGESTED, ref=str(sq.id),
            discipline=sq.discipline,
            category=sq.element_category,
            description=sq.description,
            quantity=float(sq.quantity_value),
            unit=sq.quantity_unit,
            section=sq.section or "UNSECTIONED",
            drawing_id=sq.drawing_id,
            source_layer=sq.source_layer,
            suggested_quantity_id=sq.id,
            notes=sq.notes,
        )
        await _apply(outcome, POOL_SUGGESTED)

    # Pool 2: DXF extraction (QuantitySuggestion)
    res = await db.execute(
        select(QuantitySuggestion).where(
            QuantitySuggestion.project_id == project_id,
            QuantitySuggestion.status.in_(APPROVED_STATUSES),
        )
    )
    for qs in res.scalars().all():
        qty = qs.final_quantity if qs.final_quantity is not None else qs.final_value
        if qty is None:
            report["skipped"].append(
                {"pool": POOL_QS, "ref": str(qs.id),
                 "reason": "approved but final_quantity and final_value are null"})
            continue
        category = qs.task_key or "UNCLASSIFIED"
        # No section column exists on this pool: derive from task_key so
        # abstracting groups stay meaningful; provenance keeps the origin.
        section = (qs.task_key or qs.discipline or "UNSECTIONED").upper()
        outcome = await _upsert(
            db, project_id,
            pool=POOL_QS, ref=str(qs.id),
            discipline=qs.discipline,
            category=category,
            description=qs.task_label or category,
            quantity=float(qty),
            unit=qs.unit or "nr",
            section=section,
            drawing_id=qs.drawing_id,
            source_layer=qs.source_layer or qs.source_block,
            quantity_suggestion_id=qs.id,
            notes=qs.notes,
        )
        await _apply(outcome, POOL_QS)

    await db.commit()
    return report
