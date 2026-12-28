# Takeoff Structure — from measurements to BOQ

**Status:** agreed structure (2026-12-28), before any implementation code.
**Authorities:** BaTCoDA *Technical Specification & Method of Measurement*
for Buildings (Ethiopian SMM) — the 4-step QS process **Taking Off →
Squaring → Abstracting → Billing** (CEng 5212, Ch.3); project QS files
(`BOQ.xlsm` G+1 "Oracle Set 1", Ambaye workbook "Oracle Set 2" —
see `docs/CAD_TEST_003_EVALUATION.md`).

**Core rule (confirmed with QS):** the **Takeoff gives measurements and
volumes of work** per section. The **BOQ gives the categorised works and
their prices**. The rate link is revealed **on the BOQ line, never on the
takeoff**. Takeoff quantities must be provable without any pricing argument.

---

## 1. The Takeoff sheet (Taking Off + Squaring)

One sheet per BaTCoDA division (§02 Earthwork, §03 Concrete, §04 Masonry,
§11 Finishes…). Columns follow the classical dimension paper:

| Column | Meaning | Example |
|---|---|---|
| **Timising** | Item reference + drawing reference: source sheet (per `DRAWING_SOURCE_MAP.md`), mark/count found | Ex-2.1 · ST Foundation Plan · F1 ×12 |
| **Dimension** | Measured L × B × D (metres), with the BaTCoDA consideration shown openly as a dimension adjustment | F1: 2.00 × 2.00, depth 1.80; working space +250 mm/side → **2.50 × 2.50** |
| **Squaring** | No × L × B × D = quantity at ET precision (dims 0.01 m; areas 0.01 m²; volumes 0.01 m³; weights 1 kg) | 12 × 2.50 × 2.50 × 1.80 = 135.00 m³ |
| **Description** | The work item in BaTCoDA words, incl. the governing clause | "Pit excavation in ordinary soil, stage 1.50–3.00 m (§023134)" |

### Hierarchy

```
Division (§02 Earthwork)
 └─ Item (Pit excavation)
     └─ Element (footing mark F1)
         └─ Dimension lines (one per occurrence / per stage)
```

### Rules inside the takeoff

1. **Provenance per line.** Every dimension line cites its source-map row:
   sheet identifier + layer/entity evidence + clause + formula. A number
   without provenance never enters squaring.
2. **Differentiation = separate lines.** Whenever BaTCoDA requires
   classification (bulk/pit/trench; masonry above/below grade §0411/0412;
   plaster per surface §111; finishes by material/size/thickness §1125),
   the takeoff keeps those as separate dimension lines/items. Lumping is
   an Abstracting decision, never a Taking-Off shortcut.
3. **Considerations are visible adjustments.** Working space appears in
   the Dimension column (`2.00 + 0.25 + 0.25`), deductions appear as
   explicit negative lines (openings > 0.25 m², §0465; voids > 0.25 m²,
   §03154/§03254) — never buried inside a formula.
4. **Depth staging for excavation.** Bulk/pit/trench quantities are
   written in successive **1500 mm stages** (§023132), one dimension line
   per stage, so each stage can later link to its own AA-DC depth band.
5. **No prices, no rates, no codes from the rate book** anywhere on the
   takeoff. If a line needs a price discussion, it is misplaced.

## 2. Abstracting (the bridge)

- Group dimension-line squarings by **item key** = normalised description
  + unit + differentiation qualifiers (the Description column, cleaned of
  element-specific sizes/counts).
- Output: one **abstract quantity** per BOQ item description.
- **Completeness:** every takeoff line maps to exactly one abstract item;
  an unmapped line is a flagged defect, not a rounding difference.

## 3. The BOQ (Billing — categorised works and prices)

Categorised by section (project template: **A. Sub-Structure,
B. Super-Structure**, …; BaTCoDA divisions map into these sections).
Each BOQ line carries:

