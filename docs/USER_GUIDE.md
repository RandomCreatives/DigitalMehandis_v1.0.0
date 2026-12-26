# Digital Mehandis — User Manual

**Quantity surveying for Ethiopian construction: drawings in, priced BOQ and bar schedule out.**

Digital Mehandis supports the full QS workflow inside one project:

```
Drawings → Calibration → Take-off → Bar Schedule → Building 3D
        → BOQ Items → BOQ → Rates & Pricing → Suggestions review → Audit trail
```

The arrows at the bottom of each project page (Previous / Next and the row of dots)
follow this order, so you can simply work left-to-right through the tabs.

### The idea behind Digital Mehandis — Federated Data Design

In BIM, a *federated model* overlays separate discipline models (architectural,
structural, MEP) into one coordination view — each model stays authoritative for
its discipline; none is overwritten. Digital Mehandis applies the same idea to
cost: **separate discipline drawings each carry data, and the platform federates
them — aligning scales, extracting candidate quantities, and verifying them
through human approval — into one coordination and cost view.** The BOQ is
therefore a *view* of federated project data, not a document typed separately:
cost data isn't entered, it's federated into existence. Seven principles guide
the product: drawings are authoritative and we federate; cost is a view;
no silent quantities (provenance + confidence + approval); discipline-first data
with explicit precedence; open standards (EBCS, MoUDC, BS 8666, ASTM A615) as
the glue; every birr traceable to a source; and BIM-aligned today (2D federation),
BIM-native as model-based workflows spread. Read the full philosophy at
`/philosophy` in the app.

---

## 1. Getting started

### 1.1 Create an account and log in

1. Open the app and go to **Sign up** (or **Log in** if you already have an account).
2. Registration asks for your name, email, a password, and your role
   (Student / QS Professional / Contractor).
3. Password rules: **at least 8 characters, including at least one letter and one number.**
4. After registering you are logged in automatically. Registration does **not** need
   email verification.

> **Security note:** if you leave the dashboard idle, you will be warned before
> automatic sign-out. Save your work as you go — the app saves continuously, but
> a long idle session will end.

### 1.2 Create a project

From the dashboard (**Projects / My Work**) click **New Project** and fill in:

| Field | Required | Notes |
|---|---|---|
| Project name | ✅ | e.g. "G+3 Residential, Bole" |
| Location | ✅ | City / area, e.g. "Addis Ababa" |
| Code of practice | optional | Defaults to **EBCS** |
| Description | optional | Free text |

Click **Create Project**. The project appears in your portfolio with status
**Draft** and a live **BoQ Status**. Click a project to open its workspace —
everything below happens inside a project.

---

## 2. The project workspace at a glance

The top tab bar of a project is your workflow:

| Tab | Menu | Purpose in one line |
|---|---|---|
| **Drawings** | Drawings / Calibration | Store drawings; teach the app their scale |
| **Take-off** | — | Enter measured quantities by hand |
| **Bar Schedule** | — | Reinforcement bars (BBS) + beam detailing calculator |
| **Building 3D** | — | Rotatable schematic model of the structural frame |
| **Quantities** | BOQ / BOQ Items | Build and price the Bill of Quantities |
| **Rates** | Cost Data / Gov. Rates | Ethiopian government rates and pricing settings |
| **Suggestions** | (top right) | Review quantities detected automatically from CAD/BBS |
| **Audit** | (top right) | Record of everything that happened in the project |

The left sidebar contains **Home / Projects / My Work** (back to your project list),
**Sign Out**, and general navigation. Exports are done with the **Export** buttons
inside the BOQ and BBS tabs.

---

## 3. Drawings — upload and organise your drawings

**Purpose:** keep every drawing that quantities will be measured from, organised
by discipline.

**You provide:** your drawing files (PDF or DXF).

**Steps**

1. Open the project → **Drawings ▾ → Drawings**.
2. Choose the **Category**: Architectural, Structural, Electrical, or Sanitary.
3. Drag & drop files onto the upload area, or click to browse.
   - Supported: **PDF** and **DXF** (DXF support is Beta).
   - Maximum **100 MB per file**.
4. Uploaded files appear in the list (Filename, Category, Size, Pages, Uploaded).
   Use the view action on a row to open the drawing in your browser.

**Watch out**

- Keep your original files safe outside the app as well; quantities extracted from
  drawings are stored in the project, but the hosted upload area is not a replacement
  for your own drawing archive.
- In the hosted (cloud) version, automatic PDF *text* extraction is limited.
  DXF-based detection (see Suggestions) works from CAD geometry.

