# KB Task Definitions — Quantity Takeoff Rules for DigitalMehandis

**Status:** v1 spec, derived from course material + real project files. Constants are
flagged by source; items marked `TBD-LOCAL` need QS confirmation against Ethiopian
office practice before they are coded as defaults.

**Purpose:** This is the runtime "Knowledge Base" layer of the CAD-to-BOQ workflow:
for each takeoff task — the inputs it needs, the formula it applies, the engineering
considerations (adjustments/deductions) it must make, and the BOQ item it feeds.
Deterministic rules first; AI classification is a later overlay.

## Sources

| Source | What it contributed |
|---|---|
| Redgrave's Academy *Building Estimation & QS with CAD* (29 video transcripts `.srt` + 20 worked Excel takeoff sheets, Drive folder `Building Estimation Course and Quantity Surveying With Cad`) | Worked formulas per element, AutoCAD counting method, shuttering/BBS procedures. Indian-textbook practice — formulas transfer, constants flagged `IN`. |
| CEng 5212 *Contract, Specification and Quantity Surveying* (AAiT lecture note, Selam Ayele, Mar 2020; citing **BaTCoDA 1991** standard method of measurement) | Ethiopian measurement principles, trade rules, accuracy bands, rate build-up. Constants flagged `ET`. |
| `BOQ.xlsm` (G+1, Drive) — Summary + BOQ + Take off Sheet + Bar Schedule, fully formula-linked | Local practice ground truth: sheet organisation, axis/member keying, unit weights, audit gaps (§7). |
| `BOQ _New.xlsm` (Residential/Office/Store, Drive) — Summary + BOQ only | Same template at earlier maturity: quantities hardcoded. |
| Tiringo/Tringo spike artefacts (PRs #57–58) | Real DWG/DXF + QS BOQ oracle (614 rows). |

Flag legend: `ET` = Ethiopian standard (BaTCoDA via CEng 5212) · `IN` = Indian
course · `LOCAL` = observed in the user's project files · `TBD-LOCAL` = confirm.

---

## 1. Measurement principles (BaTCoDA via CEng 5212 Ch.3)

The Ethiopian standard method is the **BaTCoDA (1991) "Standard Technical
Specification & Method of Measurement for Construction of Buildings"**.

**Process (4 steps)** — maps 1:1 onto the DM pipeline:

1. **Taking off** — measure/scale dimensions from drawings, record on dimension paper.
2. **Squaring** — multiply out dimensions × timising factor → quantities. Checked by a second person.
3. **Abstracting** — collect like items into totals per BOQ item.
4. **Writing the final BoQ** — short precise descriptions per specification; amount = qty × rate.

**Dimension paper columns:** (1) Timising = number of occurrences (Nos), (2) Dimension
(L, W, H/T in that order), (3) Squaring = resulting quantity, (4) Description.
Your `BOQ.xlsm` *Take off Sheet* is this paper in Excel form (No | L/W/D | Sum |
Description, with working notes and Amharic annotations referencing a paper
measurement book).

**Principles:**
- Measure **net as fixed**; measure full area, adjust deductions later.
- Area items state thickness; length items state cross-section; mass work by volume
  (m³), thin/surface work by area (m² + thickness), long/thin work by length (m),
  countable work by number, steel/rebar by weight (kg).
- Bills deemed to include labour, materials, plant, wastage, handling.
- Roofing measured in **horizontal projection**.
- Unmeasurable work → provisional quantity/sum/lump sum (PQ/PS/LS).
- Measurements must be checkable and auditable.

**Accuracy (`ET`):** dimensions 0.01 m; slab thickness 0.005 m; woodwork 0.002 m;
steel 0.001 m; areas 0.01 m²; volumes 0.01 m³; weights 1 kg.

**Taking-off length methods:** in-to-in / out-to-out (long wall = inner + 2t,
short wall = inner − 2t), centre-line (symmetrical sections only), crossing method.

---

## 2. Organisation & identity keys

Everything joins on these keys. They are observed in the course material **and**
in your project files — this is the identity model for the building register.

- **Sections:** `A` Sub-structure, `B` Super-structure (`ET` §3.7: substructure =
  below ground-floor slab level incl. basement, retaining walls, ground slab,
  grade/plinth beam, foundations).
- **Trades** inside sections, numbered locally in BOQ files (Excavation, Concrete,
  Masonry, Blockwork, Roofing, Carpentry, Metal, Plastering, Finishing, Painting,
  Electrical, Sanitary…).
- **Element marks** from structural schedules: footings `F1…`, columns `C1…`,
  beams `B1…` / `PB1…`, foundation walls `FW1…`. **Nos are counted from plan marks**
  (course: AutoCAD FIND + select region; DM equivalent: count entities/blocks by mark).
- **Axis references** on takeoff strips and BBS rows: `on Axis-1`, `Axis-A,B&C`, `Axis-3`…
- **Level bands:** below/above plinth level; sections like `Ground Floor SLAB @ LEVEL +0.00`,
  `COLUMN b/n +0.00 to +3.06`, `STAIR CASE b/n −3.06 to +0.00` (`LOCAL`).
- **Opening schedule types:** doors `D`, windows `W`, ventilators `V`, window-doors
  `WD1…`, curtain walls `CW1…`, sliding doors `SD1…` — type + size from AR schedules.
- **BOQ item numbers are local and unreliable** (`LOCAL`: duplicates such as multiple
  `2.1`/`2.11` in one section; units vary `m2`/`M2`, `ml`/`Ml`, `No`/`Pcs`).
  Join on description + element + unit, never on item number. No AA-DC/govt codes
  appear in the BOQ files — rate matching to Cost Data is description-based.

---

## 3. Task definitions

Conventions: dimensions in mm in source sheets, quantities converted to m/m²/m³/kg.
"Considerations" = the adjustments that make the task correct — these are the
engineering rules, not mere arithmetic.

### 3.1 Site clearance — `CLEARANCE` → §A.1 (m²)
- **Inputs:** building footprint outline.
- **Formula:** area of plot/footprint to be cleared.
- **Considerations:** remove top 20–30 cm soil incl. trees/bushes/termites (`ET`);
  **1 m working space each side** (`ET`). Depth <30 cm measured per m².

### 3.2 Bulk excavation — `BULK_EXCAVATION` → §A.1 (m³)
- **Inputs:** reduced-level plan areas below ground level; soil class
  (ordinary / weathered rock / rock — affects BOQ sub-item selection).
- **Formula:** plan area × depth to reduced level.
- **Considerations:** **25 cm working space each side** (`ET`); not for shallow
  masonry. Measured per m³ when depth >30 cm.

### 3.3 Pit excavation (isolated footings) — `PIT_EXCAVATION` → §A.1 (m³)
- **Inputs:** footing mark, footing L×B (ST schedule), Nos, depth to formation.
- **Formula:** `Nos × (L + working) × (B + working) × D`.
- **Considerations:** working space **25 cm/side `ET`** (course `IN` used 75 mm —
  DM default follows `ET`, see §8 Q1). Depth from section (course example 1524 mm).

### 3.4 Trench excavation (foundation walls) — `TRENCH_EXCAVATION` → §A.1 (m³)
- **Inputs:** foundation wall strips (lengths measured between footings/columns),
  overall breadth & depth from foundation section, Nos.
- **Formula:** `Σ Nos×L×B×D` per strip.
- **Considerations:** 25 cm working space (`ET`); strip lengths segmented at
  footing/column interruptions (`LOCAL` takeoff does the same by axis).

### 3.5 Backfill & cart-away — `BACKFILL`, `CART_AWAY` → §A.1 (m³)
- **Identities (`ET`):**
  `Total excavated = clearance + pit + bulk + trench`
  `Cart away = total excavated − backfill`
- **Considerations:** backfill measured **net** compacted volume (20 cm lifts);
  excavation and fill never added together (different rates).

### 3.6 PCC / lean concrete — `PCC_FOOTING`, `PCC_WALL` → §A.2 (m³, or m²+thickness)
- **Inputs:** footing plan size (incl. working space, as excavation) or wall strip
  length × overall foundation breadth; thickness.
- **Formula:** `Nos × L × B × T` (footings); `Σ L × B × T` (wall strips under
  foundation wall, column-to-column).
- **Considerations:** thickness 100–150 mm (`IN` course 150; `TBD-LOCAL` §8 Q2);
  grade C-5 lean (`ET`: protects structural concrete from soil/water). PCC extends
  to the excavation/working size — it is poured against the dig faces.

### 3.7 Isolated footing concrete — `FOOTING_CONCRETE` → §A.2 (m³)
- **Inputs:** footing mark L×B, top size L1×B1 (= column/pedestal), H1 (base block
  depth), H2 (frustum height), Nos.
- **Formula:** `V = V1 + V2` per footing × Nos, where
  `V1 = L×B×H1` (rectangular base) and
  `V2 = frustum volume` over H2 between areas `A1=L×B`, `A2=L1×B1`
  (course evaluates the frustum formula on screen; DM: `H2/3 × (A1 + A2 + √(A1·A2))`).
- **Considerations:** counts must reconcile with excavation/PCC counts per mark
  (course itself wobbles 12 vs 14 for F1 — DM must enforce one count per mark).

### 3.8 Columns — `COLUMN_BELOW_PLINTH`, `COLUMN_ABOVE_PLINTH` → §A.2 / §B.1 (m³)
- **Inputs:** column mark size (L×B), Nos, level schedule.
- **Formula:** `Nos × L × B × H_band`.
- **Considerations:** quantity is split at **plinth level**. Below-plinth height is
  level arithmetic, not floor-to-floor:
  `H = (bottom of footing → NGL) + (NGL → road) + (road → plinth) − PCC T − frustum H2`
  (course example: 1524 + 300 + 762 − 150 − 610 = 1826 mm `IN`).
  Above-plinth height = floor-to-ceiling/beam band (course 4572 mm).

### 3.9 Plinth beam — `PLINTH_BEAM` → §A.2 (m³)
- **Inputs:** beam mark, B×D, lengths.
- **Formula:** `Σ Nos × L × B × D`.
- **Considerations:** lengths **inside-to-inside** of columns (columns already
  counted — avoids double-count). Runs: perimeter PB1 + internal PB2.

### 3.10 Lintel beams — `LINTEL_BEAM` → §B.1 (m³)  ★ AR→ST cross-link
- **Inputs:** **AR opening schedule** — every door/window/ventilator type with clear
  span and Nos (D/W/V counts × widths).
- **Formula:** `Σ Nos × (clear span + 2 × bearing) × B × D`.
- **Considerations:** bearing **230 mm each side** (`IN` course; `TBD-LOCAL` Q3);
  section selected by span band from lintel schedule (e.g. span 1220–1830 →
  230×150). One lintel per opening — this is where AR and ST quantities reconcile.

### 3.11 Roof/floor beams — `BEAM` → §B.1 (m³)
- **Inputs:** beam mark B×D_total, slab thickness, inside-inside spans, Nos.
- **Formula:** `Σ Nos × L_inside × B × D_used`.
- **Considerations:** lengths inside-to-inside; `D_used = D_total − slab T` when the
  beam is cast within the slab band; deep beams (course B1 762 incl. slab) keep
  full depth below slab soffit. No overlap with slab plate quantity.

### 3.12 Slabs — `SLAB` → §B.1 (m³)
- **Inputs:** slab panel/projection L×B, thickness (125–150 mm).
- **Formula:** `L × B × T` (full projection, one plate).
- **Considerations:** beams counted separately at below-slab depth only — no
  deduction of beam zones from the plate (consistent pair of rules).

### 3.13 Staircase — `STAIRCASE` → §B.1 (m³)
- **Inputs:** flight height/going, stair width, waist thickness, tread/riser.
- **Formula:** waist slab `√(H²+going²) × width × T × flights`
  + landings `L×B×T × N`
  + steps `½ × tread × riser × width × total steps`
  (risers per flight = flight height ÷ riser; total risers = treads + 1).
- Dog-legged stair in course example: 2 flights, riser 150, tread 180.

### 3.14 Foundation brickwork/stone masonry — `FCN_BRICKWORK`, `FCN_MASONRY` → §A.3 (m³)
- **Inputs:** stepped foundation section (step widths/depths), strip lengths
  column-to-column, overall depth.
- **Formula:** `Σ over steps: Nos × L × step_width × step_height`.
- **Considerations:** top step height derived from levels:
  `overall − PCC − plinth beam depth + …` (course: 762−50−380+300+150 = 782 mm).
  Stone foundation wall measured by volume (`ET`); BOQ files price 40 cm stone
  masonry below/above NGL (`LOCAL`).

### 3.15 Superstructure blockwork/brickwork — `WALLING` → §B.2 (m², thickness stated)
- **Inputs:** wall strips (inside-inside lengths), wall thickness (200/150/100 mm
  HCB `LOCAL`; course brick 230/115 `IN`), wall height band, **opening schedule**.
- **Formula:** `A = Σ Nos×L×height_band×(thickness into m³ if required)`;
  `Net = A − B`, `B = Σ openings (Nos × W × H [× t])`.
- **Considerations:** height band stops at beam soffit
  (`4572 − 300 beam-below-slab = 4272` course example); full opening deduction
  (lintel zone not added back — lintel is its own item, §3.10).
  Ethiopian practice prices **HCB blockwork by m² per thickness** (`LOCAL` BOQ:
  200 mm @1402.27, 150 mm @1296.36, 100 mm @1085 Birr/m² in _New file).

### 3.16 External walling extras — column faces
- External plaster/wall faces include the **exposed column face strips** between
  wall face and column face (width = column projection, e.g. 381 mm × Nos) (`LOCAL`
  + course both do this).

### 3.17 Shuttering (formwork) — `SHUTTERING_*` → §A.2/§B.1 (m²)
General rule: shuttering = **contact faces of the member as cast**, measured on the
faces that actually receive boards. PCC gets none; footings get base-block sides only.
- **`SHUTTERING_FOOTING`:** `perimeter × H1 × Nos` (frustum slope faces excluded
  in course method — `TBD-LOCAL` Q5).
- **`SHUTTERING_COLUMN`:** `perimeter × H_clear × Nos`, where
  `H_clear = concrete band height − intersecting member depths`
  (top: − beam depth below slab; bottom: − frustum zone). Course: 4572−300=4272 above
  plinth beam; below-plinth band similarly trimmed.
- **`SHUTTERING_BEAM`:** two side faces at **inside-inside length × depth-below-slab**
  + bottom face `L_inside × B`. Plinth beams: because sides are flush, measure the
  full outer run and add exposed column-face strips between beams (course: 381 mm
  strips × 28) — the same strip logic as §3.16.
- **`SHUTTERING_SLAB`:** soffit panels **net of beam widths** (measure panel-by-panel
  between beams) + edge faces `perimeter × slab T`.
- Striking periods (`ET`): column/wall/beam-side 16 h; slab soffit 21 d;
  beam soffit 21 d; cantilever props 14 d. (Programme data, not quantity.)

### 3.18 Plaster & finishes — `PLASTER_INT`, `PLASTER_EXT`, `FLOOR_FINISH` → §B.6/§B.7 (m²)
- **Internal plaster:** inner faces `Σ L_inner × ceiling_height` + ceiling area
  − openings (D/W/V schedule). Thickness stated (10–18 mm `IN`; 12 mm typical).
- **External plaster:** outer faces `Σ L_outer × (ceiling height + slab T)` +
  column face strips (§3.16) − openings.
- **Marble/tile floors:** room area **+10% wastage** (`IN`); tile count =
  `(area × 1.10) / tile area` when ordering (BOQ quantity stays m²).
- Painting/glazing measured by area; edges by length (`ET`).

### 3.19 Reinforcement — see §4 (Bar Bending Schedule) → §A.2/§B.1 steel lines (kg by diameter)

---

## 4. Bar Bending Schedule (BBS) procedure

Source: course Module 9 + your `Bar Schedule` sheet (`LOCAL`).

**Sheet organisation (`LOCAL`):**
`LOCATION | Bar Type | Bar dia (mm) | Bar shape | Bar Length | No. of Members |
No. of Bars | Total No. of Bars | LENGTH allocated per diameter (6, 8, 10, 12, 14, 16, 20, 24)`
Sections by structure part and member (`SUB STRUCTURE ▸ Footing Pad / Foundation
Column / Grade Beam / Ground Floor beam @ +0.00 / SLAB @ LEVEL +0.00 / COLUMN
b/n … / STAIR CASE b/n …`), rows keyed by axis and bar position
(Top / Negative / Bottom / St stirrups / distribution / space bars).

**Per bar:**
1. **Cutting length** = sum of straight lengths (member dim − 2×cover based) **+ hook
   allowances**: 45° → **1d**, 90° → **2d**, 135° → **3d**, 180° → **4d** per bend (`IN`).
2. **Number of bars** (spaced bars) = `(opposite length − 2×cover) / spacing + 1`.
   *Mesh application QS-confirmed 2026-12-28: cover belongs in the equation —
   count and length both use `D − 2×cover` (`ELEMENT_LABEL_TEMPLATES.md` ET-02).*
3. **Unit weight** = `d²/162 kg/m` (`IN` formula; `LOCAL` sheet uses exactly:
   Ø6 0.222 · Ø8 0.395 · Ø10 0.617 · Ø12 0.888 · Ø14 1.21 · Ø16 1.58 · Ø20 2.47 · Ø24 3.55).
4. **Weight** = cutting length × unit weight × total bars.

**Concrete covers (`IN` course, `TBD-LOCAL` Q4):** footing 50 mm, column 40 mm,
beam 25 mm, slab 15 mm, stair 15 mm (IS-style; confirm ET values).
**Local drawn evidence (2026-12-28):** beam cover **30 mm** on `Sec. 1-1`
(inner 440×240 within 300×500) — supersedes the IN 25 mm for that office's
beam details; slab/footing/column covers still to confirm (§8 Q4).

**Aggregation:** lengths summed per diameter per structure part → kg per diameter →
BOQ steel lines (`Diam Ømm Deformed bar`, kg, split sub/superstructure).
`LOCAL` audit: sub-structure steel in BOQ links to Bar Schedule subtotal row 106
(footing/column/grade-beam sections); superstructure steel is hardcoded — see §7.

---

## 5. Materials conversion & rate build-up

**Dry-volume method (`IN`, agrees with `ET` Ch.4 example):**
- Dry volume of concrete = wet volume × **1.54**.
- Cement: 1 bag = 50 kg; OPC density 1440 kg/m³ → **1 bag = 0.035 m³**.
- Ingredient = dry volume × (part / sum of parts); sand/aggregate ×35.28 → ft³ if needed.
  Sand density 1400–1600, aggregate 1450–1700 kg/m³.
- Nominal mixes ≤ M20; design mixes > M20. (Course M25 1:1:2 → 11 bags, 13.58 ft³
  sand, 27.16 ft³ aggregate per m³; CEng example C-25 → 7.4 bags/m³ `ET`.)

**Unit rate build-up (`ET` CEng Ch.4.8):**
```
Total Cost TC = Direct Cost DC + Indirect Cost IC
DC = Materials + Labour (crew-output method) + Equipment
IC = overheads % + profit %  (course example: 15% + 20% = 35% of DC)
VAT = 15% of construction cost;  Income tax = 30% of gross profit
```
DM's **AA-DC direct-cost data is the DC baseline** (single direct rate per item, no
labour split — Bureau format). The engine must keep rate provenance explicit:
**given** (AA-DC edition + code) vs **estimated** (matched/suggested), per the
original workflow sketch's Output box.

