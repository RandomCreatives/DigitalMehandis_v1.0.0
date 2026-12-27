# Roadmap and UX principles

Date adopted: 2026-12-21

## Build order: one discipline at a time, then one comprehensive project

Digital Mehandis is built and tested **one discipline at a time**, then
combined into a single comprehensive project (one login, one project shell,
one BOQ/pricing/export pipeline):

| Order | Discipline | Status / notes |
|---|---|---|
| 1 | **Architectural + Structural (together, simultaneously)** | Developed and tested together because they reference the same thing for most part: the same drawings, levels, grids, walls, columns, beams, slabs, and openings. Architectural measurement rules (wall/opening/room/finish quantities) and Structural rules (element takeoff + reinforcement detailing/BBS) are built against that shared geometry from the start, instead of duplicating references later. ET Detail (Biruk's project) is the Structural specialist reference; see `docs/ET_STRUCTURAL_REVIEW.md` and `docs/CODE_PROVENANCE.md`. First Structural slice: clean-room beam detailing → BBS → QS review. Columns/slabs/stairs follow only after QS validation of the beam flow. Reinforcement/BBS calculations stay Structural-only. |
| 2 | **Electrical** | Currently in progress. Same pattern: specialist inputs → calculated quantities → PENDING suggestions → QS review → BOQ/pricing, referencing the same shared geometry where applicable. |
| 3 | **Sanitary** | Next, after Electrical. Same pattern again (fixtures/pipework takeoff). |
| Final | **One comprehensive Digital Mehandis project** | Architectural · Structural · Electrical · Sanitary in one project shell, sharing drawings upload, quantity review, BOQ, rates/pricing, and exports. |

**Phase 2 (note for later, recorded 2026-12-26): generate a working schedule
out of the BOQ.** After Phase 1 delivers drawings → elements → quantities →
priced BOQ, Phase 2 takes the generated BOQ and produces the construction
working schedule: work items sequenced with durations, crew/resource needs,
and a timeline (bar chart/programme), so the project has both the cost view
(BOQ) and the time view (schedule) from the same reviewed quantities.
Prerequisites: the BOQ quantity chain must be unified and trustworthy first
(one reviewed suggestion pool — see `docs/KNOWLEDGE_BASE.md` R-07 context);
duration/productivity norms come from knowledge-base sources (bureau direct
costs for rates; labour/machinery productivity references registered as
KB-W02/KB-W03). No Phase 2 code until Phase 1 BOQ output is QS-validated.

**Integration rule:** specialist logic lives *inside* each discipline;
governance stays *shared* — authentication/project ownership, drawing
categories, PENDING→reviewed suggestions, audit logs, BOQ/pricing, and
exports are never re-implemented per discipline. Each discipline slice must
pass its own hand-checked calculation examples before it is combined.

**Architectural + Structural rule:** because both disciplines reference the
same building geometry, they share one referenced model — drawings, levels,
grids, walls, columns, beams, slabs, and openings are captured once and
referenced by both. What stays separate is the *measurement rule set* and
the quantity classification: Architectural produces wall/opening/room/finish
quantities (`discipline = ARCHITECTURAL`), Structural produces element and
reinforcement quantities (`discipline = STRUCTURAL`, the only place BBS
calculations live). Shared references, separate rules, one review pipeline —
so a wall measured once can feed architectural finishes and structural
element checks without being entered or interpreted twice.

## UX principles (adopted for all disciplines and the unified shell)

We adopt whatever best serves the user: **ease, intuitiveness,
practicality, and a modern, unambiguous UI/UX.**

### Ease
- Fewest steps to a correct result: smart defaults from the governing
  standard (e.g. EBCS), live preview before saving, no re-typing data that
  already exists elsewhere in the project.
- One obvious primary action per screen; secondary actions stay secondary.

### Intuitive
- Familiar patterns users already know from QS practice: forms, tables,
  cutting lists, review queues.
- Plain-language labels (with units), icons always paired with text.
- Learn once, use everywhere: every discipline uses the same layout and
  components, so skills transfer between Structural, Electrical, and Sanitary.

### Practical
- Built for real office/site work: totals always visible, exports
  (Excel/DXF/PDF) from the same data the user just entered, errors that say
  what to fix, and nothing saved silently.
- Fast feedback on every input; previews never persist hidden state.

### Modern
- One consistent design system (existing cards, chips, tables, buttons,
  Tailwind styling). No wholesale import of standalone-HTML aesthetics;
  specialist tools' *ideas* are re-expressed in Digital Mehandis's UI.

### Unambiguous
- Units on every number (m, mm, kg); consistent decimal formatting.
- Status is words, not colour alone: Draft / PENDING / Reviewed-Approved.
- Calculations are auditable: inputs, intermediates, and totals are shown,
  and preliminary/preview output is labelled preliminary — never mistaken
  for approved quantities.
- One term, one meaning across the app; warnings state the problem *and*
  the remedy.

## Applying these principles

Every new feature (starting with Electrical, then Sanitary, then the
unified discipline shell) is checked against this list before merge:
*Is it easy? Is it obvious without training? Does it work in a real QS
workflow? Does it look and behave like the rest of Digital Mehandis? Could
a user misread what a number, status, or button means?* If in doubt, choose
the option the user would describe as clearest.

## Long-run: open community-tool ecosystem (user idea, 2026-12-26)

DM's input doors multiply if Ethiopian/African developers build
open-source extraction tools (CAD plugins, ETABS exporters, viewers,
schedule readers) that feed the **same PENDING-suggestion pool**.
DM's job is to keep the input contract simple and stable (suggestion
JSON/API), publish the formats, and curate/credit tools via the
knowledge base — letting many small community tools grow the federation
instead of DM building every door itself. Quality is gated by design:
everything arrives as PENDING until QS review, so openness does not
weaken trust. Signal: agent-assisted CAD workflows (e.g. Autodesk's
Fusion 360 → Revit agent article, KB-W13) keep lowering the barrier to
building such tools. First-party precedent: the user-side ETABS
extractor pattern (KB-W11).

## Long-run: AI element differentiation (user idea, 2026-12-27)

Viewer first, minimal: the read-only simple-viewer core (KB-W16,
MLightCAD) stripped to DM's review POV — navigate, layers, click an
element, see its DM record. No AI surface in that core.

Later, an AI layer may **differentiate elements** — classify raw
geometry + text into beams, columns, walls, slabs, doors, grids — and
feed the same PENDING-suggestion pool as every other door. QS remains
the judge: AI proposes with source refs and confidence (R-06),
deterministic Path-A rules stay the first line wherever they are
reliable, and nothing AI-produced is ever auto-approved. Pattern
references (study clean-room): MLightCAD's `cad.*` script API / MCP
tools / CAD Flow (KB-W16) and the DWG previewer's MCP quantity tools
(KB-W18). Hard constraints inherited from the ecosystem model above:
drawings stay within DM tenancy, and no AI component is a dependency
of the minimal viewer — it must work fully without one.
