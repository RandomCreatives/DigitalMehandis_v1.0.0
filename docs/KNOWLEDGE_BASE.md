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
| KB-000 | *(academic/standards uploads pending)* | — | — | — | Cost Data series registered below (KB-D01). Academic documents still to be uploaded by user | — |
| KB-D01 | Addis Ababa City Design & Construction Works Bureau — Quarterly **Direct Cost** reports (series) | Government rate reports, quarterly; EC years | Drive folder “Cost Data”: https://drive.google.com/drive/folders/1gGCPcBO8G6kVGdLH657irvfxKelwty0K (22 PDFs, verified complete 2026-12-26: 2013 Q3 → 2019 Q1, EC years) | All work items: demolition, excavation, concrete (by grade/element/mixer), formwork, steel reinforcement (per kg by Ø), masonry/HCB, plastering, finishes. Single direct-cost rate per item (ETB) | Government published rates; originals stay in Drive, parsed data only in DM. Image-only CamScanner scans. Ingestion pipeline (built 2026-12-26): offline OCR (ocrmypdf/Tesseract, or RapidOCR via `backend/tools/ocr_scan_pdf.py` where system packages are unavailable — 2019 Q1 parsed in sandbox 2026-12-26: 765 valid rows in `data/direct_cost/aa-dc-2019-q1.json`, remainder flagged in its report, QS spot-check pending) + `backend/tools/parse_direct_cost_pdf.py` → validated JSON → `POST /rates/import-direct-cost` (ADMIN only, global rates, edition `AA-DC YYYY-Qn` stored in `rate_source`, idempotent re-import, all-or-nothing validation). QS spot-check against PDF pages still mandatory before each load — OCR column association is never auto-trusted | `VERIFIED` pipeline (per-edition rates become authoritative after QS spot-check) |

When adding a source: record Drive ID, bibliographic details, license/access
basis, elements covered, and the rules extracted from it (below).

### Shared web resources register

Anything the user shares while browsing (articles, tools, marketplaces,
repos) is registered here for later reference — “besides the actual program
talk” (program code itself is covered by `docs/CODE_PROVENANCE.md`, not here).
Registered 2026-12-26 unless noted.

