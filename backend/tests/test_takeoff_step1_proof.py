"""Step 1 earthwork proof (TAKEOFF_STRUCTURE §6 gate 1).

Hand-fed oracle dimensions -> dimension-paper lines; reproduction of QS
targets and anomaly flags, BEFORE any CAD-fed machinery (Step 6).
"""
import pytest

from app.services import takeoff_step1 as s1


def test_ambaye_clearance_topsoil_bulk_backfill():
    out = s1.ambaye_step1()
    lines = {l["description"]: l for l in out["lines"]}
    assert lines["Site clearance (by area occupied)"]["quantity"] == 1277.94
    assert lines["Topsoil strip (200–300 mm spec)"]["quantity"] == 255.588
    assert lines["Backfill around retaining walls (perimeter strip)"]["quantity"] == 1143.596

    bulk = [l for l in out["lines"] if l["description"].startswith("Bulk excavation, stage")]
    assert len(bulk) == 9                      # 8 × 1500 mm + 1300 mm tail (13.3 m)
    assert bulk[0]["quantity"] == 1916.91      # 1277.94 × 1.5
    assert bulk[-1]["quantity"] == 1661.322    # 1277.94 × 1.3
    assert out["checks"]["bulk_total"] == 16996.602
    assert out["checks"]["excavation_plus_topsoil"] == 17252.19


def test_ambaye_disposal_identity_break_flagged():
    out = s1.ambaye_step1()
    d = out["checks"]["disposal"]
    # §02315: 17252.19 − 1143.596 = 16108.594; QS billed 17507.778
    assert d["expected_disposal"] == 16108.594
    assert d["delta"] == pytest.approx(1399.184, abs=0.01)
    assert "IDENTITY_BREAK" in d["flags"]


def test_yordanos_stages_and_duplicate_links():
    out = s1.yordanos_step1()
    bulk = [l for l in out["lines"] if l["description"].startswith("Bulk excavation, stage")]
    assert [l["quantity"] for l in bulk] == [370.74, 370.74, 74.148]
    assert abs(out["checks"]["bulk_total"] - 815.63) < 0.01   # oracle 2dp ROUND

    flags = out["checks"]["duplicate_links"]
    assert len(flags) == 2
    assert {f["source_ref"] for f in flags} == {"Take off!C22", "Take off!C26"}


def test_yordanos_pit_missing_count_flagged_not_zero():
    out = s1.yordanos_step1()
    pit = [l for l in out["lines"] if "Pit excavation" in l["description"]][0]
    assert pit["quantity"] is None
    assert "MISSING_COUNT" in pit["flags"]


def test_dawit_pit_total_reproduces():
    out = s1.dawit_step1()
    assert abs(out["checks"]["pit_total"] - 130.96) < 0.01


def test_pit_line_working_space_visible_and_counted():
    entry = s1.pit_line("F1", count=4, length=2.5, breadth=2.5, depth=1.25)
    # 4 × (2.5+0.5) × (2.5+0.5) × 1.25 = 45.0 (§023134 +250 mm/side in dims)
    assert entry["quantity"] == 45.0
    assert "+0.25+0.25" in entry["expression"]
