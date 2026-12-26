# Digital Mehandis Knowledge Base

Standard knowledge base for element representation and structural quantity
rules. Original academic/standards documents are stored in **Google Drive**;
this repository holds the source index, citations, and rule summaries written
in our own words. Do not commit copyrighted PDFs/DOCXs to Git unless the
document's license permits it.

Companion docs: `docs/USER_GUIDE.md` (user workflow),
`docs/ET_STRUCTURAL_REVIEW.md` (ET Detail assessment),
`docs/CODE_PROVENANCE.md` (source/license records),
`docs/ROADMAP_AND_UX_PRINCIPLES.md` (product direction).

## Purpose

Ground every element quantity in a traceable chain:

```text
Uploaded drawing element (as drawn)
  → normalized element record (as interpreted)
  → standard detailing/measurement rule (this KB)
  → derived quantity (as derived: steel kg, concrete m³, formwork m²)
  → QS review → BOQ (ETB)
```

Non-negotiable principles:

- **Types are universal, instances are project-specific.** Beams, columns,
  slabs, stairs, walls, openings, footings recur in every building; each
  instance must come from that project's own drawings.
- **Unknown stays unknown.** If a drawing does not state a value, record it
  as *not stated / assumed — QS to confirm*. Defaults are labelled
  assumptions, never silently invented facts.
- **One calculation authority.** Internal lengths in metres, one unit-weight
  table, one bar-shape vocabulary. Source-specific codes (e.g. ET shape
  codes) are preserved as source references and mapped explicitly.
- **Every derived number links evidence:** drawing ID/revision, entity or
  callout, KB rule ID, and reviewer decision.

## Rule status values

| Status | Meaning |
|---|---|
| `VERIFIED` | Checked against a shared source document recorded below |
| `REFERENCE` | Academic/background source recorded below; informing design |
| `EXISTING_CONVENTION` | Current code behaviour, pending verification against shared sources |
| `ASSUMPTION` | Working assumption; requires QS/engineering validation before project use |

## Source register

Originals live in Google Drive. Record the Drive file ID/link for each.

| ID | Document | Type / year | Drive ID / link | Elements & topics | Access / license notes | Status |
|---|---|---|---|---|---|---|
| KB-000 | *(pending — user uploads)* | — | — | — | Drive searched 2026-12-21: no knowledge-base documents uploaded yet (only an unrelated stabilization patch found) | — |

When adding a source: record Drive ID, bibliographic details, license/access
basis, elements covered, and the rules extracted from it (below).

## Rule index

Seeded from current code conventions. Each `EXISTING_CONVENTION` item must be
upgraded to `VERIFIED` (with source + clause/page) or corrected once the
shared Drive documents arrive.

| Rule | Statement (own words) | Applies to | Code location | Status |
|---|---|---|---|---|
| R-01 | Tension lap allowance: **50d** for EBCS 3, **40d** for BS 8666, where d = bar diameter | All longitudinal bars | `backend/app/utils/bbs_calculator.py` (`calculate_lap_length`); mirrored in `frontend/src/lib/calculations.ts` | `EXISTING_CONVENTION` |
| R-02 | Steel unit weights (kg/m): Ø6 0.222, Ø8 0.395, Ø10 0.617, Ø12 0.888, Ø16 1.578, Ø20 2.466, Ø25 3.853, Ø32 6.313 | BBS weights everywhere | `backend/app/core/constants.py` (`UNIT_WEIGHTS_KG_PER_M`) | `EXISTING_CONVENTION` |
| R-03 | Closed-link cutting length uses centreline perimeter, 4 bends at 2d deduction each, two 10d hooks, first/last link inset 50 mm from support face. Preliminary detailing only — verify against governing code/spec | Beam links/stirrups | `backend/app/utils/beam_detailing.py` constants; `CLOSED_LINK` shape in `bbs_calculator.py` | `EXISTING_CONVENTION` |
| R-04 | Bar-shape vocabulary: `STRAIGHT, L_SHAPE, HOOK, U_SHAPE, SPIRAL, CLOSED_LINK`. ET/source shape codes must be mapped explicitly; unsupported shapes flag for QS review, never default silently | BBS | `backend/app/core/constants.py` (`BAR_SHAPES`) | `EXISTING_CONVENTION` |
| R-05 | Concrete/formwork member rules (joint ownership between beam/slab/column, clear-height formwork, opening deductions) — to be extracted from shared sources + ET detailing rules, QS-validated, with hand-checked examples before coding | Beams, slabs, columns/shear walls, stairs | Future `backend/app/utils/concrete_formwork.py` (not yet implemented) | `ASSUMPTION` |
| R-06 | Element representation has three layers — as drawn / as interpreted / as derived — with source refs, confidence, and explicit unknowns at each layer | All elements, all disciplines | Design principle for the structural quantity core; see `docs/ET_STRUCTURAL_REVIEW.md` | `REFERENCE` |
| R-07 | Ethiopian-format BBS presentation: column order Mark → Member → Ø → Shape → Qty → Clear → Cutting length → Lap → Wt/unit → Total Wt; rows grouped by section with subtotals; summary by diameter (qty + kg) and grand total. Format follows Ethiopian industry/ET-style tables; all values are DM-calculated from BBS bars (single calculation authority, R-01/R-02) | BBS screen table, API `GET /bbs/schedule`, Excel sheets (BBS / Cutting List / Summary by Diameter) | `backend/app/utils/bbs_schedule.py`; `backend/app/utils/exporters.py` (`export_bbs_excel`) | `EXISTING_CONVENTION` (presentation adopted from ET-style tables per user direction 2026-12-21; values DM-computed) |

## Intake checklist (per new document)

For each uploaded document, record:

1. Bibliographic details + Drive ID/link + license/access basis.
2. Elements covered (beam / column / shear wall / slab / stair / wall /
   opening / footing / finishes / MEP) and disciplines.
3. Each rule in our own words, with the source clause/page reference.
4. Inputs required, outputs produced, and units (normalise to metres at the
   boundary).
5. Conflicts with existing rules/code — flag, don't silently overwrite.
6. Code/test mapping: which module implements it, which hand-checked example
   (oracle) proves it.
7. Validation: who confirms it for Ethiopian project use (QS/engineer), date.

## Maintenance

- Changing a `VERIFIED` rule requires a new source record or an erratum note
  plus updated tests/oracles in the same change.
- Academic sources inform design; they do not override governing project
  standards (EBCS / MoUDC / contract measurement rules) unless recorded here
  as the project's chosen basis.
- Preliminary detailing output must always carry its disclaimer: quantities
  support QS measurement; laps, anchorage, curtailment and shear require
  responsible-engineer checking against EBCS before construction use.

## Next actions

1. User uploads academic/standards documents to a Drive folder
   (suggested name: **DigitalMehandis Knowledge Base**) and shares the
   folder name or file links here.
2. Agent inventories each document into the Source register above.
3. Rules R-01…R-05 are verified/corrected against sources; concrete/formwork
   rules (R-05) are extracted with worked examples.
4. Verified rules feed the structural quantity core and the later ET
   detailing adoption (see `docs/ET_STRUCTURAL_REVIEW.md`).