| ID | Resource | Link | What it is | Relevance / planned use | Authority & notes | Status |
|---|---|---|---|---|---|---|
| KB-W01 | Civilverse | https://www.civilverse.org/ | Indian civil-engineering blog: Design Criteria & IS Codes, Site Execution & QA/QC, Planning/Scheduling, general articles. Relevant: “Efficient Construction Takeoff”, quantity surveying basics, RCC beam design basics | Student explainers (own words + citation), takeoff workflow wording, common-mistakes review checklist, Phase-2 scheduling background | Low authority for Ethiopian work: Indian IS codes ≠ EBCS; uneven/promotional content. Never a calculation-rule source without EBCS/MoUDC verification | `REFERENCE` |
| KB-W02 | ConKey — Cost Breakdown Excel Sheet for Building Item (Ye-Buna marketplace) | https://ye-buna.com/ConKey?ref=product_detail&product=6a565def8a058_ConKey | Commercial Excel template (3,999 ETB, 42 sold): Ethiopian building work items with material/labour/machinery cost breakdown and editable formulas. Same seller: Road Items Cost Breakdown (ERA/AACRA, machinery productivity m³/hr), Tender Preparation Suite PPA 2025 | Reference for Ethiopian cost-breakdown structure (material+labour+machinery per item) and work-item wording for DM Cost Data/Gov. Rates design; road productivity data may inform Phase-2 scheduling | Commercial product — study structure only, never copy data/formulas/formatting. Inside not yet reviewed; purchase for private reference is user's decision | `REFERENCE` |
| KB-W03 | 2merkato Construction — market prices | https://con.2merkato.com/materials/concrete-work (portal: https://con.2merkato.com/) | Ethiopian construction **input** price watcher (materials + labour wages, ~7 years): category tables Item \| Price (Br/unit) \| Change Br \| Change % \| Last Checked; item pages add price history with source location in Addis Ababa | Input-price benchmark for rate breakdowns; labour/productivity reference for Phase 2; representation model (rate + date + source + change/history) to mirror in DM Cost Data UI | Market reference, not a standard: brand/unit inconsistencies and stale entries exist — normalise units and check dates. Commercial portal — reference/benchmark use only, no wholesale copying | `REFERENCE` |
| KB-W04 | Rust Anything (erkamyaman) | https://github.com/erkamyaman/rust-anything | Open-source (MIT) CLI: records program behaviour, replays inputs against Rust ports, gates differences; `analyze` ranks port candidates, `worth-it` estimates speedup ceiling + porting cost | Decision tool if a Rust hot-path port (e.g. DXF extraction) is ever considered: measure first, port piece by piece | Tooling only; no adoption decided. Current verdict remains: Python backend + containerisation first, Rust only if profiling justifies | `REFERENCE` |
| KB-W05 | CADCraft (storytold/ArtCraft) | https://github.com/storytold/cadcraft | Open-source (MIT OR Apache-2.0) 2D CAD in pure Rust: DXF R12–2018 native read/write, DWG via acadrust (tested only on synthetic files), **browser build via WebAssembly** (`cadcraft-web`), headless CLI/MCP (`info`, `convert`, `query_entities`, `render`). Layered crates: standalone `dxf` reader, `doc`, `render`, `io` | Candidate **in-browser drawing viewer** for QS review (Door 1: user sees the drawing behind suggestions) and possible headless reader (Door 2). Spike pending: real structural DXF + DWG samples | Early development. Web build has no system fonts (SHX→stroke fallback — Amharic annotation rendering at risk); WASM bundle size must be lazy-loaded; DWG fidelity unproven. DM keeps owning interpretation/BOQ regardless. Spike session 1 (2026-12-26, Tiringo G+4 project): DM ezdxf baseline reads the AR DXF fine (8,372 entities, mm, no Amharic text); ST DWG is AC1032; `Tringo.xlsm` BOQ secured as validation oracle. DWG parse + viewer test pending a user-machine run — see `docs/CAD_SPIKE_2026-12-26.md` | `REFERENCE` |
| KB-W06 | cad2data-Revit-IFC-DWG-DGN (DataDrivenConstruction; fork under RandomCreatives) | https://github.com/RandomCreatives/cad2data-Revit-IFC-DWG-DGN | CAD/BIM ETL + QTO workflows: RVT/IFC/DWG/DGN → XLSX/CSV/IFC, batch grouping, validation checks, cost estimation, n8n/PowerShell/CLI | Workflow-pattern study only (extract→group→check→QTO resembles DM suggestion→review→BOQ chain) | **Dual license: MIT covers scripts/docs only — binary converters are proprietary.** Windows-centric; full-BIM scope beyond current DM POV. Do not adopt as dependency | `REFERENCE` |
| KB-W07 | extract-data-dxf (fork under RandomCreatives) | https://github.com/RandomCreatives/extract-data-dxf | Tiny MIT Python script on ezdxf: extracts entities and re-emits a formatted DXF + vector representation | None — DM backend already uses ezdxf more deeply | Redundant with existing DM `dxf_parser`; skip | `REFERENCE` |
| KB-W08 | cad-extract (fork under RandomCreatives) | https://github.com/RandomCreatives/cad-extract | MIT .NET desktop tool: table detection/extraction from DXF/PDF drawings (cells, merged cells, table patterns) → CSV/XLSX/JSON, visual round-trip verification; known bugs listed in README | **Parked idea:** table-pattern approach for drawing schedules (e.g. BBS/door tables) in a later phase | Windows/WPF desktop app — not integrable into DM Python/Vercel stack as-is | `REFERENCE` |
| KB-W09 | dwg2csv (fork under RandomCreatives) | https://github.com/RandomCreatives/dwg2csv | 2011 Python scripts: DWG→CSV via AutoCAD COM ActiveX | None | Requires Windows + licensed AutoCAD per machine; dead approach for a web product — skip | `REFERENCE` |
| KB-W10 | ACadSharp (fork of DomCr/ACadSharp under RandomCreatives) | https://github.com/RandomCreatives/ACadSharp | Open-source (MIT) C# library: read/write DXF ASCII+binary and DWG AC1014–AC1032 (R14→2018), CI-tested with explicit version matrix | Frontrunner **DWG backbone** for a future sidecar worker (DWG→entities/JSON feeding DM pipeline); to contest vs CADCraft/acadrust in spike | Needs .NET runtime (not Vercel/Python serverless) — sidecar service only; adoption only after real-file spike | `REFERENCE` |
| KB-W11 | ETABS API (CSI OAPI) — potential input door | https://www.engineeringskills.com/posts/an-introduction-to-the-etabs-python-api (wrappers on GitHub: `etabs_api`, `etabs-sap-wrapper`, `etabs-extractor`) | ETABS analysis models contain semantically labelled elements: frames with sections (e.g. 25×50), areas (slabs/walls), points, stories, materials, loads, design results. Official API = Windows COM (Python `comtypes`/`.NET`), needs ETABS installed; `DatabaseTables` dump exports the whole model as tables. Verified 2026-12-26 on the Gurage G+2 `.EDB` (CAD test 002): file starts with proprietary `ETABS` magic — **binary, not SQLite**, direct parse is out | **Door 1 (preferred):** engineer-side Database Tables export (CSV/text) → DM Python parses → skeleton quantities (concrete, formwork, slab/wall) as PENDING suggestions for QS review. **Door 2 (later):** small extractor script running on the engineer's own ETABS via COM API — fits ET market reality where ETABS already sits on user machines; DM bundles no ETABS and stays licence-clean. Gurage `.EDB` is the spike candidate | Analytical model ≠ construction drawing (footings simplified/missing, no detailing, quality varies by engineer) — ETABS input is a suggestion source; QS review + BOQ oracle remain judges. COM route needs a Windows ETABS seat. Cracked installs are common in the ET market but may be unstable or API-broken — any user-side script must degrade gracefully, and DM must never depend on, bundle, or distribute cracked software | `REFERENCE` (door-1 spike pending an engineer-side table export) |
| KB-W12 | Revit API + pyRevit — long-run BIM-native door (user idea, 2026-12-26) | https://www.revitapidocs.com/ ; https://github.com/pyRevitLabs/pyRevit | Revit API (.NET) exposes the full semantic model: categories/types (walls, floors, beams, columns, slabs), levels, materials, parameters, solid geometry (volumes/faces → concrete m³, formwork m² incl. opening deductions), schedules. pyRevit (open source, GPL-3.0) hosts Python buttons in a custom Revit ribbon tab — a **“Digital Mehandis” tab inside Revit** is feasible: extract elements → send JSON to DM API → PENDING suggestions for QS review; optionally write DM item/cost parameters back onto elements | Long-run door, after DXF/DWG + ETABS doors prove the pattern: BIM-native Path A input with semantics for free, feeding the same federation/suggestion pool. No spike scheduled yet | Revit is Windows-only (fine — matches ET user machines). Classic pyRevit runs IronPython 2.7 (dependency limits; newer pyRevit adds CPython); GPL-3.0 → DM script must stay licence-separable (standalone script calling DM API; no pyRevit fork/bundle). Model quality varies; category/type→bureau-item mapping tables are required QS/rules work. DM bundles no Revit — extraction runs on the user's own install via the official API | `REFERENCE` (future door; registered only) |
| KB-W13 | Autodesk Design & Make — Fusion 360 → Revit agent workflow | https://www.autodesk.com/design-make/articles/fusion-360-revit-agent-workflow | Vendor article on agent-assisted CAD: generating/editing CAD in Fusion 360 and carrying design intent into Revit via AI agents/tooling. Shared by user 2026-12-26 (page body not captured by sandbox fetch — registered from the share + URL) | Ecosystem signal: agent tooling lowers the barrier for Ethiopian/African developers to build open-source extraction tools feeding DM's suggestion pool (see roadmap, “open community-tool ecosystem”). Workflow-pattern reference only | Vendor marketing content — no methods or claims adopted without independent verification; not a calculation or integration source | `REFERENCE` |
| KB-W14 | OpenConstructionERP (DataDrivenConstruction; fork under RandomCreatives) | https://github.com/RandomCreatives/OpenConstructionERP | Self-hosted construction ERP (Python, pip-installable): BOQ management, cost databases (55k+ items, 42 regional catalogues), 4D/5D planning, tendering, **PDF markups/punch list**, validation engine, CAD/BIM takeoff module (built on the proprietary cad2data converters, KB-W06). **AGPL-3.0** | Pattern study only: module shape, cost-DB structure, PDF-markup QS UX, validation/checklist concepts. Data-level interop (BOQ CSV/Excel exchange) conceivable later | Direct overlap with DM's BOQ/takeoff territory — competitor-adjacent reference, not a dependency. **AGPL-3.0 blocks code reuse** in DM unless DM itself goes AGPL (strategic decision, not taken). CAD takeoff inherits KB-W06 proprietary-converter licence limits | `REFERENCE` |
| KB-W15 | FreeCAD (fork of FreeCAD/FreeCAD under RandomCreatives) | https://github.com/RandomCreatives/FreeCAD | Open-source (LGPL) parametric 3D modeler on the OpenCASCADE kernel: Python API, BIM workbench with IFC support, TechDraw (2D drawings), DXF import; desktop Qt app (Windows/macOS/Linux), no browser build | Long-run candidate for an **IFC-processing worker** (headless Python: parse IFC, compute element volumes → PENDING suggestions); reference for parametric-building concepts. Does **not** solve the in-browser viewer goal (desktop app, heavy) | Huge codebase and desktop-first UX; DWG support depends on external converters (ODA); LGPL — use as external script/tool, do not link into DM. No spike scheduled; revisit only if/when an IFC door is funded | `REFERENCE` |
| KB-W16 | MLightCAD (mlightcad/mlightcad) | https://github.com/mlightcad/mlightcad | Browser CAD platform (TypeScript monorepo, npm SDKs `@mlightcad/cad-simple-viewer` / `cad-viewer` / `cad-editor` / `cad-diff-viewer`): DWG/DXF parsing, geometry and rendering **entirely in-browser** (WebGL/Three.js), pan/zoom/measure/annotate, touch UI, plugin system, `cad.*` script API, MCP server, server-side prerender option, headless exporters + CLI, self-contained single-HTML export. Core **MIT**; DXF via built-in MIT parser; DWG opt-in via `@mlightcad/libredwg-converter` (**LibreDWG WASM, GPL-3.0**, ~13 MB, vendor warns limited entity coverage/higher memory/possible OOM on very large files) or a **proprietary DWG parser** ($3,000 perpetual, $1,500/yr upgrades after year 1; company trial licence). **Spike 2026-12-27 (user machine):** official demo (mlightcad.netlify.app, Editor v0.0.1) opened `TIRINGO AR (2).dwg` and `.dxf` locally — all model-space sheets + Layout1/Layout2 rendered, hatches/block furniture drawn fully, live coordinate readout; which DWG converter the demo registers is not stated on the page | Leading **CAD 2.0 viewer candidate** (ladder rung 1 done properly, vs our rung-2 server-SVG CAD 1.0): rich rendering (HATCH/blocks/splines our stored-geometry SVG cannot show), mobile touch, measure tools. Headless/exporter path is a possible DWG front door (browser-side DWG→entities POSTed to DM is another deployment shape; no server worker). PDF→CAD-entities recovery (known-distance calibration, exploded-text OCR) is a pattern source for our PDF door; Diff Viewer = future revision-compare pattern | Bundle/perf/coverage untested on the 18k-entity Gurage DWG; entity binding to DM `DXFEntity`/suggestions needs handle-mapping work (MLightCAD parses the file itself; CAD 1.0 renders stored rows); fonts fetched from GitHub per demo warning (slow/missing text under restricted networks — DM would self-host + supply Amharic font); demo file here was architectural, structural DWG still queued. GPL DWG path is compatible with DM's own **GPL-3.0** licence; the $3k parser only matters if DM ships a closed-source edition. Package version skew/churn (probe above) — pin exact versions and budget upgrade effort; WebGL/Three renderer sets a device floor on low-end tablets | `REFERENCE` — **chosen viewer direction 2026-12-27**; minimal embed prototype built 2026-12-27 (read-only DWG viewer in Drawings page: pinned vendor example set — simple-viewer 1.9.0 + data-model 1.16.31 + libredwg-converter 3.16.31 + mtext stack + three 0.186.1; worker/wasm self-hosted under `frontend/public/mlightcad-assets/` with GPL notice; backend stores `.dwg` without server extraction, `is_dwg` flag; frontend build clean with the viewer as a lazy chunk, backend suite 72 passed). Runtime DWG test on a real browser/device pending (structural DWG + text zoom + Gurage perf) |
| KB-W17 | OpenCADStudio (HakanSeven12/OpenCADStudio) | https://github.com/HakanSeven12/OpenCADStudio | Rust CAD application (desktop + web/WASM, `wgpu` GPU rendering): 2D drafting + 3D modelling, **native DWG/DXF read-write (save targets R14–2018)**, blocks/xrefs, dimensions, hatches. Automation surface: one-shot headless conversion (`OpenCADStudio --export input.dwg output.dxf`), persistent headless server (`--serve`, JSON-lines over stdio/TCP), MCP endpoint (`--mcp`) with `audit`/`save_verified` semantic-manifest + SHA-256 checks. **GPL-3.0** | Prime **DWG-converter worker candidate**: `--export` is exactly DM's front-door shape (DWG → DXF → existing ezdxf pipeline → CAD 1.0 viewer unchanged), as a separate binary subprocess outside the Vercel Python API. `save_verified` manifest+hash pattern also fits DM conversion-QA/revision-integrity ideas | Young, very-large-scope project (STEP/IFC/ACIS ambitions); README itself warns it is under active development and to keep backups — DWG parser coverage on real Ethiopian AC1032 files is unproven until spiked. GPL-3.0 is compatible with DM's GPL-3.0; cleanest kept as a separate tool/process, not linked code. Spike commands recorded in `docs/CAD_SPIKE_2026-12-26.md` session 3 | `REFERENCE` (spike pending) |
| KB-W18 | markdown-dwg-previewer (chieund; VS Code extension by bumkom) | https://github.com/chieund/markdown-dwg-previewer | VS Code extension (GPL-3.0-or-later) viewing DWG/DXF offline: pan/zoom-to-cursor, layers with counts, model/paper space sheets, text/block search + inspector, **quantity-takeoff panel** (block counts, per-layer length/area/hatch area, CSV export; click a row → select + zoom to all matching objects), visual revision diff, SVG/PNG export, local MCP server (`dwg_overview/find_text/dimensions/quantities/measure/show/snapshot`). Pipeline: bundled **GNU LibreDWG WASM** (`@mlightcad/libredwg-web`) converts DWG→DXF in a worker, then DXF parser → SVG renderer; claims DWG AC1014–AC1032, a 45k-entity plan opening in ~2 s; CLI fallback `dwg2dxf` (libredwg-utils) or ODA converter path setting | Not a DM component (VS Code form factor) — value is **proof + patterns**: (1) browser LibreDWG DWG parsing demonstrably works on real production drawings, validating a client-side converter deployment shape; (2) Quantities-panel interaction (row → group-select in_viewer) is the clean-room UX pattern for DM CAD 1.1 suggestion-row → entity-group highlight in CadViewer; (3) MCP tool shapes are a template for a future DM AI-takeoff door. QS staff can use it standalone today to view/count DWGs without AutoCAD or Save-As-DXF | Extension code is GPL — study patterns clean-room, do not copy code (same discipline as KB-W14). LibreDWG entity-coverage limits apply (vendor-side warnings in KB-W16); SHX/Ethiopic text handling unverified (extension special-cases Vietnamese TCVN3 fonts — locale fonts are per-region work); no DXF export for DM ingestion (SVG/PNG/CSV only) | `REFERENCE` |
| KB-W19 | LibreCAD (LibreCAD/LibreCAD) + libdxfrw | https://github.com/LibreCAD/LibreCAD | Mature cross-platform 2D CAD desktop app (Qt, ex-QCAD community edition, 30+ UI languages). Reads/writes DXF natively; **DWG via companion libdxfrw requires a `DWGSUPPORT`-enabled build**. Documented headless CLI converters: `librecad dwg2dxf -V r2018 -o drawing.dxf drawing.dwg` (also dwg2svg/png/pdf, dxf2dwg; `QT_QPA_PLATFORM=offscreen` headless) | **Converter spike candidate** (most mature project of the DWG set; a ready one-command DWG→DXF front door) and a user-side Door-2 desktop tool (QS/engineer opens DWG, exports DXF for DM upload) while server-side conversion remains unbuilt | Licence care: LibreCAD is **GPL-2** — verify exact "or later" wording before any bundling/linking into DM (DM itself is GPL-3.0; GPLv2-only + GPLv3 combination is the classic incompatibility); separate-tool/subprocess use avoids the issue. Official downloads may lack DWGSUPPORT; libdxfrw DWG completeness on AC1032 files unknown. Heavy Qt binary if ever workerized | `REFERENCE` (spike pending) |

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
