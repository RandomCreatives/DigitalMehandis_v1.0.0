"""Ethiopian-format BBS schedule: grouping, subtotals, diameter summary, Excel."""

import io
from uuid import uuid4

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.db.models import Project, User
from app.utils.bbs_schedule import build_bbs_schedule
from app.utils.exporters import export_bbs_excel


def _row(mark, member, dia, qty, weight, section):
    return {
        "bar_mark": mark,
        "member_name": member,
        "bar_diameter_mm": dia,
        "bar_shape": "STRAIGHT",
        "quantity": qty,
        "clear_length_m": 2.0,
        "hook_length_mm": 0,
        "cutting_length_m": 2.0,
        "weight_per_unit_kg": weight / qty if qty else 0,
        "total_weight_kg": weight,
        "lap_length_mm": dia * 50,
        "section": section,
        "notes": "",
    }


ROWS = [
    _row("B2", "Column C1", 16, 4, 40.0, "SUPERSTRUCTURE"),
    _row("B1", "Footing F1", 12, 10, 30.0, "SUBSTRUCTURE"),
    _row("B3", "Footing F1", 12, 5, 15.0, "SUBSTRUCTURE"),
    _row("B4", "Beam B1", 16, 2, 10.0, "SUPERSTRUCTURE"),
]


def test_schedule_groups_sections_with_subtotals_and_diameter_summary():
    schedule = build_bbs_schedule(ROWS)

    # SUBSTRUCTURE first, then SUPERSTRUCTURE; rows sorted by member/dia/mark
    assert [g["section"] for g in schedule["sections"]] == ["SUBSTRUCTURE", "SUPERSTRUCTURE"]
    assert [r["bar_mark"] for r in schedule["sections"][0]["rows"]] == ["B1", "B3"]
    assert schedule["sections"][0]["subtotal_kg"] == 45.0
    assert schedule["sections"][0]["total_qty"] == 15
    assert schedule["sections"][1]["subtotal_kg"] == 50.0

    assert schedule["grand_total_kg"] == 95.0
    assert schedule["total_qty"] == 21
    assert schedule["by_diameter"] == [
        {"diameter_mm": 12, "total_qty": 15, "total_weight_kg": 45.0},
        {"diameter_mm": 16, "total_qty": 6, "total_weight_kg": 50.0},
    ]


def test_schedule_empty_rows():
    schedule = build_bbs_schedule([])
    assert schedule["sections"] == []
    assert schedule["by_diameter"] == []
    assert schedule["grand_total_kg"] == 0.0
    assert schedule["total_qty"] == 0


def test_excel_export_has_ethiopian_sheets_and_totals():
    schedule = build_bbs_schedule(ROWS)
    cutting = [
        {"diameter_mm": 16, "cutting_length_m": 2.0, "total_qty": 6, "total_weight_kg": 50.0},
        {"diameter_mm": 12, "cutting_length_m": 2.0, "total_qty": 15, "total_weight_kg": 45.0},
    ]
    data = export_bbs_excel(ROWS, cutting, "Test Project", schedule=schedule)
    wb = load_workbook(io.BytesIO(data))

    assert wb.sheetnames == ["BBS", "Cutting List", "Summary by Diameter"]

    bbs_values = [c.value for row in wb["BBS"].iter_rows() for c in row if c.value is not None]
    assert "SUBSTRUCTURE" in bbs_values
    assert "GRAND TOTAL" in bbs_values
    assert 95.0 in bbs_values

    # Ethiopian column order: Lap before weights on the BBS sheet
    headers = [c.value for c in wb["BBS"][3]]
    assert headers.index("Lap (mm)") < headers.index("Wt/Unit (kg)")

    summary = wb["Summary by Diameter"]
    assert [c.value for c in summary[4]] == [12, 15, 45.0]
    assert [c.value for c in summary[5]] == [16, 6, 50.0]
    assert summary.cell(row=6, column=1).value == "TOTAL"
    assert summary.cell(row=6, column=3).value == 95.0

    # Cutting list sorted by diameter ascending
    cl = wb["Cutting List"]
    assert cl.cell(row=4, column=1).value == 12
    assert cl.cell(row=5, column=1).value == 16


@pytest.fixture
async def auth_header(client):
    await client.post("/api/v1/auth/register", json={
        "email": "schedule@example.com",
        "password": "Password123!",
        "full_name": "Schedule User",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "schedule@example.com",
        "password": "Password123!",
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
async def test_project(db_session, auth_header):
    res = await db_session.execute(select(User).where(User.email == "schedule@example.com"))
    user = res.scalar_one()
    project = Project(id=uuid4(), user_id=user.id, name="Schedule Project", location="Addis Ababa")
    db_session.add(project)
    await db_session.commit()
    return project


@pytest.mark.asyncio
async def test_bbs_schedule_endpoint(client, auth_header, test_project):
    for bar in [
        {"member_name": "Footing F1", "bar_diameter_mm": 12, "bar_shape": "STRAIGHT",
         "quantity": 10, "clear_length_m": 2.0, "section": "SUBSTRUCTURE"},
        {"member_name": "Beam B1", "bar_diameter_mm": 16, "bar_shape": "STRAIGHT",
         "quantity": 4, "clear_length_m": 4.0, "section": "SUPERSTRUCTURE"},
    ]:
        resp = await client.post(f"/api/v1/projects/{test_project.id}/bbs", json=bar, headers=auth_header)
        assert resp.status_code == 201

    resp = await client.get(f"/api/v1/projects/{test_project.id}/bbs/schedule", headers=auth_header)
    assert resp.status_code == 200
    data = resp.json()

    assert [g["section"] for g in data["sections"]] == ["SUBSTRUCTURE", "SUPERSTRUCTURE"]
    assert data["sections"][0]["total_qty"] == 10
    assert data["grand_total_kg"] > 0
    assert [d["diameter_mm"] for d in data["by_diameter"]] == [12, 16]
    assert data["by_diameter"][1]["total_qty"] == 4
