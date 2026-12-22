# ET Detail structural review and Digital Mehandis integration decision

Date: 2026-12-21

## Question

Should ET Detail (the single-file `index.html` in Google Drive) become part of
Digital Mehandis's Structural section — Structural Takeoff, Reinforcement
Detailing, and Bar Bending Schedule — and if so, how?

## Short answer

**Use ET Detail as a feature/requirements reference only. Do not adopt its code
as the foundation of the Structural section, and do not copy it.**

The beam-detailing proof of concept implemented alongside this document
(`backend/app/utils/beam_detailing.py`, BBS `beam-detailing` endpoints, and the
Beam Detailing panel on the BBS page) is an independent clean-room
implementation written for Digital Mehandis's existing authenticated,
PostgreSQL-backed, QS-reviewed workflow. No ET code, assets, embedded data,
branding, or drawing output is included.

## What was reviewed

The newest Drive copy was downloaded for read-only inspection (not committed):

- Drive file `index.html`, ID `1mm-lQn0VAbOvgkD_SGvJgsoQu3ngQCWu`,
  Drive-reported size 3,243,487 bytes, MD5 `e84ceb26e2b5a3b89057c1518110f6e6`
- Downloaded size 3,246,672 bytes, SHA-256
  `59083431f49e8230f19ca6ddc25a3327bbbcf509280c21c1b4614e3c80db999e`
  (3,185 bytes larger than Drive metadata — consistent with the
  preview/rewrite markers noted in `docs/CODE_PROVENANCE.md`)

Independently verified counts/observations from that copy:

| Observation | Value |
|---|---|
| Total lines | 26,425 |
| Largest inline script | 2,503,237 characters |
| `function` declarations in largest script | 1,042 |
| `getElementById` calls in largest script | 863 |
| `innerHTML` assignments in largest script | 133 |
| `fetch(` calls in largest script | 0 (offline, browser-local design) |
| `localStorage` / `indexedDB` mentions (whole file) | 4 / 1 |
| WebAssembly mentions / `exports.` references | 4 / 9 (consistent with a very small embedded WASM module) |
| Largest script syntax check | **fails**: `node --check` → `function undefined {` |
| Demo-limit markers | present (e.g. a demo stair-export blocker, storey caps) |
| Feature vocabulary | beams, columns, slabs, stairs, schedules, DXF/CSV/XLSX/print exports, EBCS/Eurocode references |

Not re-verified in this pass (reported by an earlier review, treated as
plausible but unconfirmed): exact obfuscated-identifier counts, exact WASM
export names, and the claim that a DWG-labelled button downloads DXF.

## What is genuinely impressive

As a product, ET Detail covers a lot: beam/column/slab/stair detailing,
reinforcement schedules and takeoffs, SVG drawings with a 3D preview, project
save/load with undo/redo, offline operation, and CSV/DXF/XLSX/print exports
with code references. That feature list is a useful requirements checklist for
Digital Mehandis's Structural section.

## Why its code cannot be the foundation

1. **Legal hold.** The file's embedded Terms of Use reserve all rights and
   prohibit copying/modification/redistribution without prior written
   permission (see `docs/CODE_PROVENANCE.md`). No such permission, license
   text, or pristine source has been recorded. The “Open Source Web” title is
   not a license grant.
2. **The Drive copy is not reliable source.** It does not parse
   (`function undefined {`), contains preview/rewrite markers, differs in
   size/hash from Drive metadata, and carries demo restrictions. It cannot be
   judged — or safely reused — as the real ET product.
3. **Architecture mismatch.** One ~2.5 MB inline script coupling calculation,
   DOM rendering (863 `getElementById`), state, and exports fights
   Digital Mehandis's authenticated PostgreSQL model, project ownership,
   PENDING→reviewed suggestion workflow, revisions, and audit logs. Adopting
   it wholesale would create two competing sources of truth and bypass review
   and authorization controls.
4. **Opaque calculation core.** Detailing math partly lives in a tiny embedded
   WebAssembly module with generated export names that cannot be audited from
   this copy. Quantities that feed BOQs and prices must be independently
   checkable — ours are (see the hand-computed test example).
5. **Security/validation surface.** 133 `innerHTML` assignments and unvalidated
   project-JSON import, with no evident CSP/sanitizer/schema layer in this
   copy, would need a full XSS and input-validation remediation before any
   exposure. (No confirmed exploit is claimed — only that review is required.)
6. **Persistence mismatch.** Browser-local storage and versioned sample JSON
   projects do not map onto typed, validated Digital Mehandis models without
   a schema/migration layer that does not exist in the copy.

## Fit with Digital Mehandis (what we kept)

Digital Mehandis already had the authoritative pieces ET lacks: authenticated
projects, BBS bars with cutting lengths/weights, cutting lists, Excel export
via `openpyxl`, idempotent sync to **PENDING** `SuggestedQuantity` rows, QS
review (approve/reject), and audit logging. The integration therefore adds
only the missing beam-level input and drawing, on top of those pieces:

