# Drawing Source Map — which sheet feeds which topic

**Purpose.** For every measured topic we record, *before any code*: which
drawing/sheet is the source, how that sheet is recognised inside a combined
drawing file, what geometry is taken from it, which BaTCoDA clause governs,
which technical consideration (working space, deduction, stage…) modifies
the raw geometry, and the resulting BOQ unit. No quantity exists without a
row in this map. Identification evidence is recorded **per file** (offices
name layers differently); the method is generic, the names are never assumed.

Companion docs: `docs/KB_TASK_DEFINITIONS.md` (formulas/constants),
`docs/CAD_TO_BOQ_REDESIGN.md` (pipeline stages). Rates: AA-DC 2019-Q1 in DB.

---

## 1. Finding sheets inside a combined file

Evidence from `TIRINGO AR (2).dxf` (DXF twin of the prod DWG; AC1032,
INSUNITS=4 mm, 8,372 model entities, 60 layers, layouts `Layout1`,
`Layout2`, `Model`):

- **Mechanism A — paper-space layouts.** `Layout1` holds 13 `VIEWPORT`
  entities plus title-block texts (sheet number `AR01/05`, an area schedule
  by floor/function). Each viewport = one issued sheet; its `view_height`
  (~24–36 m here) is that sheet's window into model space. `Layout2` is empty.
- **Mechanism B — model-space tiling.** All views are drawn 1:1 in `Model`,
  tiled horizontally (extents x ≈ 4.2 m → 343.5 m). Each view carries a
  nearby title text (`GROUND FLOOR PLAN`, `FIRST FLOOR PLAN`, `SCALE 1:50`)
  and sheet-number texts (`AR01/05`, `AR07/07`).
- **Mechanism C — layer clusters.** Site/civil: `C-PROP-LINE`, `C-TOPO`,
  `C-TOPO-PATT`, `L-SITE`, `L-PLNT`. Building: `A-WALL`, `A-DOOR`, `A-GLAZ`,
  `A-FLOR`, `A-ROOF`, `A-AREA`, `A-AREA-IDEN`. Annotation/title: `G-ANNO-*`,
  `A-ANNO-*`, `G-ANNO-TTLB*`. (This file came from Revit: grid-head blocks
  are named `Grid - M_Grid Head - Circle-…-Site`, `…-GROUND Copy 1`, …)
- **Site-plan fingerprint (this file):** a `LEGEND` table (A. MAIN BUILDING,
  B. MAIN ENTRANCE, C. WATER TANK, D. SEPTIC TANK, E. ROAD, F. TERRACE,
  G. GREEN AREA) + the `C-*`/`L-SITE` layers + `…-Site` grid heads.
  It is the leftmost model-space zone.
- **Section fingerprint:** level labels `BASEMENT / GROUND / NGL / FIRST
  FLOOR / … / FOURTH FLOOR / ROOF TERRACE` and spot-elevation blocks.

## 2. Measurement primitives (how a number is taken)

- **Area** — area of a closed boundary (shoelace). Honest caveat for this
  file: **0 closed LWPOLYLINEs**; geometry is 5,797 LINEs + 200 HATCH
  (wall/floor/roof *patterns*, layers `A-WALL-PATT` etc.). Area therefore =
  loop tracing from lines, or hatch-boundary extraction — method recorded
  per file.
- **Length** — line/polyline chains between grids/marks. `DIMENSION`
  entities (363 here) are a cross-check only, never the primary source.
- **Count** — TEXT/MTEXT mark occurrences (`F1`, `D1`, …), INSERT
  occurrences by block name, schedule rows.
- **Volume** — area × depth; depths/levels from sections (founding level
  vs `NGL`, floor levels). Frustum etc. per KB formulas.
- **Provenance** — every value keeps: sheet identifier + layer/entity +
  clause + formula. A value without provenance does not enter a BOQ.

## 3. Topic: Earthwork & Excavation (BaTCoDA §02) — complete source map

