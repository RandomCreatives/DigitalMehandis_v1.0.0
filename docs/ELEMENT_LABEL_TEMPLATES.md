# Element Label Templates — taking data "off" the labels

Source: QS teaching screenshots *"Learning Elements 1–4"* (Drive folder
`Learning Screenshots`, 2026-12-28) + QS verbal rules. Recorded before any
code, per the standing discipline in `DRAWING_SOURCE_MAP.md` §5.

**Principle:** drawings carry labeled documents — sheet titles/numbers,
grid bubbles, element marks, size-in-label texts, schedule callouts. The
system reads those labels **at the back** (TEXT/MTEXT entities, mark
occurrences, outline rectangles) and produces quantities already in
QS dimension-paper form. The UI is only where the QS reviews the result;
nobody measures the drawing by eye.

Each template records: **label pattern → data taken off → BaTCoDA/KB rule →
takeoff dimension-lines pattern → worked numbers → open checks.**
A value the label does not state is flagged (never guessed) — see flags in §5.

---

## 0. Label patterns seen (the vocabulary)

| Pattern in file | Regex shape (reading aid) | Meaning |
|---|---|---|
| Grid bubble + chain dimension | `A, A′, A″, 1, 2, 3…` + numbers | Location index for every element (the Timising ref) |
| Paired marks at a grid intersection | `F-n` + `C-n` (600×600 dims) | Footing + column sitting on it |
| Member tag written on the member | `BFB-n` | Identity of that beam run on the plan |
| Size inside the tag | `BFB-1(300x500)` | Mark **and** B×D in one text |
| Mesh callout with leader | `Ø8/200` | Slab reinforcement: diameter / spacing |
| Bar text | `3Ø14 L=10500` (+ straight dim below) | Scheduled bar: count × Ø × annotated length |
| Stirrup zone text | `Ø8/120`, `Ø8/180` over dimensioned extents | Link spacing zones along a member |
| Section cut marker | cyan line + `1` | Link: longitudinal detail → cross-section |
| Section title + stirrup tag | `Sec. 1-1`, `ST-01 L=1560` | Cross-section answers counts, cover, stirrup length |

**Label-graph rule:** plan mark → longitudinal detail → cut marker →
cross-section. Tracing follows the labels across sheets (same discipline
as AR↔ST), never visual guessing.

---

## ET-01 — Foundation layout plan (footings + foundation columns)

- **Source sheet:** ST foundation plan (footing outlines = closed
  rectangles in plan; F/C marks are TEXT at grid intersections).
- **Taken off the labels:** grid location of every pair; footing mark
  `F-n`; column mark `C-n` and column size dims; **count of similar
  foundations per mark** (TEXT occurrences).
- **Not in this plan (must come from elsewhere):** footing plan size
  (outline geometry or footing schedule), footing **depth/height and
  founding level** (foundation section), pedestal/frustum shape (section).
  → flagged `PENDING-DIMENSION` until the section/schedule sheet is read.
- **Aggregation rule (QS-confirmed):** similar foundations are added
  together under the given drawing — one takeoff line per mark, unit
  volume × count; differentiation stays visible (see
  `TAKEOFF_STRUCTURE.md` §1).
- **Takeoff pattern (dimension lines):**

```text
Timising      Dimension                                  Squaring
F-1 × N       L × B            (schedule / outline)      │
              +250 +250 mm/side  §023134 (excavation)    ├─ earth: N×(L+.5)(B+.5)×D
              D = depth        (section — PENDING)       └─ conc:  N× vol/shape §03153
C-n           size (label)     height elsewhere (by level, separate lines)
```

- **Open:** footing schedule existence/size source; whether `C-n` at this
  level is a foundation column/pedestal included in foundation concrete
  or column concrete measured by level — decided by the foundation section.

## ET-02 — Beam & slab plan (BFB) + slab mesh reinforcement

- **Source sheet:** ST basement/framing plan. Beam tags written **on the
  beams** (`BFB-1…BFB-9`); slab panels between grids carry mesh callouts
  `Ø8/200` with leaders.
- **Taken off the labels:** beam identity + span (grid chain dims); mesh
  diameter/spacing per panel touched by a leader.
- **Mesh rule with cover in the equation (QS-confirmed 2026-12-28; base
  formula `KB_TASK_DEFINITIONS.md` §4):**

```text
c      = cover (mm) — from member section/notes, a stated parameter, never assumed
D'     = D − 2c        (D = clear panel dim between beam faces;
                        if D is grid-to-grid: D = grid dim − beam widths, shown as deduction lines)
count  = ROUNDUP(D'⊥ / spacing, 0) + 1        (bars in ONE direction, spacing across D'⊥)
length = D'∥                                  (each bar, along its own direction)
weight = count × length × d²/162             (§0334 net weight — Step 3 proof)
```

Dimension lines show every consideration openly: gross grid dim →
less beam widths → less 2×cover = net bar length. (Cover changes lengths
always; it changes counts only when the remainder crosses a spacing multiple.)

- **Worked panel** (grids 1–2 = 7800 × A–B = 6000, `Ø8/200`; cover
  illustrated at c = 30 mm — the drawn beam cover from ET-04; slab cover
  note still to confirm, §5):

