# CAD-to-BOQ Redesign — From the Original Sketch to a Buildable Architecture

**Status:** design decision record, agreed direction (2026-12-27). Companion:
`docs/KB_TASK_DEFINITIONS.md` (the rules this architecture executes).

## 1. Origin: the year-old sketch

The workflow was designed on paper a year ago (hand sketch + clean redraw):

- **CAD Files** — AR · ST · SN · EL as one building set.
- **Drawing Data Extractor** — *"finding task-related drawing data"* (unnamed in sketch).
- **Knowledge Base** — *"defining tasks & engineering considerations"*, dashed arrows
  feeding logic into extractor and engine ("working logic feeding main engine").
- **BOQ Engine** — *"main logic: sum-up & processing of given drawing data"*.
- **Cost Data** — govt cost data: list of tasks + unit rate.
- **Output (BOQ)** — tabulated: list of tasks, amount of work, unit rate
  (given/estimated), total amount estimated.
- Margin notes: data = measurements from drawings = **elevations, dimensions,
  types of the same element**.

The sketch also had a direct **"Data (Numbers, Units) → BOQ Engine"** arrow bypassing
the extractor, and a bidirectional **Extractor ↔ Cost Data** arrow.

## 2. What the sketch got right (keep)

1. **Multi-discipline input as one building** — AR/ST/SN/EL together, not per-file silos.
2. **Task-driven extraction** — hunt what a BOQ task needs; don't dump everything.
3. **Knowledge as a separate layer** — tasks & considerations defined once, evolvable
   independently of data and engine.
4. **Cost Data separate** (tasks + unit rates) and the Output's **given/estimated**
   rate distinction — provenance thinking ahead of its time.
5. **Margin-note typology** — elevations / dimensions / element types become schema
   fields (level, measure, type_key) in the redesign.

## 3. What the built system got wrong (evidence)

DM implemented most boxes but broke several arrows. Current defects:

| # | Defect | Evidence |
|---|---|---|
| D1 | **Two parallel suggestion pools** — `SuggestedQuantity` (`backend/app/db/models.py:176`, written by BBS sync + PDF measurements) vs `QuantitySuggestion` (`backend/app/db/models_phase3.py:113`, written by extraction/conversion services). Review UI queries the latter; the former is invisible to the QS. | code grep |
| D2 | **`FederatedQuantity` has no creation code** (`models.py:208`) — docstring promises promotion from suggestions after review; nothing writes it. `boq_items` reads it and gets nothing. `federation_engine.py` emits its own in-memory dataclass (also named `QuantitySuggestion`) and never persists. | code grep |
| D3 | **`BOQGenerator` reads only legacy `TakeoffItem` + `Rate`** (`backend/app/utils/boq_generator.py`) — the modern pipeline (drawing → suggestion → approval) never reaches pricing; unmatched rates are **silently skipped** (`continue`). | code read |
| D4 | **Discipline is user-declared only** — the system doesn't know AR from ST; no sheet classifier. | drawings module |
| D5 | **DWG is store-only** for quantities (viewer is client-side MLightCAD; server extraction never sees DWG). Viewer investment ≠ ingestion. | PRs #70/#74/#75 |
| D6 | Real-file linkage gaps mirror D1–D3: in `BOQ.xlsm`, BBS sections rows 108–171 and superstructure steel are unlinked from BOQ; masonry A.3 priced but absent from Summary in both files. | `KB_TASK_DEFINITIONS.md` §7 |

Diagnosis: **the boxes were built, the arrows weren't.** The redesign therefore
redraws the middle of the sketch, not its outline.

## 4. Redesign principles

1. **Building Register at the centre, not the Engine.** Canonical elements are owned
   by the building; drawings are *observations* of them. The BOQ Engine becomes a
   downstream consumer of federated quantities. This is what makes AR↔ST tracing,
   cross-checks (AR door count vs ST lintel count), and one-point pricing possible.
2. **One door in.** Delete the sketch's direct Data→Engine bypass. Everything enters
   via Ingest: sheet classified (AR/ST/SN/EL inferred, user declaration as hint),
   units/scale normalised (INSUNITS etc.), then extraction. Kills the second truth
   that `TakeoffItem` became.
3. **Knowledge Base becomes runtime data.** Task definitions (per
   `KB_TASK_DEFINITIONS.md`) stored/versioned as data: task_key, inputs, formula,
   considerations, MoUDC mapping, unit. The extractor hunts per task; the sketch's
   dashed KB arrows become literal.
4. **Extractor emits observations with provenance — and no money arrow.**
   Each observation: discipline, element mark/type, level band, axis/grid ref,
   measure values, `entity_ids` (DXF handles), source layer/drawing, confidence.
   Rate suggestion moves downstream of approval: quantities are judged before prices.
5. **Insert the missing middle box: Reconciliation.** Sketch jumps Extractor→Engine.
   Redesign inserts: grid-based registration (align sheets), a matcher proposing
   cross-sheet links as PENDING candidates, discrepancy flags (AR openings vs ST
   lintels; ST column count vs AR grid), QS adjudication as the gate. Approved
   links promote into `FederatedQuantity` — the writer that doesn't exist today (D2).
6. **BOQ Engine reads federated quantities only.** Manual takeoff demoted to a
   manual-observation writer into the pool (provenance = "measured"). No silent
   drops: unmatched rate → flagged line "rate missing/estimated", never a vanished
   row (fixes D3 and audit finding §7.1/§7.2).