| Field | Source |
|---|---|
| Item no. + Description (BaTCoDA words, incl. differentiation) | Abstracting |
| Unit | BaTCoDA unit for the item (§0464, §03153, …) |
| **Quantity** | Abstract total — a *link* to the takeoff, never re-typed |
| **Rate (link revealed here)** | AA-DC edition + item code + rate (Cost Data DB) + match type |
| Amount | Quantity × Rate |
| Section subtotal → Summary → VAT 15% → Grand Total | Template arithmetic |

### The rate link (on the BOQ line only)

Match keys between the BOQ description and an AA-DC item:

- **Work phrase** (pit excavation, bulk excavation, surface watering…)
- **Qualifiers**: soil/class, **method (mechanized vs manual)**, grade
  (C-30…), material/finish
- **Band/thickness qualifier**: excavation depth band (BaTCoDA 1500 mm
  stages align 1:1 with AA-DC bands), slab thickness stated (§03153),
  wall thickness (§0464)
- **Unit must agree** (the Part 1 screed m → m² correction was this key)

Honesty rules:

- AA-DC descriptions are **fragments under headings**; the matcher reads
  the reconstructed full text (heading + fragment) from the master JSON
  (`heading_before`), and stores the link to the DB rate row by
  `(edition, item_code)`. (Long-term: a heading column in `rates`.)
- Exact key match → suggested link (`match_type = exact`), still visible.
- Multiple candidates (e.g. mechanized §2 vs manual §3 twins) → candidate
  list shown on the BOQ line; QS picks once; stored as
  `match_type = qs-confirmed` with who/when. The pick is remembered.
- No candidate → line flagged `estimated` with a QS-entered rate; never a
  silent drop, never a silent nearest-match.
- QS-side allowance factors (e.g. Ambaye BOQ `qty = takeoff × 1.05`) are
  recorded **on the BOQ line as an explicit factor with reason** — the
  takeoff quantity itself is never inflated.

## 4. Completeness & anomaly checks (the teeth of the structure)

These run at every proof gate; a flag is a *result*, not a failure to hide:

1. Takeoff line with no abstract home → flag.
2. BOQ line with no takeoff behind it → flag
   (lesson: Masonry A.3 priced in both G+1 BOQ files, absent from Summary).
3. Arithmetic identities from BaTCoDA must hold, e.g. disposal =
   excavation void − backfill − stockpiled (§02315). Ambaye QS cart-away
   breaks this identity (see evaluation doc) → the engine must flag it.
4. Broken references in source files (e.g. Ambaye Summary `#REF!` on
   Shoring) → flag; never import a broken total as truth.
5. Unit disagreements between takeoff item and linked rate → hard flag.

## 5. Worked miniature (Ambaye excavation sheet numbers)

Takeoff (dimension paper, `excavation` sheet — Oracle Set 2):

| Timising | Dimension | Squaring | Description |
|---|---|---|---|
| Ex-1 · Site Plan | area 1277.94 m² | 1 × 1277.94 = **1277.94 m²** | Top soil site clear (§023121) |
| Ex-1a | strip 0.20 m | 1277.94 × 0.20 = **255.59 m³** | 20 cm top soil clear out (§023131) |
| Ex-2 · Site Plan + Sections | area 1277.94 m²; stages 8×1.50 + 1.30 (depth 13.3 m) | 8 × 1916.91 + 1661.32 = **16,996.60 m³** | Bulk excavation, per 1500 mm stage (§023132/33) |
| Ex-3 (derived) | retaining-wall strip 154.54 × 0.50 × 14.80 | **1,143.60 m³** | Backfill around retaining wall (§023141) |

Abstracting: bulk per stage → two band quantities (0–1.5 m stage subtotal,
…). Billing (BOQ lines): each band quantity × its AA-DC band rate through
the rate link shown on that BOQ line; lean concrete under mat
(1201.7 m² takeoff → BOQ qty 1261.785 with explicit ×1.05 factor recorded).

## 6. Proof ladder (one gate at a time)

