"""
Load the normalised rate library into the database as a versioned rate set.

The pipeline in ``scripts/normalize_rates.py`` produces
``data/rates/normalized/rates_normalized.json``. This service turns that into
rows, and enforces the governance rules that make a rate library trustworthy:

1. **Every row keeps its provenance.** ``repairs`` records exactly which OCR
   substitutions produced the amount, so a price can be audited back to the
   characters the scanner returned.
2. **A set that has been used is locked.** Once a rate set prices a submitted
   tender, re-importing must not change history underneath it.
3. **Import is idempotent.** Re-running with the same source and date updates
   in place rather than duplicating the library.

Everything here is hand-written and deliberately small: this is the money path.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_cost import RateItem, RateSource


#: Stored unit when a source row has none. Kept as one constant so the
#: idempotency key and the insert path cannot drift apart.
UNIT_FALLBACK = "—"


class RateSetLockedError(RuntimeError):
    """Raised when an import would mutate a locked (tender-bound) rate set."""


class RateSetNotFoundError(LookupError):
    """Raised when a named rate set does not exist."""


@dataclass
class ImportReport:
    """What an import actually did. Returned so the caller can log it."""

    rate_source_id: uuid.UUID
    title: str
    created: bool = False
    inserted: int = 0
    updated: int = 0
    skipped_duplicates: int = 0
    skipped_invalid: int = 0
    repairs_applied: int = 0
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> dict:
        return {
            "rate_set": self.title,
            "rate_set_id": str(self.rate_source_id),
            "created": self.created,
            "inserted": self.inserted,
            "updated": self.updated,
            "skipped_duplicates": self.skipped_duplicates,
            "skipped_invalid": self.skipped_invalid,
            "rows_with_repairs": self.repairs_applied,
            "warnings": self.warnings,
        }


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def load_payload(path: str | Path) -> dict:
    """Read and minimally validate a normalised rate payload."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "rows" not in data:
        raise ValueError(
            "Expected a normalised rate payload with a 'rows' list. "
            "Run backend/scripts/normalize_rates.py first."
        )
    return data


async def _get_or_create_source(
    db: AsyncSession, payload: dict, *, create: bool
) -> tuple[RateSource, bool]:
    src = payload.get("source", {})
    title = src.get("title") or "Unnamed rate set"
    fiscal_year = str(src.get("fiscal_year") or "") or None
    quarter = str(src.get("quarter") or "") or None

    # Identity of a rate set: the publication, not the file it came from.
    conditions = [RateSource.title == title]
    if fiscal_year is not None:
        conditions.append(RateSource.fiscal_year == fiscal_year)
    if quarter is not None:
        conditions.append(RateSource.quarter == quarter)

    existing = (
        await db.execute(select(RateSource).where(*conditions))
    ).scalars().first()

    if existing:
        return existing, False
    if not create:
        raise RateSetNotFoundError(
            f"No rate set titled {title!r} (fiscal_year={fiscal_year}, quarter={quarter})."
        )

    source_date = src.get("source_date")
    parsed_date: date | None = None
    if source_date:
        parsed_date = date.fromisoformat(str(source_date)[:10])

    source = RateSource(
        title=title,
        issuing_authority=src.get("issuing_authority"),
        region=src.get("region"),
        fiscal_year=fiscal_year,
        quarter=quarter,
        calendar_system=src.get("calendar", "EC"),
        currency=src.get("currency", "ETB"),
        source_date=parsed_date,
        notes=src.get("origin"),
    )
    db.add(source)
    await db.flush()
    return source, True