```
Validated beam input (Pydantic: diameters, fit-inside-links, cover)
  → server-side BBSCalculator quantities (beam_detailing.py)
  → SVG elevation primitives (frontend renders typed elements, no innerHTML)
  → DXF elevation + cross-section (ezdxf, our backend tooling)
  → Save to BBS (BBSBar rows + BEAM_DETAILING_SAVED_TO_BBS audit log)
  → Existing sync-to-boq → PENDING suggestions → QS review → BOQ/pricing
```

## Implemented POC scope (one beam, deliberately)

- Inputs: mark, clear span, width/depth, cover, bottom/top bar diameter+count,
  link diameter+spacing, section, standard. Unsupported diameters and
  impossible geometry (cover ≥ half the smaller dimension; bars that cannot
  fit inside the links) are rejected with 422s.
- Quantities: longitudinal bars via the existing `BBSCalculator`
  (`STRAIGHT`, existing 2×cover convention so preview == saved BBS totals);
  closed links via a new `CLOSED_LINK` shape using documented assumptions
  (centreline perimeter, 4 bends at the shared 2d deduction, two 10d hooks,
  first link inset 50 mm). Warnings for wide link spacing, high span/depth
  ratio, missing top bars, and low cover.
- Hand-computed reference example (also the test oracle): 4.0 m span,
  250×500 mm, 40 mm cover, 4Ø16 bottom, 2Ø12 top, Ø8@200 links →
  25.752 + 7.246 + 9.820 = **42.818 kg**, 20 links.
- Drawing: schematic elevation with link ticks and dimensions; DXF with
  elevation + cross-section on named layers. Both labelled preliminary.

## Building 3D assessment and Digital Mehandis v1 (2026-12-22)

ET's "Building 3D" was re-inspected in the same Drive copy. Verified facts:
there is **no WebGL and no Three.js/Babylon** — it is a custom Canvas-2D
projection renderer (`building3D` identifiers/labels, plus per-member
"Beam/Column/Floor/Stair · 3D preview" views). ET itself labels the
principle: *"Show or hide reinforcement in this 3D view. BBS stays
unchanged."*

### Why Building 3D helps Digital Mehandis

- **Coordination:** beams, columns, slabs, and stairs seen together expose
  placement errors (missing/misaligned members) that 2D tables hide — and
  Architectural + Structural share this same geometry, so one 3D view
  serves both disciplines.
- **Comprehension:** QSs, engineers, and clients grasp a frame faster in 3D
  than in schedules; it also makes the *review* of generated quantities
  faster and more trustworthy.
- **Cross-checking:** member counts/lengths/areas read off the model can be
  compared against Takeoff/BBS totals as a sanity check.
- **Later disciplines:** Electrical/Sanitary runs and fixtures can be
  overlaid on the same building volume for coordination.

### Decision: 3D is a view, never the quantity source

Adopted principle (mirrors ET's own label): the 3D view renders the model;
**BOQ/BBS quantities remain authoritative only in reviewed Takeoff/BBS
records.** The 3D preview computes no bill quantities and writes nothing.

### Implemented v1 (clean-room, in this repo)

`frontend/src/lib/structural3d.ts` plus the **Building 3D** tab
(`structural-3d` route, next to Take-off/Bar Schedule):

- Schematic frame generated from grid inputs (bays X/Y, floors, spacings,
  floor height, member sizes) with element toggles (columns/beams/slabs)
- Dependency-free orthographic SVG projection (painter's algorithm,
  per-face shading): drag to rotate, Iso/Front/Side/Top presets, zoom,
  hover labels per member, live counts/length/area summary
- Explicitly labelled "preview only — BBS stays unchanged"

Next steps when the shared Architectural+Structural element model lands:
drive this view from captured project elements (not page inputs), add
per-member previews linked to BBS/detailing records (beam preview for the
beam-detailing POC first), then stairs, reinforcement-in-3D, and
Electrical/Sanitary overlays.

## Limitations and next steps

- This is quantity detailing, **not** structural design verification. Bar
  sizes/counts are inputs; laps, anchorage, curtailment/cranking, shear and
  serviceability checks remain the designer's/QS's responsibility. The test
  example's arithmetic is hand-derived, but project use still requires an
  independent QS/engineering check against the governing EBCS provisions.
- Do not add columns, slabs, stairs, 3D, or WASM until the beam flow is
  validated on a real project by a QS.
- If ET-derived code is ever to be reused, first obtain: written permission
  from the copyright holder(s) on GPL-compatible terms, a pristine readable
  source with hash, and a third-party asset inventory (see
  `docs/CODE_PROVENANCE.md` checklist). Extract at most small, readable, pure
  helpers behind typed validation — never the standalone HTML wholesale.
- Known pre-existing issue untouched here: `BBSCalculator` bend-deduction
  conventions differ between shapes (e.g. `SPIRAL` vs the shared 2d factor).
  Reconciling them needs independent QS validation, not a drive-by change.