| Step | Scope | Oracle targets | Gate |
|---|---|---|---|
| 1 | Earthwork §02 | Ambaye `excavation` sheet; G+1 Take off items 1.1–1.4 | Quantities reproduced within ET rounding; cart-away anomaly flagged |
| 2 | Concrete + formwork §031/032 | Ambaye `concrete`, `FW&CON`; G+1 substructure | Per-mark volumes & contact areas match |
| 3 | Reinforcement §033 | Ambaye BBS sheets (BEAM/Column/SLAB/SW/Stair); G+1 Bar Schedule row-106 linkage | kg by diameter matches; unlinked sections flagged |
| 4 | Masonry/plaster/finishes §04/§111/§112 | Ambaye `hcb`, `wall finish`, `FF`, `SKIRTING`; G+1 items | Areas match incl. deduction rules |
| 5 | Pricing | AA-DC 2019-Q1 links on BOQ lines | Amount structure matches QS BOQs; rate-source differences explained per line |
| 6 | CAD-fed takeoff | DWG/DXF extraction feeding the *same* takeoff columns | Extracted dimensions reproduce Steps 1–4 or flags explain why not |

No step builds on an unproven previous step. Manual (hand-fed) dimensions
prove Steps 1–5; drawings enter at Step 6 — variables isolated one at a time.

## 7. Software mapping (after this structure is approved — not now)

- `TakeoffLine`: division, item key, timising ref, dimensions
  (no/length/breadth/depth), squaring qty + unit, description, clause,
  provenance (sheet/layer/entity), stage band for excavation.
- `AbstractItem`: item key → total qty; completeness map to lines.
- `BoqLine`: abstract ref, qty (linked), rate link
  (edition, AA-DC code, rate, match_type, confirmed_by), allowance factor,
  amount. Takeoff tables carry **no rate fields at all**.

## 8. Lifecycle, revisions & benchmarking (industry review, 2026-12-28)

Source review: `docs/TAKEOFF_INDUSTRY_REVIEW.md` (Autodesk / RIB /
ProjectManager / quantity-takeoff.com). The literature confirms this
structure's skeleton (net-in-place quantities → BoQ with rates on its
lines; count/length/area/weight/volume primitives; section→assembly
hierarchy; extraction with human check) and adds two requirements
candidates beyond the proof ladder:

- **Lifecycle re-takeoff:** takeoff recurs at bid → execution → change
  orders/variations → final reconciliation. *Mechanic (QS-confirmed
  2026-12-28):* variations are processed **by having the drawing in the
  system** — drawing sets are versioned (never overwritten); because every
  `TakeoffLine` carries provenance (sheet + label), a new revision is
  **label-diffed** (marks changed/added/removed, sizes, counts) and only
  affected lines flag for re-adjudication; quantities recompute live and
  the delta (add/omit) shows explicitly. Caveats: zero-touch diff needs
  the Step-6 label parser (until then QS marks changed sheets and the
  diff step is QS-assisted); renamed marks degrade the diff to
  sheet-level; geometry-only changes with unchanged labels still need QS
  sheet review. *Candidate (later stage):* versioned `TakeoffLine`s.
- **Downstream scheduling:** the grand schedule (Primavera / MS Project —
  external master schedulers, DM feeds them coded quantities via
  WBS/activity-code export, does not schedule itself) decomposes into
  executable day/week/month tasks. Takeoff quantities ÷ crew outputs give
  durations; per-level/per-element differentiation (§9) makes one typical
  floor one repeating weekly work package; progress is measured as
  quantities executed against BOQ lines (later stage: per-line progress
  fields), and variation deltas revise affected activities.
- **Historical benchmarking:** past takeoffs benchmark new ones. DM seed =
  Oracle Sets 1–4 + AA-DC 2019-Q1; the §6 proof ladder is the disciplined
  form, QS-confirmed office settings (covers, rounding, working space)
  the forward form.

## 9. Project structure — Substructure / Superstructure (QS-confirmed 2026-12-28)

