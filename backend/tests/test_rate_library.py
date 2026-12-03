"""Tests for loading the normalised rate library and locking it.

This is the money path, so the tests are explicit about the three governance
rules: provenance is kept, import is idempotent, and a locked set refuses to
change.
"""

import json
import uuid
from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models_cost import RateItem, RateSource
from app.services.rate_library_service import (
    UNIT_FALLBACK,
    RateSetLockedError,
    RateSetNotFoundError,
    get_active_rate_set,
    import_normalized_rates,
    lock_rate_set,
    load_payload,
    rate_set_stats,
)


def _payload(rows=None, title=None, **source_overrides) -> dict:
    source = {
        "title": title or "MoWUD Direct Cost, 3rd Quarter 2018",
        "issuing_authority": "Addis Ababa City Administration",
        "region": "Addis Ababa",
        "fiscal_year": "2018",
        "quarter": "3",
        "currency": "ETB",
        "calendar": "EC",
        "source_date": "2018-03-31",
        "origin": "scanned PDF; amounts repaired from OCR damage",
    }
    source.update(source_overrides)
    return {
        "schema_version": 1,
        "source": source,
        "rows": rows
        if rows is not None
        else [
            {
                "item_no": "4.1.1",
                "description": "C-15 Concrete (Mechanical Mix) 1:2:4",
                "unit": "m³",
                "amount": 18040.92,
                "currency": "ETB",
                "confidence": 1.0,
                "repairs": [],
                "source_file": "Task - Concrete Work.csv",
            },
            {
                "item_no": "4.1.2",
                "description": "C-15 Concrete for Footing, Beam and slab",
                "unit": "m³",
                "amount": 17376.92,
                "currency": "ETB",
                "confidence": 0.9,
                "repairs": ["'I'->'1'", "space used as decimal point"],
                "source_file": "Task - Concrete Work.csv",
            },
        ],
    }


@pytest_asyncio.fixture
async def session(app_engine):
    factory = async_sessionmaker(app_engine, expire_on_commit=False)
    async with factory() as db:
        yield db


@pytest.fixture
def payload_file(tmp_path):
    """Write a normalised payload.

    Each test gets its own rate-set title: the test database is session-scoped,
    and a lock from one test would otherwise leak into the next (which is
    exactly the governance behaviour we want in production, so the tests must
    isolate themselves rather than weaken it).
    """
    title = f"MoWUD Direct Cost Q3 2018 [{uuid.uuid4().hex[:8]}]"

    def _write(payload=None):
        path = tmp_path / "rates_normalized.json"
        path.write_text(
            json.dumps(payload if payload is not None else _payload(title=title)),
            encoding="utf-8",
        )
        return str(path)

    _write.title = title
    return _write


async def _item(session, rate_source_id, item_no):
    """Fetch one item from a specific rate set.

    Scoped deliberately: the test database is session-scoped, so an unscoped
    query would pick up rows from other tests.
    """
    return (
        await session.execute(
            RateItem.__table__.select().where(
                RateItem.rate_source_id == rate_source_id,
                RateItem.item_no == item_no,
            )
        )
    ).first()


# ── Loading ────────────────────────────────────────────────────────────────

def test_load_payload_rejects_the_wrong_shape(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"rates": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="normalised rate payload"):
        load_payload(bad)