---

## 6. Constants register

| Constant | Value | Source | Status |
|---|---|---|---|
| Working space — excavation (pit/trench) | 250 mm/side | `ET` BaTCoDA §023134 | Adopt — **primary-source verified** 2026-12-28; office-practice check remains (§8 Q1) |
| Working space — bulk excavation (no drawn limits) | footprint + foundation working space; **cap 500 mm/side** | `ET` BaTCoDA §023133 | Adopt (primary-source verified) |
| Excavation measurement stages | successive **1500 mm** stages from starting level | `ET` BaTCoDA §023132 | Adopt — aligns 1:1 with AA-DC depth bands |
| No-deduction threshold | voids/openings **≤0.25 m² not deducted** | `ET` BaTCoDA §03154 (concrete), §03254 (formwork), §0465 (masonry) | Adopt; plaster practice QS-check (§8 Q8) |
| Disposal (cart away) identity | excavation void − backfill − stockpiled/reused | `ET` BaTCoDA §02315 | Adopt (primary-source verified) |
| Site clearance / topsoil | clearance **by area** incl. trees ≤80 mm ⌀ (§023121); topsoil strip **200–300 mm** (§023131) | `ET` BaTCoDA | Adopt (primary-source verified); supersedes earlier CEng-summary '1 m/side' for bulk (cap 500 mm) |
| Working space — course (Indian) | 75 mm/side | `IN` | Superseded by ET for DM |
| PCC thickness | 150 mm (range 100–150) | `IN` | TBD-LOCAL Q2 |
| PCC grade | C-5 lean | `ET` | Adopt |
| Concrete grades | C20 slabs 1:2:4; C25 structural 1:2:3 | `ET` | Adopt |
| Lintel bearing | 230 mm/side | `IN` | TBD-LOCAL Q3 |
| Column/beam covers | 50/40/25/15 mm | `IN` | TBD-LOCAL Q4 |
| Hook allowances | 45° 1d · 90° 2d · 135° 3d · 180° 4d | `IN` | Adopt (check ET BBS refs) |
| Bar unit weight | d²/162 kg/m | `IN` + `LOCAL` ✓ | Adopt |
| Dry volume factor | 1.54 | `IN` + `ET` example ✓ | Adopt |
| Cement bag volume | 0.035 m³ (1440 kg/m³) | `IN` | Adopt |
| Brick count (Indian std 190×90×90) | 500/m³ | `IN` | N/A — ET walling is HCB (`LOCAL`) |
| Floor wastage (marble/tile) | +10% | `IN` | TBD-LOCAL Q6 |
| Slab thickness | 125–150 mm | `IN`/`ET` | From drawings |
| VAT / income tax | 15% / 30% of gross profit | `ET` | Adopt in engine |