---

## 4. Calibration — tell the app the scale of each drawing

**Purpose:** measurements taken from a drawing are only useful if the app knows
the drawing's scale. Calibration converts pixels on the drawing to real metres.

**You provide:** one drawing that has a dimension you trust (e.g. a 5.00 m grid line),
plus the two points defining that dimension.

**Steps**

1. Upload at least one drawing first (Drawings tab).
2. **Drawings ▾ → Calibration → New calibration.**
3. Fill in: **Page**, a **Reference** name, **Floor** (if applicable), and the
   **Real Distance** between your two points (in metres).
4. Open the drawing, pick the two points, and note their canvas pixel coordinates.
   Enter the coordinates and the real distance.
5. The **Scale** is computed automatically. Mark the calibration **Active** when correct.

**Tips**

- Calibrate once per drawing sheet/scale. A 1:100 architectural plan and a 1:50
  detail need separate calibrations.
- Inactive calibrations are ignored by measuring tools — double-check the status
  if quantities look wrong.

---

## 5. Take-off — enter measured quantities

**Purpose:** the manual measurement sheet. This is where quantities you (or your
team) measured from drawings become structured project data.

**You provide:** for each work item — description, unit, quantity, and optionally
an item code and technical notes.

**Steps**

1. Open **Take-off**.
2. Choose the section: **Substructure** or **Superstructure**.
3. Add rows: **Description** (e.g. "C-25 concrete"), **Item Code**, **Unit**
   (m³, m², m, Nr, kg…), **Quantity**, and **Notes / Technical Spec** if needed.
4. Quantities can be edited inline; delete rows with the actions button.
5. The sheet shows a **Progressive Total** and the **Total Estimated Cost (ETB)**,
   calculated live from linked BOQ rates as you type ("LIVE CALCULATION").

**How it connects:** take-off items can be **linked as quantity sources** to BOQ
items (see §8). When rates are configured, the take-off total updates automatically,
and a WBS distribution of Substructure vs Superstructure is shown.

---

## 6. Bar Schedule (BBS) — reinforcement steel

**Purpose:** compute cutting lengths, lap lengths and steel weights for every bar,
and produce a cutting list for the supplier.

### 6.1 Manual bars

**You provide** per bar: **Member Name** (e.g. "Footing F1"), **Diameter (mm)**,
**Shape**, **Quantity**, **Clear Length**, **Hook Length**, **Cover (mm)**, and
**Standard** (EBCS 3 or BS 8666).

**Steps**

1. Open **Bar Schedule**, pick the section (**Substructure / Superstructure**).
2. Fill in a bar row. The **live preview** immediately shows **Cutting Length**,
   **Weight / unit** and **Lap Length** before you save.
3. Click **Add Bar**. Bars collect into the schedule table
   (Mark, Member, Shape, Ø mm, Clear, Cut, Wt/unit, Total Wt, Lap mm).
4. Export the **Cutting List** (grouped for supplier batch-cutting) or the full
   schedule to **Excel** — the export contains a BBS sheet and a Cutting List sheet.

**Calculation reference**

| Shape | Cutting-length basis |
|---|---|
| Straight | Clear length + 2 × cover |
| L-Shape | 2 × clear length − 2d + 2 × cover |
| Hook | Clear length + hook length + 2 × cover |
| U-Shape | 2 × clear length + hook length − 2d + 2 × cover |
| Spiral | 2 × clear length − 4d |

Lap length: **50d** for EBCS 3 tension bars, **40d** for BS 8666.

### 6.2 Beam Detailing calculator

**Purpose:** quickly detail a beam's longitudinal bars and links and get a
preliminary steel weight, then send the result into the BBS and for review.

**You provide:** **Beam Mark**, **Clear Span (m)**, **Width b (mm)**, **Depth h (mm)**,
**Cover (mm)**, the **Bottom Bars** and **Top Bars** (diameter Ø and quantity each),
and **Links Ø / Spacing**.

**Steps**

1. In **Bar Schedule**, open **Beam Detailing — Structural**.
2. Enter the beam data above. The preview table shows per role:
   Ø, Qty, Shape, Cut length, Weight/unit, Total weight, and Lap — plus the
   **Total preliminary weight**.
3. **Save** → the beam's bars are created in the BBS.
4. **Sync** → the beam quantities are sent to **Suggestions** as pending
   STRUCTURAL items for review/approval (see §10).

**Worked example (defaults):** 4.0 m span, 250 × 500 mm, cover 40 mm, 4Ø16 + 2Ø12
longitudinal bars, Ø8 links @ 200 mm → bottom steel 25.752 kg + top steel 7.246 kg
+ links 9.820 kg = **42.818 kg total**.