A project is seen, in both QTO and BOQ, as **A · Substructure** and
**B · Superstructure** — the same path end-to-end (drawing → element →
quantity → price), giving the whole-project picture and the practical
link between drawings and the elements they point to. Every takeoff
line, abstract item, BOQ line and BBS row carries its **A/B key from
birth**; completeness is checked per half and per section.

### 9.1 Section taxonomy (stable codes, presence flags)

| Code | Section | Notes |
|---|---|---|
| A1 | Earthwork | BaTCoDA §02 |
| A2 | Stone Masonry | below grade |
| A3 | Concrete Work | bundles concrete + formwork + steel (§031/032/033) |
| B1 | Concrete Work | same bundle, per level above GF |
| B2 | Blockwork | |
| B3 | *(reserved slot)* | skipped in QS template summaries (Sets 3–4 B-numbering gaps at 3 and 8); meaning QS-to-confirm |
| B4 | Carpentry & Joinery | **sometimes calculated separately** — per-project `separate|grouped` setting |
| B5 | Metal Work | |
| B6 | Finishing Work | plaster + floor/wall finishes |
| B7 | Glazing Work | |
| B8 | *(reserved slot)* | as B3 |
| B9 | Painting Work | |
| B10 | Electrical Installation | |
| B11 | Sanitary Installation | |
| B12 | Mechanical Installation | **only if present** (elevator / mechanical system); absence recorded, never silent |

Codes are permanent identities independent of display numbering;
sections appear in this order in QTO, abstract, BOQ and Summary
("Total carried to summary" per section → Subtotal A + Subtotal B →
VAT → Grand).

### 9.2 The A/B boundary — level cut + grade-beam hinge

- **Level ≤ ground floor → Sub:** the basement floor system — BFB
  (basement floor beams), basement slab, basement columns, basement
  stair, lift-shaft shear wall below GF — sits in A3 (corroborated by
  Sets 3–4 takeoff blocks, e.g. columns `−3.72 → +0.00`).
- **Grade beam = last element of Substructure / first of
  Superstructure, calculated under Sub.** It is the explicit hinge:
  quantities below-and-including it close Subtotal A; the first typical
  floor opens Subtotal B (corroborated: grade-beam formwork inside the
  substructure block, Set 3).
- **Above GF → Super**, per typical floor (see §9.3). A continuous
  element crossing GF (lift shaft) is split at GF level between halves.

### 9.3 Repetition — typical floors

Elements repeat by story (columns, beams, slabs, stairs, shear walls):

- Identical repetition → one line-group with a **visible repetition
  factor** (`typical floor ×N`); corroborated multipliers: B+G+7 → ×8
  floors above basement, B+G+M+7 → ×9 (Sets 3–4).
- Any change up the height (size steps down, spacing changes) **ends
  the typical group** — separate differentiated lines per level range.
  (BBS sheets evidence level-range sections, e.g. `COLUMN b/n …`;
  QS-confirmed grouping style still to nail down.)
- Roof/terrace is never silently typical — own lines.
- Level is a first-class field (`level_from → level_to`, typical group,
  floors count) — also what scheduling (§8) consumes: one typical floor
  = one repeating weekly work package.

### 9.4 BBS roll-up

Bar schedules are calculated on **separate BBS sheet(s)** with their own
Sub/Super sections, but roll up into the **steel sub-items of Concrete
Work** (A3/B1) — same for columns/beams by level. BBS rows carry the
same A/B + section + mark + level-range keys, so per-half steel totals
(dia buckets, kg) land on the correct BOQ steel lines and orphaned BBS
sections flag per half (Set 1 rows 108–171; Sets 3–4 orphaned SUB sheets).

### 9.5 Nested keys on every line

```text
Project
└─ A Sub / B Super                 ← level ≤ GF; grade beam = last A element (§9.2)
   └─ Section A1…A3 / B1…B12       ← Concrete Work bundles concrete+formwork+steel (§9.4)
      └─ Element block             ← mark × level-range (typical floor ×N, split on change)
         └─ Takeoff lines          ← timising · dims (considerations) · squaring · description/clause
```

