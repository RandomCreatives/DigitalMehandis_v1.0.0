# CAD Test 005 Evaluation — Dawit B+G+7 Residence (candidate Oracle Set 4)

Evaluated 2026-12-28. Read-only inventory + workbook formula inspection
(files analysed off-repo; derived numbers only recorded here — owner
title-deed number on COVER deliberately **not** recorded).

## Verdict: ADOPT as Oracle Set 4 — heavily cautioned (template-contamination fixture)

Same QS template lineage as CAD test 004 (Yordanos), heavily edited per
project. Its chief value is negative/provenance evidence: identical raw
CAD areas, formwork formulas, EL/SN lump sums and near-identical typed
steel values across two different buildings prove template carryover —
exactly what DM's provenance checks must catch. Verbatim takeoff targets
below are the only proof-safe numbers.

## Inventory (Drive folder `CAD test 005`, id `1d4HS-Azat3VlsfLgPNXyXUp_O9aAfN9W`)

| File | Size | Drive ID | Notes |
|---|---|---|---|
| `DAWIT G+7+T ST (5).dwg` | 17,360,386 B | `1Njro1R4msEcOKaUZoFwsD4I9Jcm5U1vP` | **AC1032** (AutoCAD 2018+); `strings` = compressed-section noise, no layer/text evidence. Title says G+7+T; BOQ says B+G+7 — pin down basement presence before any CAD-fed proof |
| `FOR DAWIT B+G+7 RESIDENCE BOQ.xlsx` | 1,694,443 B | `1jZEbTpJ7x65oV7x3RIhk3kIgqSxS5f8o` | 9 sheets (below) |

Workbook: `COVER` · `Summary` · `BoQ` (272 rows) · `Take off` (1,385 rows) ·
`SUB REBAR` (271) · hidden `COST BREAK DOWN` (3,364 rows — **dimensio-
nally identical to test 004's hidden sheet: same template file**; that
sheet is a G+4 hotel rate analysis, not this building) · `SUP REBAR` (620) ·
hidden empty `Sheet2` · stray visible `Sheet1` (24 rows, scratch calc).

Money chain: A (sub) 12,044,614.25 + B (super) 49,877,995.14 =
61,922,609.39 + 15% VAT 9,288,391.41 → **Grand 71,211,000.80 Birr**.
Earthwork section (BoQ!F26) 3,933,682.24.

## Step-1 targets (verbatim from `Take off`; BoQ mostly unlinked)

| Item | Takeoff (verbatim) | BoQ treatment |
|---|---|---|
| Site clearance | **154.947 m²** (`CAD AREA`, 1×154.947×1; raw mm² in col E) | Inline `15.78×16.2×0.2 = 51.127` billed as m² — depth folded into an area qty (unit error) |
| Bulk excavation | 130.617 m² ("+0.5m working space") × 1.5 × 2 stages = **195.93 + 195.93 m³** (3.0 m) | Inline stage 1 (382.764) + typed soil-split numbers to 4.5 m |
| Pit excavation | LM-1: 1×41.036×1×0.95 = 38.98 · F1: 4×15×1×1.25 = 75.00 · STB-1: 2×5.661×1×1.5 = 16.98 → **130.96 m³** (No. column filled here — contrast test 004's zeroed block) | Typed per soil class (280/256/124/25/65/1), unlinked |
| Backfill | 69.99 + 20.36 + 40.00 + 15.09 = **145.44 m³** | Inline `14.78×16.2×0.2` twice (identical qty+rate for two different fill items) |
| Lean concrete | Under footing pads: LM-1 30.818 + F1 4×9.24 + STB-1 2×3.177 = **74.132 m²** | Inline `17×1.5×1.5 = 38.25` only |
| Footing pads C-30 | LM-1 53.651 + F1 57.408 + STB-1 15.327 = **126.386 m³** | Inline `1.5×1.5×17×0.4 = 15.3` only |

## Anomalies the engine must flag

1. **Template carryover across projects (headline):** raw CAD areas in
   `Take off` col E are **digit-identical** to test 004 (154,947,039.0851;
   130,617,324.6649; 41,035,827.0921; 5,660,999.9472; 30,818,352.8285;
   35,767,089.9603); backfill numbers identical (145.439…); formwork
   formulas identical (`18*3*2`, `18*3`, `18*0.7*2`); EL (6,298,900) and
   SN (8,702,682.075) Summary totals **identical in both workbooks**;
   super-steel typed kg share long digit tails with test 004's
   (15465.672 vs 11465.672; 2527.71888 vs 12527.71888 …). At most one
   building's numbers can be right — carryover detection is a DM check.
2. **BoQ↔Takeoff disconnect:** only **4 linked qty cells** in the BoQ;
   earthwork/concrete quantities are inline formulas with magic numbers
   or typed — no takeoff provenance (cf. test 004's 22 links).
3. **Unit/thickness errors:** clearance qty includes ×0.2 depth in m²;
   slab qty includes ×T **and** rate includes ×T (T² applied, tests 005
   `14.78×16.2×0.16×7` @ `0.16×rate`); basement/GF beam concrete qty is a
   bare length (14.78) billed as m³; hardcore m² qty includes ×0.25.
4. **Both BBS sheets orphaned:** `SUB REBAR` totals (Ø8 1,622.99 ·
   Ø10 2,102.86 · Ø12 4,016.75 · Ø14 3,018.17 · Ø16 1,717.11 kg …) and
   `SUP REBAR` totals (Ø8 4,388.26 · Ø10 20,350.21 · Ø12 12,335.67 ·
   Ø14 20,463.59 · Ø16 6,056.73 kg …) feed nothing except a Ø6 = 0 link.
   BoQ steel is magic-number formulas (sub: `(17242+510)*0.617` etc.) and
   typed kg (super). Stirrup counts here: `ROUND(((L−0.005)/s)+1,0)` —
   yet another variant (evidence set for ET-03 rounding check grows).
5. **Hygiene:** `#REF!` ×14 (Take off 8, SUB REBAR 3, SUP REBAR 3);
   Summary scratch junk identical to test 004 (`10791`, `×60000`, `54`);
   numbering gaps 3/8; stray `Sheet1`; zero-rated lines (strip beam,
   shear wall concrete+rate both 0); staircase formwork refs stray `H51`.
6. **Title drift:** DWG `G+7+T` vs BOQ `B+G+7` — basement presence differs
   between the two documents of the same set.

## What this set is good for

- **Step 1 (footing-pad flavour):** per-type footing takeoff with counts
  (LM-1/F1/STB-1: pit, lean, pad concrete, backfill per type) — the
  isolated/strip-footing pattern Sets 2–3 (mats) don't cover. Use with
  the carryover caution pinned on every target.
- **Provenance/carryover fixtures:** identical-raw-area and
  identical-lump-sum detection across projects (tests 004↔005 pair).
- **BBS pattern evidence:** fourth stirrup-count variant; dia-bucket
  sheets with consistent unit-weight table (Ø6 0.222 … Ø24 3.55).

## Cautions

- Treat every BoQ number as unprovenanced except the 4 linked cells;
  takeoff verbatim targets above are the proof-safe subset.
- DWG-only (AC1032, 17 MB); CAD-fed proof blocked on DWG parsing.
- Do not record owner deed number from COVER anywhere.
