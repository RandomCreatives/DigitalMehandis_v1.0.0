# CAD Test 003 Evaluation — Ambaye / Ambulatory set (Oracle Set 2)

**Date:** 2026-12-28 · **Verdict:** **ADOPT as Oracle Set 2** for the proof
ladder (`docs/TAKEOFF_STRUCTURE.md` §6). Registered as **KB-W20** in
`docs/KNOWLEDGE_BASE.md`. No new software/tool is included in the upload —
it is a drawing set + QS workbook. Client files stay in Drive; nothing is
committed to the repo.

## Inventory (Drive folder "CAD test 003", id `1JZ9Dw67A1LaYS-P4-_YipDl133_i73j_`)

| File | Size | Drive id |
|---|---|---|
| `261125_AR_Ambulatory_cancer_care_and_nuclear_medicine_building.dwg` | 5,687,040 | `1E8RDd-yl00MilpK8QurIx19phdBZ6n5c` |
| `260714_ST_01_Ambulatory_and_Radiation_Vertical_and_Foundation.dwg` | 2,752,064 | `1JFzJCyehjAOV9yaKUs3PS4u9KEoaJ_TX` |
| `260714 ST_02 Ambulatory and Radiation Beam and Slab.dwg` | 4,353,632 | `1o5Y1-IGEz3M4OmwKMbOfibf8RVR4BYGV` |
| `Ambaye Structural Frame work Priced Qty June 10, 2024 (2).xlsx` | 952,345 | `1ghCTMxUEoWVSjEvtZKtSor5jBoMLXj_N` |
| subfolder `Ambaye General Trading Final ST 23.7.2024` | — | `1xztUNaAqobwvHWHQKIT9VrHsCqyAChul` |
| └ `(1PG-17PG) MAT.dwg` | 8,257,960 | `1Qxc0UYqZcqOaZbQ1ktUUkD6mlEFxADCT` |
| └ `(18PG-26PG) COLUMN DETAIL.dwg` | 2,188,045 | `182zIdbvrkIxcy_trAtQ9GYzIk3AhJG3q` |
| └ `(27PG-45PG) SHEARWALL SECTION DETAIL.dwg` | 7,932,676 | `1wz0DuwdWMMtyiUssJym0TJJ4ePynzuLL` |
| └ `(46PG-49PG) STAIR CASE & RAMP DETAIL.dwg` | 840,587 | `1Pto3T2HdW1VRWXxE7lN1lJYOxcB2nZan` |
| └ `(102PG-106PG) 20TH &ROOF BEAM.dwg` | 1,502,072 | `1uK9e9m6KJM2M96tGaklU7Djl5hg7_wD9` |
| └ `.dwl`/`.dwl2` lock files | tiny | ignore |

Workbook: Ambaye General Trading, Addis Ababa; consultant **Bereket Tesfaye
Consultant** (per sheet headers). 21 sheets: `Summary `, `BOQ`, `excavation`,
`EL BOQ  ` (Div.26, ~996 rows), `SN BOQ`, `FF`, `WD AND DD`, `hcb  (2)`,
`wall finish`, `SKIRTING`, `STARICASE`, `HAND RAIL & greenery`, `BEAM `,
`Column rebar`, `SLAB REBAR`, `shear wall,RAMP AND RETAINING  `, `FW&CON`,
`Stair Ambaye`, `column ambaye`, `SW Ambaye`, `concrete`.

## What it adds

1. **A second, richer oracle.** G+1 (`BOQ.xlsm`, Oracle Set 1) is one
   residential QS file with estimated rates. Ambaye gives formula-linked
   takeoff sheets per element (excavation, hcb lengths, skirting perimeters
   minus openings, staircase) + full BBS sheets + priced BOQs
   (structural / EL / SN). Proof targets exist at cell level.
2. **Mat (raft) foundation variation.** Tiringo/G+1 teach isolated/strip
   footings; Ambaye teaches basement-box bulk excavation over a mat
   (§023133 limits), topsoil strip, backfill around retaining walls,
   "selected material under mat slab — **no selected material found**"
   (a recorded nil decision), lean concrete under mat billed by area.
3. **Split structural files + sheet-range naming.** ST_01 = vertical +
   foundation, ST_02 = beam + slab; detail sheets named by page ranges
   (`1PG-17PG MAT`…). Two more identification fingerprints for the source
   map (multi-file ST sets; filename sheet ranges).
