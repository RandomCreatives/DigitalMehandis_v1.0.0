# AI Training Strategy — Drawings & Standards (Side-Quest Notes)

*Captured 2026-12-29. Strategic reference only — not a current build item.
Parked to avoid derailing active project work; revisit when the takeoff
pipeline is stable and the reviewed-upload dataset has grown.*

## Origin

Surfaced while benchmarking DigitalMehandis against commercial takeoff /
estimating tools: **Togal.AI** and **Skoper.io**. Both operate in our exact
domain (construction takeoff/estimating from drawings) and were evaluated
as references, not as things to copy or out-build.

## What the references do

- **Togal.AI** — AI *takeoff*. One-button detection/measurement of walls,
  rooms, areas, lengths, counts across a plan set. AI Search (text/image/
  pattern), 3D viewer, revision comparison with quantity deltas, real-time
  collaboration, chat-with-plans. ~$299/mo/user; 5 years of drawing-trained
  AI; SOC 2. Output: quantities (hands off to estimating tools).
- **Skoper.io** — AI *estimating* (takeoff + pricing + scope). Reads plans
  and specs, returns a priced Excel workbook (bid schedule, takeoffs,
  Assumptions & Sources sheet) + Word scope of work. Uses a Price Book with
  market-rate fallback; **names the source sheet for every quantity**.
  ~$149–$349/mo; ~3 min/estimate; built by a Florida GC.

## Verdict

- **Do not compete on raw drawing-recognition AI.** Togal/Skoper's core
  asset is multi-year-trained vision models with proven accuracy — a
  capital-intensive race we would lose.
- **Our moat is local grounding.** Generic US/global tools do not do
  Ethiopian MoWUD standards, local rate libraries, HCB_200 walls, or local
  QS practice well. DigitalMehandis's Dev Concepts dialogue, `MOWUD_ETH`
  standard, local rate matching, and local material defaults are exactly
  that context. Compete on local standards + traceable QS workflow.
- **Skoper is the better reference** for our direction — DigitalMehandis is
  an *estimating* platform (rates + BOQ), not pure takeoff.

## Cheap, aligned ideas worth borrowing later

1. **Source-tracing as a first-class output** — Skoper's "every quantity
   names its source sheet" + Assumptions & Sources sheet. Aligns with the
   standing rule "every count must trace to the drawing." Make it visible.
2. **Revision comparison with quantity deltas** — Togal's drawing diff.
   Natural add on top of our drawing + suggestion model.
3. **Generated scope-of-work / assumptions document** from the BOQ.

Skip for now: autonomous all-trade detection, pattern search, chat-with-
plans (competitive-core, heavy).

## How to start training AI on our drawings + standards

Split the problem — they train differently:

- **Drawings → perception (vision):** "what's on the sheet." Heavy path.
- **Standards → grounding (retrieval + structured generation):** "how to
  measure/classify/price per MoWUD_ETH." The moat; not vision.

### Key asset already in hand
Every reviewed upload already produces a labeled training example:
drawing (DXF entities/layers/blocks) + Dev Concepts dialogue interpretation
+ generated suggestions + QS review/overrides (`QuantitySuggestion` already
captures `reviewed_at`, `final_quantity`, `user_override`, `source_layer`,
`source_block`, `entity_ids`, `formula_applied`) + standard used. The
product *generates* the labeled data Togal/Skoper had to build annotation
pipelines for.

### Staged path (fits a free project)
- **Stage 0 — Data foundation (cheap, no model):** instrument the pipeline
  to log (drawing + rendered image + dialogue + reviewed quantities +
  standard) as versioned training examples. Add DXF→PNG rendering (DXF→SVG
  already exists in `dxf_svg.py`).
- **Stage 1 — Classification layer, not full vision:** layer/block →
  trade-bucket mapping (`classified_as`) is already a supervised
  classification problem. Train a lightweight classifier (gradient
  boosting / small MLP) on labeled layer/block examples. Fast, explainable,
  improves the existing takeoff. First real "AI trained on our drawings."
- **Stage 2 — Vision detection, incremental:** with labeled DXF-rendered
  images + QS-confirmed classes, train a detection model (YOLO/DETR-style),
  starting narrow (one discipline, one trade). Model the data format on the
  **ConstructDrawingAI** reference (`_refs/ConstructDrawingAI/`) — CIR schema
  + architectural detection benchmarks (FloorPlanCAD). Adopt a CIR-like
  structured output so detection feeds the BOQ engine.
- **Stage 3 — Standards grounding (the moat):** build a standards knowledge
  base (MoWUD_ETH rules, local rates, local materials, local trade
  categories). Retrieval-augmented structured generation: detected element
  + geometry → retrieve applicable rule/rate → generate quantity + formula
  with source traced. Validate against reviewed history.

### Cautions
- Labeled data is the bottleneck, not model choice. Quality > volume.
- Evaluation harness before scale (measure against reviewed history).
- Consider a vision LLM for early prototypes (fast, no training), distill
  to a small model only if cost/latency demands.
- Stage 1 runs on CPU; Stage 2 needs GPU (incremental, spot instances).

## Recommended first concrete move (when ready)

**Stage 0 + Stage 1:** instrument the pipeline to capture versioned training
examples, then train a small layer/block → trade-bucket classifier.
Highest leverage, lowest risk; builds the dataset + eval harness every
later stage depends on.
