# CAD Test 004 Evaluation — Yordanos B+G+M+7 Apartment (candidate Oracle Set 3)

Evaluated 2026-12-28. Read-only inventory + workbook formula inspection
(files analysed off-repo; derived numbers only recorded here).

## Verdict: ADOPT as Oracle Set 3 — caution-heavy

Second mat-foundation dataset (cross-checks Ambaye/Set 2 patterns) **and**
an anomaly-rich QS workbook: duplicate BOQ links, an orphaned sub-structure
BBS, a silently-zero pit-excavation block and `#REF!` cells make it a strong
test for the completeness/anomaly checks in `TAKEOFF_STRUCTURE.md` §4.
Adopt with the cautions below pinned to every proof that uses it.

## Inventory (Drive folder `CAD test 004`, id `1mRrEeFG42-xNciXlUIYCrzIuuqgPv8vY`)

| File | Size | Drive ID | Notes |
|---|---|---|---|
| `YORDANOS B+G+M+7 APARTMENT BOQ TO MAEKEL.xlsx` | 1,712,094 B | `1KpgYS7PdypURsrTL6wND31_aNYWfVjva` | 8 sheets (below) |
| `Yordanos B+G+M+7 APT ST oct.dwg` | 4,585,888 B | `1dt06CFjXSsIMhj3LBNRmZYa2eju56lKt` | **AC1021** (AutoCAD 2007), single ST file ("oct"); sections compressed — `strings` yields no layer/text evidence |

No AR/SN/EL drawings, no detail subfolder — CAD-side proofs for
finishes/EL/SN cannot use this set; workbook-side targets only.

Workbook sheets: `COVER` · `Summary` · `BoQ` (273 rows) · `Take off`
(1,486 dimension rows) · `SUB STRUCTURE REBAR` (315) ·
`SUPPER STRUCTURE REBAR (2)` (608; sic) · `COST BREAK DOWN` (hidden, 3,364
rows — **rate analysis for a different project, "G+4 HOTEL BUILDING"**;
template residue, treat as provenance contamination) · `Sheet2` (hidden, empty).

Money chain: Summary A (sub) 50,937,744.48 + B (super) 92,396,434.19 =
143,334,178.67 + 15% VAT 21,500,126.80 → **Grand 164,834,305.47 Birr**.
Earthwork section total (BoQ!F26) 3,389,186.43.

## Step-1 targets (verbatim from `Take off` / `BoQ`)

| Item | Takeoff (verbatim) | BOQ link |
|---|---|---|
| Site clearance | `CAD AREA=281.17 m²`; note "Adding 1m working space to all sides" **not applied** in arithmetic (1×281.17×1); raw CAD area 154.95 m² also sits unused in col E | 1.01 ← `Take off!C12` = 281.17 m² @103.33 |
| Bulk excavation | Area 247.16 m² ("Adding 0.5m working space to all sides"; raw CAD 130.62 m² in col E) × stages 1.5 + 1.5 + 0.3 m = **370.74 + 370.74 + 74.15 = 815.63 m³** (depth 3.3 m) | Stage cells reused — see Anomaly 1 |
| Pit excavation | Dims present (LM-1 41.036×0.95, F1 15×1.25, STB-1 5.661×1.5) but **No. cells blank → every line evaluates 0**; total 0 | All pit items 1.03x qty 0 |
| Backfill | Bulk strip 69.99 + LM-1 20.36 + F1 40.00 + STB-1 15.09 = **145.44 m³** | **Not linked** — BOQ fills typed (371.25 selected granular; 280.80 =1.2×234 hardcore fill; hardcore 234 m²) |
| Disposal / cart away | — | **No BOQ line** — §02315 identity unverifiable in this set |
| Lean concrete | Under MAT: CAD area **215 m²** (50 mm, C-5) | ← `Take off!C73` @721/m² |
| Mat slab concrete | 215 × 0.6 m = **129 m³** (C-30 @21,224.07) | ← `Take off!C88` |
| Mat beam / basement columns | 51.045 m³ / 13.988 m³ | ← `Take off!C120` / `C154` |