```text
bars spaced across the 7800 dim: ROUNDUP(7740/200)+1 = **40 nos**, each L = 6000−60 = **5940**
bars spaced across the 6000 dim: ROUNDUP(5940/200)+1 = **31 nos**, each L = 7800−60 = **7740**
→ 71 bars. (Without cover the counts come out the same here — 40/31 — but
lengths would read 6000/7800; the −2c deduction is the visible QS difference,
and counts diverge whenever the remainder crosses a spacing multiple.)

```
Timising              Dimension lines (considerations visible)        Squaring
Panel A-B × 1-2       6000 grid − beam widths − 2c  → bar L 5940       40 × 5.940 m
Ø8/200                7800 grid − beam widths − 2c  → bar L 7740       31 × 7.740 m
```

- **Applicability check:** a mesh leader touches specific panels;
  representative callouts are common on plans — whether `Ø8/200` blankets
  every panel on the sheet must be confirmed from the sheet note, never
  assumed (`MESH-APPLICABILITY` flag, §5).
- **Beams on the same plan:** identity/spans from tags + grid chain;
  concrete/formwork lengths = inside-inside clear length (KB beam rule),
  proven at Step 2 against the Ambaye `FW&CON` sheet.

## ET-03 — Beam longitudinal detail (BFB-1 between grids A–B)

- **Source sheet:** ST beam detail sheet. Label `BFB-1(300x500)` = mark,
  width × depth; span A–B = 6000 on grid 1; depth dim 500.
- **Bar schedule transcribed literally from bar texts** (annotated length
  is authoritative — and self-checking: straight 10100 + 400 bent = 10500 ✓):

| Bar | Text on drawing | Takeoff/BBS line |
|---|---|---|
| Top longitudinal | `3Ø14 L=10500` (straight 10100 + 400 end bent) | 3 nos Ø14 × 10.500 m |
| Bottom longitudinal | `3Ø14 L=7000` (incl. 400 bent) | 3 nos Ø14 × 7.000 m |
| Stirrups, end thirds | `Ø8/120` over 2000 (=6000/3) | ROUNDUP(2000/120)+1 = **18 nos** (zone 3 identical: ×2 or recompute) |
| Stirrups, middle third | `Ø8/180` over 2000 | ROUNDUP(2000/180)+1 = **13 nos** |
| Stirrup length | `ST-01 L=1560` from ET-04 | 49 nos × 1.560 m Ø8 (before boundary-share check) |

- **Weights of the annotated set** (KB §4, d²/162): Ø14 = (3×10.5 + 3×7.0) m
  × 1.21 ≈ **63.5 kg**; Ø8 = 49 × 1.56 × 0.395 ≈ **30.2 kg**.
- **Open checks:** (a) zone-boundary stirrup shared or counted per zone?
  (b) multiplier — annotated L values exceed the 6000 span and the drawn
  bars continue past grid B, so bars may be continuous across supports:
  QS confirms whether the set is per-span or per continuous run, and the
  lap rule (§0334: laps only if drawn/scheduled). Count of BFB-1 spans
  comes from the ET-02 plan tags.
- **Section link:** blue cut marker `1` on this detail → `Sec. 1-1` (ET-04).

## ET-04 — Cross-section (Sec. 1-1) + stirrup schedule

- **Source sheet:** ST beam detail sheet, `Sec. 1-1 SCALE 1:25` — scale is
  for plotting only; QS takes the **written millimetre dimensions**.
- **Taken off the labels:** `3Ø14` top + `3Ø14` bottom (dots = count
  proof); stirrup `ST-01`, **L=1560**; inner dims 440 × 240; hook dim 100;
  covers **30 mm** (red dims, all four faces shown).
- **Arithmetic checks (the drawing proves itself):**

```text
depth  500 = 440 + 2×30 cover ✓      width 300 = 240 + 2×30 cover ✓
ST-01  L   = 2×(440+240) + 2×100 hooks = 1560 ✓
```

- **Cover evidence:** beam cover = **30 mm drawn** on this office's detail
  — first local-practice datum for KB §8 Q4 (IN course said beam 25 mm).
  Slab/footing/column covers still need their sections/notes.

---

## 5. Flags carried by these templates (never silent)

| Flag | Meaning | Clears by |
|---|---|---|
| `PENDING-DIMENSION` | Footing depth/level/shape not on the plan | Foundation section/schedule screenshot |
| `PENDING-COVER` | Member cover value not yet drawn (slab mesh c) | Section/cover note per member |
| `MESH-APPLICABILITY` | Which panels a mesh leader governs | Sheet note / QS confirmation |
| `ZONE-BOUNDARY` | Stirrup at zone junction counted once or twice | QS convention (validate vs Ambaye BBS, Step 3) |
| `CONTINUITY` | Bar set per span vs per continuous run + lap rule | QS confirmation + BBS oracle |

## 6. Proof status & next evidence

- Templates ET-01…ET-04 recorded from QS teaching screenshots
  (2026-12-28); **written, not yet proven** — each must reproduce its
  oracle (Set 1 `Bar Schedule`, Set 2 Ambaye `BEAM`/`SLAB` BBS sheets +
  `FW&CON`) at its proof-ladder step before code computes from it
  (`TAKEOFF_STRUCTURE.md` §6).
- **Next screenshots requested:** foundation section/schedule (clears
  `PENDING-DIMENSION`, completes ET-01); column section (C-size/cover by
  level); slab section or cover note (clears `PENDING-COVER` for ET-02);
  one title block (sheet labeling convention).
```