---

## 7. Relation map & audit findings (from the two real BOQ files)

Formula-level chain in `BOQ.xlsm` (G+1, grand total 30,060,710 Birr):

```
Take off Sheet ──(Nos×L×B×D strips by axis, deductions as notes)──▶ C-term totals
      │  BOQ!D = 'Take off Sheet'!C…        Bar Schedule ──▶ per-dia kg subtotals
      ▼                                            │  BOQ steel D = 'Bar Schedule'!K106…
BOQ (qty × rate = amount; "Total carried to summary" per trade)
      │  Summary!E = BOQ!F…
      ▼
Summary (A, B → Total A+B → +15% VAT → Grand Total)
```

**Findings (requirements for DM):**
1. **Masonry foundation A.3 is orphaned in both files** — priced in BOQ
   (3,950,647 Birr in _New; 1,027,744 Birr in G+1) but referenced by no Summary
   cell; Total A = Excavation + Concrete only. *Requirement: engine completeness
   check — every BOQ trade total must land in Summary or be explicitly flagged.*
2. **BBS→BOQ steel link is partial** (`LOCAL` G+1): BOQ sub-structure steel links
   to Bar Schedule row 106 subtotal (sections ≤ row 103). Sections at rows 108–171
   (GF beam/slab/column/staircase; Ø8 1,014.94 kg, Ø16 882.97 kg, Ø20 1,185.60 kg…)
   are **not linked anywhere**, and superstructure steel quantities are hardcoded.
   BBS grand total Ø8 21,679.59 kg ≠ priced 20,664.65 kg.
   *Requirement: steel lines must link to BBS totals per structure part; unlinked
   BBS sections must raise a reconciliation flag — never silent.*