**Office-practice datum:** bulk working space **0.5 m/side** actually
applied (CAD offset area 130.62 → 247.16 m²) — agrees with the §023133 cap
(KB §8 Q1 evidence). QS takeoff style here is *"CAD AREA=…m²"* taken whole,
with raw mm² parked in col E — dimensions are often areas, not L×B strips.

## Anomalies the engine must flag (proof targets)

1. **Duplicate BOQ links / double-billed stages:** `Take off!C22`
   (stage 2, 370.74 m³) feeds **both** BoQ 1.022 (soft rock ≤1500) and
   1.024 (ordinary ≤3000); `C26` (stage 3, 74.15) feeds both 1.027 and
   1.029. Billed bulk ≈ 1,892 m³ vs takeoff 815.63 m³. Violates
   *one takeoff line → exactly one BOQ line*.
2. **Silently-zero pit block:** blank `No.` cells make pit excavation 0
   with real dims entered — dimensions without count must raise a flag,
   never compute 0 silently.
3. **Copy-paste quantities:** basement floor BEAM and SLAB BoQ lines carry
   the identical formula/value (28.896 m³); lift-shaft formwork reuses the
   slab-concrete formula (230×9); slab formwork billed 230 m² where
   concrete area is 2,070 m² (×9 missing); stone masonry `233.6×0.25`
   (500 mm item at half thickness, reusing the GF-beam-formwork number).
4. **Steel chain broken three ways:** `SUB STRUCTURE REBAR` totals
   (Ø10 5,569.81 · Ø12 6,817.30 · Ø14 7,813.58 · Ø16 986.28 · Ø20 5,452.54 ·
   Ø24 489.31 kg; Ø8 total length 0) are **linked nowhere**; BOQ
   *sub-structure* steel instead pulls `SUPPER STRUCTURE REBAR (2)` totals
   (Ø8 38,795.90 · Ø10 39,778.07 · Ø12 16,973.46 · Ø14 44,687.28 ·
   Ø16 18,111.52 · Ø20 7,205.69 kg @233/224 Birr/kg); *super-structure*
   steel is typed unlinked kg @230/kg (Ø8 11,465.672 … Ø20 12,689).
5. **Stirrup counting — three conventions in evidence now:** SUPPER sheet
   uses raw `5300/150+1 = 36.33` (fractional bars!); SUB sheet uses
   `ROUND((2.42/0.13)+1,0) = 20`; Ambaye (Set 2) uses `ROUNDUP(span/s)+1`.
   ET-03 `ZONE-BOUNDARY` check sharpened, still QS-to-confirm.
6. **Workbook hygiene:** `#REF!` ×8 in `Take off` (G400, B1339, B1346,
   C1356, B1479…); Summary scratch junk in col E (`10791`, `×60000`);
   Summary B numbering skips 3 and 8; BoQ F94 is stray text `\`; duplicate
   item codes (1.03/1.031/1.032 twice); hidden `COST BREAK DOWN` belongs
   to a G+4 hotel template, not this building.
7. **Missing disposal line** (see table) — §02315 completeness gap.

## What this set is good for

- **Step 1 cross-check:** mat-foundation bulk staging (§023132) with
  0.5 m/side working space (§023133) on a second building; CAD-area
  takeoff style vs Ambaye's L×B strips.
- **Step 2 targets:** mat slab/beams, basement columns, basement/GF
  beams+slabs (150 mm basement slab m²-rated via `0.15×rate` on the BOQ
  line — rate-link pattern consistent with `TAKEOFF_STRUCTURE.md` §3).
- **Step 3 evidence:** two BBS sheets with dia-bucket columns
  (`IF(dia=…)`, unit weights Ø6 0.222 … Ø24 3.55 — same table as Set 1).
- **Anomaly-check proofs:** items 1–7 above are ready-made fixtures.

## Cautions

- QS quantities repeatedly typed instead of linked (22 linked qty cells
  in the whole BoQ) — most BOQ numbers have **no takeoff provenance**;
  only the verbatim targets above are safe to prove against.
- Single ST DWG, AC1021; CAD-fed proof blocked on DWG parsing (KB-W10/W17/W19).
- Do not record the owner's title-deed number (on COVER) anywhere in docs.