@pytest.mark.asyncio
async def test_import_creates_a_dated_rate_set(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()

    assert report.inserted == 2
    assert report.created is True

    source = await session.get(RateSource, report.rate_source_id)
    assert source.title == payload_file.title
    assert source.source_date == date(2018, 3, 31)
    assert source.is_locked is False


@pytest.mark.asyncio
async def test_provenance_is_kept_for_repaired_rows(session, payload_file):
    """A repaired price must carry the exact substitutions that produced it."""
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    assert report.repairs_applied == 1

    item = await _item(session, report.rate_source_id, "4.1.2")
    assert item.repairs == ["'I'->'1'", "space used as decimal point"]
    # A row that needed repair is traceable, not "verified".
    assert item.is_verified is False
    assert item.source_file == "Task - Concrete Work.csv"


@pytest.mark.asyncio
async def test_clean_rows_are_marked_verified(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    item = await _item(session, report.rate_source_id, "4.1.1")
    assert item.is_verified is True
    assert item.repairs is None  # SQL NULL, not the JSON literal "null"


@pytest.mark.asyncio
async def test_stats_separate_verified_from_repaired(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    stats = await rate_set_stats(session, report.rate_source_id)
    assert stats == {"total_items": 2, "verified_items": 1, "repaired_items": 1}


# ── Idempotency ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_reimport_updates_in_place(session, payload_file):
    first = await import_normalized_rates(session, payload_file())
    await session.commit()
    second = await import_normalized_rates(session, payload_file())
    await session.commit()

    assert (second.inserted, second.updated) == (0, 2)
    total = (
        await session.execute(
            RateItem.__table__.select().where(
                RateItem.rate_source_id == first.rate_source_id
            )
        )
    ).all()
    assert len(total) == 2
    assert second.rate_source_id == first.rate_source_id


@pytest.mark.asyncio
async def test_reimport_picks_up_a_changed_price(session, payload_file):
    await import_normalized_rates(session, payload_file())
    await session.commit()

    rows = _payload()["rows"]
    rows[0]["amount"] = 19000.00
    report = await import_normalized_rates(
        session, payload_file(_payload(rows=rows, title=payload_file.title))
    )
    await session.commit()

    item = await _item(session, report.rate_source_id, "4.1.1")
    assert item.direct_cost == 19000.00


@pytest.mark.asyncio
async def test_row_without_a_unit_does_not_duplicate(session, payload_file):
    """The fallback unit must be part of the idempotency key."""
    rows = _payload()["rows"]
    rows.append(
        {
            "item_no": "4.14.4",
            "description": "Wooden scaffolding",
            "unit": None,
            "amount": 117.00,
            "confidence": 0.6,
            "repairs": [],
        }
    )
    first = await import_normalized_rates(
        session, payload_file(_payload(rows=rows, title=payload_file.title))
    )
    await session.commit()
    again = await import_normalized_rates(
        session, payload_file(_payload(rows=rows, title=payload_file.title))
    )
    await session.commit()

    assert again.inserted == 0
    assert again.rate_source_id == first.rate_source_id
    item = await _item(session, first.rate_source_id, "4.14.4")
    assert item.unit == UNIT_FALLBACK


@pytest.mark.asyncio
async def test_duplicate_source_item_numbers_are_distinct_rows(session, payload_file):
    """4.13.6 appears twice in the source with different prices — keep both."""
    rows = [
        {
            "item_no": "4.13.6",
            "description": "Ready mix C-25 with pump",
            "unit": "m³",
            "amount": 23106.85,
            "confidence": 1.0,
            "repairs": [],
        },
        {
            "item_no": "4.13.6",
            "description": "Ready mix C-25 without pump",
            "unit": "m³",
            "amount": 22556.85,
            "confidence": 1.0,
            "repairs": [],
        },
    ]
    report = await import_normalized_rates(
        session, payload_file(_payload(rows=rows, title=payload_file.title))
    )
    await session.commit()
    assert report.inserted == 2


# ── Locking ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_locked_set_refuses_reimport(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    await lock_rate_set(session, report.rate_source_id, reason="priced tender T-1")
    await session.commit()

    with pytest.raises(RateSetLockedError, match="locked"):
        await import_normalized_rates(session, payload_file())


@pytest.mark.asyncio
async def test_locked_set_can_be_overridden_deliberately(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    await lock_rate_set(session, report.rate_source_id, reason="priced tender T-1")
    await session.commit()

    again = await import_normalized_rates(session, payload_file(), allow_locked=True)
    assert again.updated == 2


@pytest.mark.asyncio
async def test_lock_records_when_and_why(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    source = await lock_rate_set(
        session, report.rate_source_id, reason="priced tender T-2026-014"
    )
    await session.commit()

    assert source.is_locked is True
    assert source.locked_at is not None
    assert source.locked_reason == "priced tender T-2026-014"


@pytest.mark.asyncio
async def test_locking_twice_is_a_no_op(session, payload_file):
    report = await import_normalized_rates(session, payload_file())
    await session.commit()
    first = await lock_rate_set(session, report.rate_source_id, reason="first")
    stamp = first.locked_at
    second = await lock_rate_set(session, report.rate_source_id, reason="second")
    await session.commit()

    assert second.locked_at == stamp
    assert second.locked_reason == "first"


@pytest.mark.asyncio
async def test_lock_unknown_set_raises(session):
    with pytest.raises(RateSetNotFoundError):
        await lock_rate_set(session, uuid.uuid4(), reason="nope")


# ── Active set selection ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_active_set_prefers_the_newest_locked_set(session, payload_file):
    older = await import_normalized_rates(
        session,
        payload_file(
            _payload(quarter="2", source_date="2017-12-31", title=payload_file.title)
        ),
    )
    await session.commit()
    newer = await import_normalized_rates(
        session,
        payload_file(
            _payload(quarter="3", source_date="2018-03-31", title=payload_file.title)
        ),
    )
    await session.commit()
    assert older.rate_source_id != newer.rate_source_id

    # This test is about selection among *eligible* sets, and the test database
    # is shared, so retire anything other tests left behind -- but keep the two
    # created above.
    keep = [older.rate_source_id, newer.rate_source_id]
    await session.execute(
        RateSource.__table__.update()
        .where(RateSource.__table__.c.id.notin_(keep))
        .values(is_active=False)
    )
    await session.commit()

    active = await get_active_rate_set(session)
    assert active.id == newer.rate_source_id

    # A locked set wins even if it is older: it priced a tender.
    await lock_rate_set(session, older.rate_source_id, reason="tender")
    await session.commit()
    active = await get_active_rate_set(session)
    assert active.id == older.rate_source_id