async def import_normalized_rates(
    db: AsyncSession,
    path: str | Path,
    *,
    allow_locked: bool = False,
    prune_missing: bool = False,
) -> ImportReport:
    """Import a normalised rate payload into the rate library.

    Args:
        db: an async session. The caller owns the transaction.
        path: path to ``rates_normalized.json``.
        allow_locked: override the lock. Requires a deliberate decision --
            history that priced a tender should not move by accident.
        prune_missing: delete items no longer present in the payload. Off by
            default; a partial re-export should not silently shrink the library.

    Raises:
        RateSetLockedError: the set is locked and ``allow_locked`` is False.
    """
    payload = load_payload(path)
    source, created = await _get_or_create_source(db, payload, create=True)

    if source.is_locked and not allow_locked:
        raise RateSetLockedError(
            f"Rate set {source.title!r} is locked "
            f"({source.locked_reason or 'used in a submitted tender'}). "
            f"Re-import with allow_locked=True only if you intend to change history."
        )

    report = ImportReport(rate_source_id=source.id, title=source.title, created=created)

    existing_rows = (
        await db.execute(select(RateItem).where(RateItem.rate_source_id == source.id))
    ).scalars().all()
    # Source item numbers are not unique (4.13.6 appears twice, 4.13.7 three
    # times with different prices), so key on (item_no, description, unit).
    # The key must use the same unit fallback as the insert path, or a row
    # with no unit re-inserts on every run.
    by_key: dict[tuple[str, str, str], RateItem] = {
        ((r.item_no or ""), r.description, r.unit or UNIT_FALLBACK): r
        for r in existing_rows
    }

    seen: set[tuple[str, str, str]] = set()
    for row in payload["rows"]:
        item_no = str(row.get("item_no") or "")
        description = (row.get("description") or "").strip()
        unit = (row.get("unit") or "").strip()
        amount = row.get("amount")

        if not description or amount is None:
            report.skipped_invalid += 1
            continue
        if not unit:
            report.warnings.append(f"item {item_no or '?'} has no unit; imported anyway")
        try:
            direct_cost = float(amount)
        except (TypeError, ValueError):
            report.skipped_invalid += 1
            continue

        key = (item_no, description, unit or UNIT_FALLBACK)
        if key in seen:
            report.skipped_duplicates += 1
            continue
        seen.add(key)

        repairs = row.get("repairs") or []
        if repairs:
            report.repairs_applied += 1

        confidence = float(row.get("confidence", 1.0))
        target = by_key.get(key)

        if target is None:
            db.add(
                RateItem(
                    rate_source_id=source.id,
                    item_no=item_no or None,
                    description=description,
                    unit=unit or UNIT_FALLBACK,
                    normalized_unit=unit or None,
                    direct_cost=direct_cost,
                    currency=row.get("currency", "ETB"),
                    fiscal_year=source.fiscal_year,
                    confidence=confidence,
                    repairs=repairs or None,
                    source_file=row.get("source_file"),
                    # A row that needed repair is not "verified" by definition;
                    # it is plausible and traceable, which is a lower bar.
                    is_verified=not repairs and confidence >= 1.0,
                )
            )
            report.inserted += 1
        else:
            changed = target.direct_cost != direct_cost
            target.direct_cost = direct_cost
            target.confidence = confidence
            target.repairs = repairs or None
            target.source_file = row.get("source_file")
            target.normalized_unit = unit or None
            if changed:
                # Provenance survives the update: the repair trail is replaced
                # with the new one, never blanked.
                target.is_verified = not repairs and confidence >= 1.0
            report.updated += 1

    if prune_missing:
        stale = [r for k, r in by_key.items() if k not in seen]
        for row in stale:
            await db.delete(row)
        if stale:
            report.warnings.append(f"pruned {len(stale)} rows no longer in the payload")

    await db.flush()
    return report


async def lock_rate_set(
    db: AsyncSession, rate_source_id: uuid.UUID, *, reason: str
) -> RateSource:
    """Freeze a rate set. One-way by design: it priced a tender."""
    source = await db.get(RateSource, rate_source_id)
    if source is None:
        raise RateSetNotFoundError(f"No rate set {rate_source_id}")
    if source.is_locked:
        return source
    source.is_locked = True
    source.locked_at = _utcnow()
    source.locked_reason = reason
    await db.flush()
    return source


async def get_active_rate_set(db: AsyncSession) -> RateSource | None:
    """The most recent active, locked-preferred rate set."""
    result = await db.execute(
        select(RateSource)
        .where(RateSource.is_active.is_(True))
        .order_by(
            RateSource.is_locked.desc(),
            RateSource.source_date.desc().nullslast(),
            RateSource.created_at.desc(),
        )
        .limit(1)
    )
    return result.scalars().first()


async def rate_set_stats(db: AsyncSession, rate_source_id: uuid.UUID) -> dict:
    """Counts that make a rate set's quality legible at a glance."""
    total = await db.scalar(
        select(func.count()).select_from(RateItem).where(
            RateItem.rate_source_id == rate_source_id
        )
    )
    verified = await db.scalar(
        select(func.count()).select_from(RateItem).where(
            RateItem.rate_source_id == rate_source_id,
            RateItem.is_verified.is_(True),
        )
    )
    repaired = await db.scalar(
        select(func.count()).select_from(RateItem).where(
            RateItem.rate_source_id == rate_source_id,
            RateItem.repairs.is_not(None),
        )
    )
    return {
        "total_items": total or 0,
        "verified_items": verified or 0,
        "repaired_items": repaired or 0,
    }
