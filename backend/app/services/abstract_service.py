"""Abstracting (Stage A) — FederatedQuantity -> AbstractItem groupings.

Abstracting groups approved takeoff quantities by item key (section A/B +
category + unit). Completeness is two-way (TAKEOFF_STRUCTURE §2/§4):
every federated row lands in exactly one abstract item, and the BOQ
duplicate-link check flags any source feeding more than one BOQ line
(the Set 3/4 disease: one takeoff cell billed under two BOQ items).
"""
from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import FederatedQuantity
from app.services.promotion_service import _item_key


def key_of(row: FederatedQuantity) -> str:
    """Stable abstracting group key for a federated row."""
    if row.item_key:
        return row.item_key
    return _item_key(row.section, row.element_category, row.quantity_unit)


async def build_abstract(db: AsyncSession, project_id: UUID) -> dict:
    """Group all federated quantities of a project into abstract items."""
    res = await db.execute(
        select(FederatedQuantity).where(FederatedQuantity.project_id == project_id)
    )
    rows = res.scalars().all()

    groups: dict[str, dict] = {}
    for row in rows:
        key = key_of(row)
        g = groups.setdefault(key, {
            "item_key": key,
            "section": (row.section or "").upper(),
            "category": row.element_category,
            "unit": row.quantity_unit,
            "description": row.element_description,
            "total_quantity": 0.0,
            "source_count": 0,
            "federated_ids": [],
            "source_refs": [],
            "units_seen": set(),
        })
        g["total_quantity"] += float(row.quantity_value)
        g["source_count"] += 1
        g["federated_ids"].append(str(row.id))
        g["source_refs"].append(
            {"pool": row.source_pool, "ref": row.source_ref})
        g["units_seen"].add(row.quantity_unit)

    items = []
    mixed_unit_keys = []
    for key in sorted(groups):
        g = groups[key]
        g["total_quantity"] = round(g["total_quantity"], 3)
        units = sorted(g.pop("units_seen"))
        if len(units) > 1:
            mixed_unit_keys.append(key)
        items.append(g)

    mapped = sum(g["source_count"] for g in items)
    return {
        "project_id": str(project_id),
        "items": items,
        "totals": {
            "federated_rows": len(rows),
            "mapped_rows": mapped,
            "unmapped_rows": len(rows) - mapped,
            "abstract_items": len(items),
        },
        "flags": [
            {"code": "MIXED_UNITS_IN_GROUP", "item_key": k,
             "detail": "same item_key carries multiple units — QS to split"}
            for k in mixed_unit_keys
        ],
    }


def find_duplicate_links(links: dict[str, list[str]]) -> list[dict]:
    """Flag any source ref feeding more than one BOQ line.

    `links` maps a takeoff/source reference to the BOQ item ids it feeds.
    One source -> exactly one BOQ line (TAKEOFF_STRUCTURE §4); duplicates
    double-bill the quantity (Sets 3–4 stage-cell pattern).
    """
    flags = []
    for ref, boq_ids in sorted(links.items()):
        if len(boq_ids) > 1:
            flags.append({
                "code": "DUPLICATE_LINK",
                "source_ref": ref,
                "boq_items": sorted(boq_ids),
                "detail": "one takeoff source feeds multiple BOQ lines — quantity double-billed",
            })
    return flags