7. **Cost Data pinned per BOQ line.** AA-DC editions (`AA-DC YYYY-Qn`, already the
   pattern) recorded per line with given-vs-estimated provenance + confidence, so
   any priced BOQ is reproducible and auditable.
8. **Viewer = adjudication surface, not a pipeline stage.** The sketch rightly omits
   it. It returns only as the QS confirmation UI over `entity_ids`: click row →
   highlight entity → see AR/ST counterpart. DWG *ingestion* (server converter door)
   is decoupled from viewer technology entirely.

## 5. Target pipeline

Maps onto the CEng/BaTCoDA 4-step process (Taking Off → Squaring → Abstracting → Billing):

```
CAD Files (AR·ST·SN·EL)
        │
        ▼  INGEST                          KB (runtime, versioned)
  classify sheet · normalise units/scale   tasks · formulas · MoUDC map · constants
        │                                            │
        ▼  TAKING OFF                                │
  EXTRACTOR hunts per task ──▶ observations (marks, levels, axes, entity_ids)
        │
        ▼  SQUARING (task formulas, KB_TASK_DEFINITIONS)
  ONE suggestion pool (PENDING) ──────────────▶ QS adjudication (viewer highlights)
        ▲                                            │
        └──────── registration + matcher ────────────┘   (grids; cross-sheet links;
                     discrepancy flags)            approval promotes ▼
                                          FEDERATED QUANTITIES (building register)
                                                     one element · one quantity
        │                                            ▲
        ▼  BILLING / abstracting→BoQ                  │
  BOQ ENGINE ◀── Cost Data (AA-DC editions pinned per line, given/estimated)
        │
        ▼
  OUTPUT BOQ (tasks · qty · rate+provenance · amount · total · flagged lines visible)
```

## 6. Data-model deltas (Stage A specifics)

- **Unify the pools** into one suggestion table keeping the richer field set
  (`QuantitySuggestion`): `task_key`, `entity_ids`, `formula_applied`, `multiplier`,
  `raw/final_value`, `classification_method`, `confidence`, `status`,
  `reviewed_by/at`, `final_quantity`, plus discipline/section/source fields.
  Migration: copy `suggested_quantities` rows in with `task_key` mapped from
  element_category; BBS-measurement writers repointed. Fixes D1.
- **Promotion writer:** on QS approval (status → APPROVED with final_quantity),
  create/update `FederatedQuantity` (`suggested_quantity_id` FK now meaningful);
  cross-sheet links attach N observations to one federated element. Fixes D2.
- **Element register fields** on observations/federated rows: `type_key`
  (F1/C1/B1/D/W…), `level_band`, `grid_ref`, per §2 of the task spec.
- **Engine reads federated only**; `TakeoffItem` becomes a manual-observation
  source; completeness check (every federated row priced or flagged; every
  trade total carried or flagged) — encodes audit findings §7.1–7.2 as tests.
- **Rate provenance columns** on BOQ lines: `rate_source` (AA-DC edition/code or
  `ESTIMATED`), `rate_confidence`.

## 7. Build stages & acceptance checks

- **Stage A — Backbone repair.** Unify pools; promotion writer; engine reads
  federated; no silent drops. *Accept by replaying `BOQ.xlsm` (G+1) through DM:
  takeoff strips → suggestions → approvals → BOQ totals match the file, with the
  masonry-A.3 and BBS-rows-108–171 gaps surfaced as flags, not silence.*
  **Status 2026-12-28 (built, partial):** promotion writer + abstracting +
  BOQ-from-abstract with unmatched-rate flags landed (`modules/federation`,
  tests 92 passed); Step-1 earthwork proof landed (`takeoff_step1.py`:
  Ambaye/Yordanos/Dawit targets reproduce, identity-break/duplicate-link/
  missing-count flags fire). Remaining Stage-A acceptance: full G+1 replay
  through DM (needs takeoff-strip ingestion) — not yet claimed. Prod note:
  new `federated_quantities` provenance columns need a one-time ALTER
  (additive, nullable); do **not** re-run the AA-DC import.
- **Stage B — Ingest + KB runtime.** Sheet classifier (filename/title-block/layer
  prefixes/content stats), unit normalisation, task definitions as data for the
  top tasks (excavation family, PCC, footing/column/beam/slab concrete, lintel,
  walling+openings, shuttering set). *Accept: Tiringo AR+ST classified correctly;
  lintel quantities reconcile AR openings ↔ ST.*
- **Stage C — Reconciliation.** Element graph per sheet (grids → marks/types/levels),
  grid registration, AR↔ST matcher → PENDING links, cross-checks as QS tasks.
  *Accept: column marks traced AR↔ST via grid; door-vs-lintel discrepancy flags work.*
- **Stage D — Viewer binding.** Row↔entity↔counterpart highlighting for adjudication
  (entity_ids already stored). DWG ingestion door (server converter, KB-W10/W17)
  decided on viewer-retest evidence — independent of D.

**Non-goals now:** AI element classification (long-run, deterministic rules first);
contract administration & valuation (CEng Ch.5/7 — later phases); new tables before
Stage A lands.

## 8. Open decisions

1. DWG ingestion door: proprietary parser trial vs server converter (OpenCADStudio/
   ACadSharp) — pending in-browser retest of the new LibreDWG engine (PR #75 bundle).
2. Constants marked `TBD-LOCAL` in the task spec (working space, PCC thickness,
   lintel bearing, covers, wastage) — QS confirmation list §8.
3. Masonry A.3 summary exclusion: intent or template bug? (Affects completeness-check
   severity.)
4. Suggestion-pool migration mechanics (one-shot SQL vs dual-write window) — Stage A
   implementation detail.