| # | Item | Source sheet | Geometry taken & how | BaTCoDA clause | Consideration → formula | Unit |
|---|---|---|---|---|---|---|
| 1 | Site clearance | AR **Site Plan** | Plot / works polygon area from `C-PROP-LINE` loop (site-plan zone, §1 fingerprint) | §023121 | By area; includes trees ≤80 mm ⌀, roots filled & compacted. *Formula: clearance = site-plan polygon area (X m²). No working-space addition — clearance is measured by area occupied.* | m² |
| 2 | Topsoil removal | AR Site Plan | Area occupied by the works | §023131 | Topsoil = top 200–300 mm, >5% organic. By area occupied (volume = area × strip depth if billed so) | m² |
| 3 | Bulk excavation | Site Plan (limits) + **Sections** (depths) | Footprint/limits polygon × depth per stage | §023133 | Drawing limits; else footprint + working space for foundation pit/trench, **cap +500 mm/side**. Measured in **1500 mm stages**. Vol = Σ(stage area × 1.5 m), net void (§023132) | m³ |
| 4 | Pit excavation (isolated footings) | **ST Foundation Plan** + footing schedule; ST sections for depth | Count footing marks (TEXT occurrences × schedule size); plan L×B per mark | §023134 | **+250 mm each side** added to L and B. Vol = Σ (L+0.5)(B+0.5)D × count | m³ |
| 5 | Trench excavation (strips / below-grade walls) | ST Foundation Plan + sections | Strip lengths grid-to-grid; strip width | §023134 | Width **+250 mm/side**. Exception: buried masonry needing no bedding → net volume, **no** working space | m³ |
| 6 | Backfill | *derived* (no sheet) | Excavation void − below-ground structure volume (ST footings below grade + masonry below GF level, §0411) | §023141–142 | Fill class recorded: backfill / selected excavated / selected borrowed | m³ |
| 7 | Disposal (cart away surplus) | *derived* | Void − backfill − reused/stockpiled | §02315 | Includes stockpiling, loading, transport, dumping, wheel-spreading at tip | m³ |

- **Soil class** (ordinary soil §023132 vs rock §023135) comes from the
  geotechnical/general notes — on the site-plan sheet if present. Absent →
  flagged assumption, never silent.
- **Worked shape of the user's example:** site-plan polygon = X m² →
  clearance = X m². Working space enters *excavation* geometry (rows 3–5),
  not clearance: pit size (L+0.5)×(B+0.5); bulk area gets the foundation
  working-space allowance capped at +500 mm/side.
- **AR vs ST rule illustrated:** footing *sizes and counts* govern from ST
  (foundation plan/schedule) even though the AR plan shows the same grid —
  AR grids locate columns; ST sizes the excavation.

## 4. Other topics — stubs (develop next, same format, one row per item)

| Topic | Source sheet(s) | BaTCoDA unit rule | Status |
|---|---|---|---|
| Cast-in-place concrete | ST foundation/framing plans + sections | §03153 by volume (ribbed slabs by area, thickness stated); §03154 voids ≤0.25 m² no deduction | stub |
| Formwork | Same ST sheets | §03253 net contact area; differentials §03252 | stub |
| Reinforcement | ST detailing + bar schedule | §0334 net weight; laps only if drawn/scheduled | stub |
| Masonry | AR plans (lengths/thickness) + ST below-grade walls | §0464 by area specifying thickness (stone by volume); below/above grade split §0411/0412; §0465 openings ≤0.25 m² no deduction | stub |
| Plaster & pointing | AR plans/elevations, per surface | by area identified by surface material; backing vs final coat separate (§111) | stub |
| Floor & wall finishes | AR plans; stairs from ST/AR sections | §1125 by area specifying material/size/thickness; skirting by length | stub |
| Painting | Same surfaces as plaster/finishes | §1252 by area; classified walls/ceilings incl. soffits (§1253) | stub |
| Carpentry, joinery & hardware | AR door/window schedules | §0763 enumerated incl. frames; §082 hardware enumerated/per-fixture set | stub |
| Roofs & wall cladding | AR roof plan + elevations | §0651 flat projected area, no laps/slope addition; gutters by centreline length | stub |
| Metal work / structural steel | ST/AR detail sheets | §1052 rails by length stating girth, curtain walls by area; steel by weight per profile (§09) | stub |
| Sanitary installation | SN drawings | §1442 pipes by centreline length; fittings enumerated incl. accessories | stub |
| Electrical installation | EL drawings | §15: cables/ducts by length, fittings enumerated (clauses to extract) | stub |
| External works | AR Site Plan | §16 paving by area, landscaping per §164 | stub |

Opening-dependent quantities (lintels, plaster/masonry deductions) take
opening sizes/counts from the **AR door/window schedules** (type marks),
while the members they cut (beams, walls) are sized from ST/AR plans —
the AR↔ST trace is a row in each affected topic, never implicit.

## 5. Standing rules

1. One row per measured item; the row (sheet evidence + clause + formula)
   is written and agreed **before** code computes it.
2. Identification evidence is per-file; layer/text names are recorded,
   never assumed from another office's file.
3. Governing dimensions come from the governing discipline's sheet
   (structure → ST, openings/finishes → AR, sanitary → SN, electrical → EL);
   cross-sheet conflicts are flagged, never silently auto-picked.
4. Missing source sheet or note → flagged gap on the proof ladder,
   never a guessed value.
5. Each completed topic is proven against a real QS takeoff (e.g.
   `BOQ.xlsm` G+1 Take off Sheet) within ET rounding before the next topic.