4. **BOQ link patterns in the wild.** BOQ qty `=excavation!C41*1.05`
   (takeoff × explicit QS allowance), amount `=qty×rate`, Summary pulls
   BOQ totals — and a broken `=BOQ!#REF!` (Shoring) proving why broken
   references must flag, never import as truth. Rates are QS-estimated
   round numbers (C-30 @ 15,800/m³, C-50 @ 17,200/m³, lean C-5 @ 420/m²):
   the exact slot where AA-DC links will sit on BOQ lines.
5. **BBS/formwork formulas confirm KB rules:** bars
   `=ROUNDUP(distributed length / spacing,0)+1` (BEAM/SLAB/SW sheets) —
   the course/KB `bars = span/spacing + 1`; dia buckets `=IF(dia=6,…)` —
   and a *second* QS style in `column ambaye` (bars-per-member × members
   from details). Both styles must be recognisable; our engine follows
   the distributed-length method with member counts as inputs.
   Formwork (`FW&CON`): `=(0.5*2+2*0.8)*height*4*19` — net contact
   perimeter × height × members, §03253 in practice.

## Step-1 proof targets (excavation sheet, verbatim values)

| Item | Takeoff arithmetic | Quantity |
|---|---|---|
| Top soil site clear | 1 × 1277.94 | 1277.94 m² |
| Topsoil out (20 cm) | 1277.94 × 0.20 | 255.59 m³ |
| Bulk excavation stages | 8 × (1277.94 × 1.5) + (1277.94 × 1.3); depth 13.3 m | 16,996.602 m³ |
| Total excavation incl. topsoil | 16,996.602 + 255.588 | 17,252.19 m³ |
| Backfill around retaining wall | 154.54 × 0.5 × 14.8 | 1,143.596 m³ |
| Selected material under mat | — | none found (recorded nil) |
| **QS "total cartway"** | 17,252.19 + 255.588 | **17,507.778 m³** |
| Lean concrete under basement slab (50 mm) | 1201.7 m² → BOQ ×1.05 | 1,261.785 m² @ 420 |
| Mat slab concrete | 1201.7 × 1.0 → BOQ ×1.05 | 1,261.785 m³ @ 15,800 |
| Mat slab formwork | — | 150.7 m² |

**Anomaly the engine must flag:** BaTCoDA §02315 disposal identity gives
17,252.19 − 1,143.596 = **16,108.59 m³**, but QS cart-away is 17,507.778
(= total excavation **+ topsoil again**, backfill not deducted;
Δ = 1,399.18 m³). Also note QS bulk area = 1277.94 m² (whole site/box)
while mat/lean area = 1201.7 m² — the §023133 limits question (drawn
limits vs footprint + working space) is exactly what Step-1 proof must
record as a QS-practice divergence, not silently copy.

Summary (for orientation): A Sub-Structure — Shoring `#REF!`, Concrete
ETB 226,017,107.86, Waterproofing ETB 6,860,878.45 → 232,877,986.31;
B Super-Structure Concrete ETB 363,501,122.60; Total 596,379,108.90;
+15% VAT → Grand Total ETB 685,835,975.24.

## Cautions

- **Mixed buildings in one workbook.** `FF`/`WD AND DD`/`SKIRTING`/
  `STARICASE` headers say *3B+G+13*; `hcb (2)` says *B+G+9*;
  `wall finish` says *B+G+7*. Every proof must pin sheet → building first;
  never mix targets across buildings.
- **DWG-only set** (no DXF twin, unlike Tiringo AR). CAD-fed proofs
  (ladder Step 6) need a DWG→DXF/DWG-parse spike (KB-W10/W17/W19);
  manual-dimension proofs (Steps 1–5) start from the Excel numbers today.
- QS rates are estimates; quantity proof precedes price proof (§6 ladder).
- `.dwl` lock files are AutoCAD artefacts — ignore.

## Verdict & next actions

**ADOPT (REFERENCE/oracle).** Oracle Set 2 alongside Set 1:
Set 1 (G+1) for residential element-typed takeoff→BOQ chain anomalies;
Set 2 (Ambaye) for earthwork staging, mat foundations, formwork/concrete
per-mark quantities, and full BBS sheets. Next: Step-1 earthwork proof
against the targets above (manual dimensions, no CAD), per
`docs/TAKEOFF_STRUCTURE.md` §6.