> ⚠️ **Engineering disclaimer:** beam detailing output is *preliminary detailing*,
> not structural verification. Laps, anchorage, curtailment and shear behaviour
> must be checked against EBCS and a responsible engineer before construction.

---

## 7. Building 3D — schematic structural model

**Purpose:** a fast visual coordination check of the frame — columns, beams and
slabs in 3D — while you plan quantities. It is a thinking aid, not a quantity source.

**You provide:** building grid inputs — number of bays in each direction, storeys
(floors), typical span and storey height.

**Steps**

1. Open **Building 3D**.
2. Adjust **Building Inputs** (bays, storeys, dimensions).
3. Use **Show elements** toggles (Columns / Beams / Slab panels) and the **View**
   controls to orbit the model.
4. Read the generated counts/lengths (with defaults 3 × 2 bays, 3 floors, 4 × 4 m
   bays, 3.2 m storeys: 36 columns, 51 beams / 204 m of beam, 18 slabs / 288 m²).

> The 3D model is **preview-only** — it does not write quantities. The Bar Schedule
> and Take-off remain the authoritative quantities. Think of Building 3D as
> "see the building", and BBS/Take-off as "measure the building".

---

## 8. Quantities — BOQ Items and BOQ

### 8.1 BOQ Items (BoQ Builder)

**Purpose:** the editable bill items that carry quantity + rate + waste, and the
place where quantity *sources* (take-off rows, drawing quantities, BBS results)
are attached to priced items.

**You provide** per item: **Item No**, **Section**, **Trade**, **Description**,
**Unit**, **Quantity**, **Rate (ETB)**, **Waste Factor (%)**, **Notes**.

**Steps**

1. **Quantities ▾ → BOQ Items → New BOQ Item** and fill in the fields above.
2. Open an item's **sources** and link one or more quantity sources
   ("No sources linked yet" until you do). Each source contributes
   Quantity × Rate = Amount, respecting the item's waste factor.
3. Edit quantities/rates inline in the items table.

### 8.2 BOQ (Summary of Quantities)

**Purpose:** the priced, printable Bill of Quantities generated from your
take-off items and configured rates.

**You provide:** take-off items (§5) and rates (§9) — the page reminds you if
either is missing.

**Steps**

1. **Quantities ▾ → BOQ**. Choose scope: Combined / Substructure / Superstructure.
2. Click **Generate BOQ**. The system prices your items
   (**Amount = Quantity × Rate**) into the Detailed Bill of Quantities table
   (Item, Description, Unit, Quantity, Rate ETB, Amount ETB) with subtotals.
3. Use **item selection** to include/exclude lines, **Clear** to reset, and
   **Move to Superstructure** to re-section a line.
4. **Export** the BOQ to Excel from this tab.

> Items without a matching rate are priced at zero/skipped — fix them via
> Rates (§9) or give the BOQ item its own rate in BOQ Items.

---

## 9. Rates — government rates, cost data and pricing

**Purpose:** Ethiopian unit rates (ETB) so quantities become money.

### 9.1 Gov. Rates (reference library)

- **Rates ▾ → Gov. Rates**: browse **MoWUD** (Ministry of Works & Urban Development)
  government rates by **Year**, **Quarter**, and **Section**
  (Item No, Description, Unit, Direct Cost ETB).
- The library covers excavation & earthworks, C-20/C-25/C-30 concrete,
  reinforcement steel (all diameters), hollow-block walls, formwork, plastering,
  painting, tiling, roofing (EGA sheets, timber trusses), doors & windows, etc.

### 9.2 Cost Data

- **Rates ▾ → Cost Data**: the direct-cost table your project is currently using
  (Item No, Description, Unit, Direct Cost ETB), from the selected rate source.

### 9.3 Pricing Settings & Rate Matching

Reached from the Rates workflow:

1. **Pricing Settings**: choose the **Government Rate Source**, your
   **Contractor Grade & defaults**, **Markup Percentages**, and **Pricing Mode**.
   A live example shows **Direct Cost → Final Rate** so you can see the effect
   of markups before applying them.
2. **Rate Matching**: auto-match take-off elements to library rates.
   Review each match (**Matched Rate**, **Confidence**, Direct/Final Rate, Status)
   and accept the correct ones.

> Rates are a starting point based on EBCS-era MoWUD rates and market surveys.
> Always confirm against the current published rates and your project-specific
> market prices before tendering.

---

