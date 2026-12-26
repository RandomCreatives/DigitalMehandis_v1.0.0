"""Direct Cost edition import: validation, idempotency, editions, parser."""

import pytest
from sqlalchemy import select

from app.db.models import User
from app.utils.direct_cost import (
    edition_label,
    normalize_unit,
    parse_edition,
    rate_source_for,
    validate_direct_cost_items,
)
from app.utils.direct_cost_parser import parse_direct_cost_lines

ITEMS = [
    {"item_code": "4.16.6", "description": "dia. 16 mm deformed Bars Super structure Grade-40", "unit": "kg", "rate_per_unit": 145.50},
    {"item_code": "4.2.1", "description": "C-20 Concrete (Mechanical Mix) 1:2:3 with admixture", "unit": "m3", "rate_per_unit": 6421.24},
    {"item_code": "2.2.1", "description": "Bulk excavation in loose & dry soil to depth not exceeding 1.5m", "unit": "m3", "rate_per_unit": 512.75},
]


# ── Pure validation / identity ────────────────────────────────────────────────

def test_normalize_unit_variants():
    assert normalize_unit("m3") == "m³"
    assert normalize_unit("M2") == "m²"
    assert normalize_unit("Kg") == "kg"
    assert normalize_unit("QT") == "quintal"
    assert normalize_unit("cum") == "m³"
    assert normalize_unit("ml") == "m"  # linear metre misread by OCR


def test_edition_identity_roundtrip():
    edition = edition_label(2019, 1)
    assert edition == "AA-DC 2019-Q1"
    source = rate_source_for(edition, "Drive:2019 1st Direct Cost.pdf")
    assert parse_edition(source) == "AA-DC 2019-Q1"
    assert parse_edition("Market Survey 2024") is None


def test_validate_items_accepts_and_normalizes():
    valid, errors = validate_direct_cost_items(ITEMS)
    assert errors == []
    assert valid[1]["unit"] == "m³"


def test_validate_items_rejects_bad_rows():
    bad = [
        {"item_code": "ABC", "description": "bad code", "unit": "kg", "rate_per_unit": 10},
        {"item_code": "1.1", "description": "zero rate", "unit": "kg", "rate_per_unit": 0},
        {"item_code": "1.2", "description": "unknown unit", "unit": "furlong", "rate_per_unit": 5},
        {"item_code": "4.16.6", "description": "first", "unit": "kg", "rate_per_unit": 10},
        {"item_code": "4.16.6", "description": "duplicate", "unit": "kg", "rate_per_unit": 11},
    ]
    valid, errors = validate_direct_cost_items(bad)
    assert [v["item_code"] for v in valid] == ["4.16.6"]  # first of the pair is fine
    assert len(errors) == 4  # bad code, zero rate, unknown unit, duplicate


# ── Parser ────────────────────────────────────────────────────────────────────

def test_parse_bureau_lines_with_wrap_and_commas():
    lines = [
        "Addis Ababa City Design & Construction Works Bureau",
        "4 CONCRETE WORK",
        "4.2.1 C-20 Concrete (Mechanical Mix) 1:2:3 with admixture m3 6,421.24",
        "4.16.6 dia. 16 mm deformed Bars Super structure",
        "(Ethiopia) Grade-40 kg 145.50",
        "Prepared by Gezahegn G.",
        "2.2.1 Bulk excavation in loose & dry soil",
        "to a depth not exceeding 1.5m m3 512.75",
    ]
    items, issues = parse_direct_cost_lines(lines)
    assert [i["item_code"] for i in items] == ["4.2.1", "4.16.6", "2.2.1"]
    assert items[0]["rate_per_unit"] == 6421.24
    assert items[1]["description"].endswith("Grade-40")
    assert items[2]["unit"] == "m3"
    # The rate-less section header "4 CONCRETE WORK" is reported, not imported.
    assert any("item 4" in issue for issue in issues)


# ── API import flow ───────────────────────────────────────────────────────────

async def _register(client, email):
    resp = await client.post("/api/v1/auth/register", json={
        "email": email, "password": "Password123!", "full_name": "Rate User",
    })
    assert resp.status_code in (200, 201), resp.text


async def _login_token(client, email):
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _payload(items=None, rate16=145.50):
    rows = [dict(i) for i in (items or ITEMS)]
    if items is None:
        rows[0]["rate_per_unit"] = rate16
    return {
        "year_ec": 2019,
        "quarter": 1,
        "source_document": "Drive:2019 1st Direct Cost.pdf (test)",
        "region": "Addis Ababa",
        "items": rows,
    }


@pytest.mark.asyncio
async def test_direct_cost_import_admin_flow(client, db_session):
    # Non-admin cannot import government editions.
    await _register(client, "qs@example.com")
    qs_headers = await _login_token(client, "qs@example.com")
    resp = await client.post("/api/v1/rates/import-direct-cost", json=_payload(), headers=qs_headers)
    assert resp.status_code == 403

    # Promote a second user to ADMIN in DB, then login as admin.
    await _register(client, "admin@example.com")
    res = await db_session.execute(select(User).where(User.email == "admin@example.com"))
    admin = res.scalar_one()
    admin.role = "ADMIN"
    await db_session.commit()
    admin_headers = await _login_token(client, "admin@example.com")

    # First import creates all rows.
    resp = await client.post("/api/v1/rates/import-direct-cost", json=_payload(), headers=admin_headers)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["edition"] == "AA-DC 2019-Q1"
    assert (body["created"], body["updated"], body["skipped"]) == (3, 0, 0)

    # Identical re-import is idempotent.
    resp = await client.post("/api/v1/rates/import-direct-cost", json=_payload(), headers=admin_headers)
    assert resp.json()["skipped"] == 3

    # A changed rate updates exactly that row.
    resp = await client.post("/api/v1/rates/import-direct-cost", json=_payload(rate16=150.0), headers=admin_headers)
    assert (resp.json()["created"], resp.json()["updated"], resp.json()["skipped"]) == (0, 1, 2)

    # Invalid payload is rejected all-or-nothing.
    bad = _payload(items=[{"item_code": "XX", "description": "bad", "unit": "kg", "rate_per_unit": 10}])
    resp = await client.post("/api/v1/rates/import-direct-cost", json=bad, headers=admin_headers)
    assert resp.status_code == 422

    # Editions list + filtered database reflect the import.
    resp = await client.get("/api/v1/rates/editions", headers=admin_headers)
    editions = resp.json()
    assert editions[0]["edition"] == "AA-DC 2019-Q1"
    assert editions[0]["items"] == 3

    resp = await client.get("/api/v1/rates/database?edition=AA-DC 2019-Q1", headers=admin_headers)
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 3
    rebar = next(r for r in rows if r["item_code"] == "4.16.6")
    assert float(rebar["rate_per_unit"]) == 150.0
    assert rebar["unit"] == "kg"
