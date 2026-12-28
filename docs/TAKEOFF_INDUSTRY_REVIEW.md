# Takeoff in Industry Literature — review vs the DM model

Web sources read 2026-12-28 at QS request. Purpose: check our takeoff
design (`TAKEOFF_STRUCTURE.md`, `ELEMENT_LABEL_TEMPLATES.md`,
`DRAWING_SOURCE_MAP.md`) against mainstream industry descriptions, adopt
what's missing, note where ET/BaTCoDA practice is stricter.

## Sources

| # | Source | URL | Character |
|---|---|---|---|
| S1 | Autodesk — *What Is a Quantity Takeoff in Construction?* (updated 2026-03-24) | https://www.autodesk.com/blogs/construction/quantity-takeoffs/ | Vendor explainer (Autodesk Takeoff/ProEst). Input→Output framing, manual vs digital, inclusions/exclusions |
| S2 | ProjectManager — *Quantity Takeoff in Construction: Process, Benefits and More* (2025-03-25) | https://www.projectmanager.com/blog/quantity-takeoff-construction | Process/how-to. When takeoff happens across the lifecycle; 6-step how-to |
| S3 | RIB — *Everything You Need to Know to Take Your Quantity Takeoff to the Next Level* (2025-05-06) | https://www.rib-software.com/en/blogs/quantity-take-off-methods | Vendor explainer (RIB CostX). Methods incl. BIM, challenges list, best practices |
| S4 | quantity-takeoff.com — directory + *Estimating Process* page | https://www.quantity-takeoff.com/ , https://www.quantity-takeoff.com/quantity-takeoff-process.htm | Link directory/storefront (low authority); process page describes a BIM/IFC workflow |

## Consensus (S1–S3 agree)

1. **Definition:** measure/list quantities of work & materials from
   drawings/documents; the basis for cost estimation, bidding, procurement.
2. **Order:** QTO first, BoQ after. RIB: QTO lists quantities extracted
   from drawings; the BoQ is the formal document organised into work items
   (description, unit, quantity, rate, cost) generated *after* the QTO.
   → Matches our rule: **rate link lives on the BoQ line only.**
3. **Net vs gross:** quantity takeoff = **net in place** (exact drawing
   information); material takeoff = **gross** (purchase quantities,
   incl. waste). Labour-only items (e.g. troweling) belong to QTO, not MTO.
   → Matches our discipline: takeoff net; wastage/allowance (×1.05) on the
   BOQ line, never inside takeoff quantities.
4. **Five primitives:** unit count · linear length · surface area · weight ·
   cubic volume (identical lists S1/S3). → Same five as
   `DRAWING_SOURCE_MAP.md` §2 (count/length/area/volume/weight).
5. **Methods:** manual (plans + formulas/excel) vs digital (on-screen
   measurement), BIM as the model-based subset. Digital wins on speed/
   accuracy; manual retained as experienced-QS check. → Our Steps 1–5 prove
   manually (hand-fed dims), Step 6 adds CAD-fed extraction.
6. **Divide & conquer:** split work into sections, then **assemblies**
   (S3: a wall soffits into concrete + steel + finish). → Our
   Division→Item→Element hierarchy.
7. **Input validation:** the estimator is not the designer — input data
   must be reviewed/tested before measuring (S1 input stage; S4's
   BIM-prepared-and-validated gate). → Our sheet-index/source-map stage
   before any quantity is taken.
8. **Cross-check QTO↔BoQ** before issuing (S2 step 5). → Our completeness
   checks are the stricter, mechanical form of this.

## Pitfalls (S3) mapped to our oracle-set anomalies & checks

| Industry pitfall | Live specimen | DM check |
|---|---|---|
| Rushing; scale/dimension errors; outdated drawings | Scaled/off dims (Set 4 typed grid lengths) | Written dims only, never scaled measurement (ET-04); revision flags (future) |
| Not updating for design changes | — (future) | Lifecycle re-runs — see §Gaps |
| Ignoring specifications | Cart-away breaking §02315 (Set 2); no disposal line (Sets 3–4) | Clause per line; identity checks |
| Ignoring site conditions | Soil-class double-billing on one stage (Set 3) | One soil class per stage line |
| Duplicated/missed quantities across disciplines | Orphaned SUB BBS (Sets 3–4); masonry A.3 orphan (Set 1) | Two-way completeness: labels→lines→abstract→BOQ→summary |

## Where DM is stricter or different

- **Measurement-rule layer:** none of S1–S4 discusses per-item measurement
  rules. BaTCoDA clauses (working space, 1500 mm stages, ≤0.25 m²,
  cover-in-lengths, differentiation) + visible considerations on the
  dimension paper are our differentiator; the blogs describe *capturing*
  quantities, our structure defines *what counts as* the quantity.
- **Abstracting bridge:** industry jumps QTO→BoQ; our abstract step +
  "every line maps exactly once" is justified by Set 1–4 failures.
- **Labels at the back, not on-screen measuring:** S1–S3 assume a human
  traces on screen or reads a BIM model. ET reality is 2D DWG where
  marks/callouts/schedules are the data — extraction + QS adjudication.
- **ET nuance:** S1 lists transport/loading as *excluded* from takeoff;
  under BaTCoDA §02315 disposal incl. transport-to-tip **is** a measured
  item. Measurement codes differ; DM follows BaTCoDA.

## Gaps the industry exposes (adopted as requirements candidates)

1. **Lifecycle re-takeoff (S2):** takeoff recurs — bid → execution →
   change orders/variations → final reconciliation. DM covers
   preconstruction only today. *Candidate (post-proof-ladder stage):*
   versioned takeoff lines; a design revision flags affected lines for
   re-adjudication (S3's "live-link" idea, via our per-line provenance).
   **Open QS question:** how is re-takeoff for variations practised
   currently, and how are changed lines tracked? (asked 2026-12-28)
2. **Historical benchmarking (S3):** past QTOs benchmark new estimates.
   DM seed exists: Oracle Sets 1–4 + AA-DC rates. *Adopted naming:* the
   proof ladder (`TAKEOFF_STRUCTURE.md` §6) is our benchmarking mechanism;
   office settings (covers, rounding) are its forward form.
3. **Input-validation stage formalised (S1/S4):** sheet index + label
   graph + "which sheet feeds which topic" sign-off *before* measuring —
   already our source-map discipline; S4's "recipe database" (construction
   recipes + unit-cost DB) maps to our rate build-up/COST BREAK DOWN
   concept, project-pinned (Set 3/4 contamination warning).

## Verdict

Industry literature **confirms our skeleton** (net quantities → BoQ with
rates on its lines; five primitives; section/assembly hierarchy; digital
extraction with human check) and adds two roadmap items (lifecycle
revisions, benchmarking). Our edge remains the clause-level measurement
rules made visible on the dimension paper. S4 is a directory — cited for
vocabulary/workflow shape only, not authority.