## 10. Suggestions — review automatically detected quantities

**Purpose:** nothing detected from CAD drawings (DXF) or synced from Beam
Detailing enters your quantities silently — it waits here for your approval.

**How items arrive**

- Upload a **DXF** drawing → detected elements/quantities appear as suggestions.
- Use **Beam Detailing → Sync** (§6.2) → structural suggestions are created.

**Steps**

1. Open **Suggestions** (top right). Click **Refresh** to load pending items.
2. Review each row: **Element / Task**, **Source**, **Raw Qty**, **Final Qty**,
   **Confidence** (green > 80% · amber > 50% · red ≤ 50%).
3. Correct **Final Qty** where the raw detection is off.
4. **Approve** or **Reject** per item, or tick several rows and use
   **Approve Selected** for bulk approval.
5. Approved quantities become available as sources for BOQ Items (§8.1).

**Rule of thumb:** trust-but-verify — high confidence still deserves a glance
at the drawing. Red-confidence items should always be checked by hand.

---

## 11. Audit — the project's paper trail

**Purpose:** traceability. Every significant action in the project (saves,
syncs, approvals, exports…) is recorded here with who did it and when.

Open **Audit** (top right) whenever you need to answer "who changed this
quantity, and when?" — for example after approving beam suggestions.

---

## 12. Exporting

| Output | From | Format |
|---|---|---|
| Bill of Quantities | Quantities → BOQ | **Excel (.xlsx)** |
| Bar Bending Schedule + Cutting List | Bar Schedule | **Excel (.xlsx)**, two sheets |

> **Hosted-version note:** Excel export is fully supported. PDF generation is not
> currently available in the hosted cloud version — use Excel export and print
> from there if you need paper copies.

---

## 13. End-to-end mini example

1. **Create project** "Test — Addis Ababa" (§1.2).
2. **Drawings**: upload the structural PDF/DXF; set its category to Structural (§3).
3. **Calibration**: calibrate the grid dimension "5.00 m" (§4).
4. **Take-off**: add two lines — "Excavation m³ = 120" (Substructure) and
   "Hollow block wall m² = 85" (Superstructure) (§5).
5. **Bar Schedule → Beam Detailing**: accept the defaults (4.0 m, 250 × 500,
   4Ø16 + 2Ø12, Ø8 @ 200) → preview **42.818 kg** → **Save** → BBS bars created →
   **Sync** (§6.2).
6. **Suggestions**: approve the 3 STRUCTURAL suggestions from the beam (§10).
7. **Building 3D**: sanity-check the frame visually (§7).
8. **Rates**: pick the current MoWUD source; set contractor grade + markups (§9);
   auto-match rates.
9. **BOQ Items / BOQ**: link sources, **Generate BOQ**, check subtotals (§8).
10. **Export** the BOQ and BBS to Excel (§12). Check **Audit** for the trail (§11).

---

## 14. Glossary

| Term | Meaning |
|---|---|
| QS | Quantity Surveying — measuring and pricing construction work |
| BOQ | Bill of Quantities — the priced list of work items |
| BBS | Bar Bending Schedule — reinforcement bar cutting/weight schedule |
| Take-off | Measuring quantities from drawings |
| Direct Cost | Rate before contractor markups (labour, plant, materials base) |
| Markup | Percentage added (overheads, profit, tax handling) to reach final rate |
| Cover | Concrete thickness protecting reinforcement |
| Lap length | Length bars overlap to transfer force (50d EBCS / 40d BS 8666) |
| WBS | Work Breakdown Structure — here: Substructure vs Superstructure split |
| MoWUD | Ministry of Works & Urban Development (government rate source) |
| EBCS / BS 8666 | Ethiopian Building Code Standard / British Standard for reinforcement |
| DXF | Drawing Exchange Format (CAD file) |
| ETB | Ethiopian Birr |

---

## 15. Limitations & good practice

- **Preliminary calculations:** beam detailing and Building 3D are coordination /
  preliminary tools, not design verification. A responsible engineer must check
  structural design against EBCS.
- **Rates are reference data:** confirm against current MoWUD publications and
  live market prices before tender.
- **Keep originals:** keep your source drawings in your own archive; store
  *results* (quantities, approvals, exports) in Digital Mehandis.
- **Review suggestions:** automatic detections are proposals, not facts.
  Confidence colours tell you how much care each one needs.
- **Work section by section:** keep Substructure and Superstructure clean —
  the BOQ, exports and costs all follow that split.

---

*Digital Mehandis — Quantity Surveying & Cost Management for Ethiopian construction.*