3. **`BOQ _New.xlsm` has no Take off Sheet / Bar Schedule** — quantities typed
   (round numbers), only Amount = qty×rate is formula. *Requirement: DM quantities
   always carry provenance (task + inputs), never bare numbers.*
4. **Item numbering/units are unreliable** (duplicate codes; `m2`/`M2`/`ml`/`Ml`).
   *Requirement: normalise units at ingest; match rates by description, not code.*

---

## 8. Open questions for QS confirmation

1. **Working space — spec answered, practice to confirm:** BaTCoDA primary source (verified 2026-12-28) mandates **250 mm/side** for pit/trench (§023134) and caps bulk working space at 500 mm/side (§023133). Remaining check: do your takeoff sheets use 250 mm? (Compare pit dims vs footing sizes in `BOQ.xlsm`.)
*Evidence 2026-12-28 (CAD test 004 takeoff): bulk working space **0.5 m/side**
applied via CAD offset area (130.62 → 247.16 m²) — practice matches the
§023133 cap; pit 250 mm practice still unconfirmed (that pit block is zeroed).* 
2. **PCC thickness** used locally: always 150 mm, or varies 100–150?
3. **Lintel bearing:** 230 mm/side locally, or per ET spec/detail?
4. **Concrete covers** per member — **partially answered:** beam cover **30 mm
   drawn** (`Sec. 1-1`, 2026-12-28). Still confirm slab cover (the `c` in the
   ET-02 mesh equation), footing and column covers from sections/notes.
5. **Footing frustum shuttering:** included in local shuttering quantities or
   base-block sides only (course method)?
6. **Wastage allowances:** marble/tile +10% locally? Any wastage on blockwork?
7. **Masonry A.3 treatment:** deliberate exclusion from Summary, template bug, or
   priced elsewhere? (Both files do it — likely template behaviour; confirm intent.)
8. **HCB blockwork measurement:** per m² by thickness only, or any opening-deduction
   threshold (small openings ignored)?
9. **Staircase quantity route** locally: waist+landing+steps triangle method, or
   slab-area simplification?
10. **Rates:** which BOQ rates are AA-DC-derived vs market-estimated in your files —
    needed to calibrate the engine's given/estimated split.

---

*Evidence base: Redgrave course transcripts + worked sheets (9 modules), CEng 5212
lecture note Ch.3–4, formula-level audit of `BOQ.xlsm` / `BOQ _New.xlsm`. Raw client
files analysed off-repo; only derived rules recorded here.*
