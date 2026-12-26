import {
  Layers,
  FileText,
  BarChart3,
  ClipboardList,
  Database,
  type LucideIcon,
} from "lucide-react";

/* ------------------------------------------------------------------ */
/* Feature pages (Product menu)                                        */
/* ------------------------------------------------------------------ */

export interface FeaturePage {
  slug: string;
  title: string;
  menuLabel: string;
  icon: LucideIcon;
  tagline: string;
  problem: string;
  appTab: string;
  steps: { title: string; desc: string }[];
  benefits: string[];
  mock: { tab: string; columns: string[]; rows: string[][]; footnote: string };
  related: string[];
}

export const FEATURES: FeaturePage[] = [
  {
    slug: "federated-data-design",
    title: "Federated Data Design",
    menuLabel: "Federated Data Design",
    icon: Layers,
    tagline:
      "Drawings, quantities, steel and rates — unified into one trusted source of truth for your project.",
    problem:
      "On most projects the same quantity lives in five places: a CAD file, a spreadsheet take-off, a BBS workbook, a rate library and someone's memory. When one changes, the others silently go stale — and the BOQ stops matching the drawings. Federated Data Design connects every source into a single project model, so a quantity measured once flows everywhere it is needed, with a clear record of where it came from.",
    appTab: "Every tab: Drawings · Take-off · Bar Schedule · Suggestions · Audit",
    steps: [
      {
        title: "Bring every source into the project",
        desc: "Upload drawings, enter manual take-off, detail beams in the Bar Schedule and load MoWUD government rates — all attached to the same project.",
      },
      {
        title: "Detected quantities wait for approval",
        desc: "Quantities detected from CAD drawings and beams synced from the BBS arrive as Suggestions with a confidence score. Nothing enters your BOQ unchecked.",
      },
      {
        title: "Approve once, use everywhere",
        desc: "Approved quantities become sources for BOQ items, feed the priced BOQ and cost totals, and stay traceable back to their origin.",
      },
      {
        title: "Everything is auditable",
        desc: "The Audit tab records who saved, synced or approved what — and when — so any figure in the BOQ can be traced to its source.",
      },
    ],
    benefits: [
      "One project model instead of disconnected spreadsheets",
      "Human approval for every automatically detected quantity",
      "Full traceability from BOQ line back to drawing or take-off",
      "Substructure / Superstructure sections stay consistent across all outputs",
    ],
    mock: {
      tab: "Suggestions — Auto-Extracted Suggestions",
      columns: ["Element / Task", "Source", "Raw Qty", "Final Qty", "Confidence"],
      rows: [
        ["Beam B1 — bottom steel", "BBS · Beam Detailing", "25.75 kg", "25.75 kg", "92%"],
        ["Beam B1 — links Ø8 @200", "BBS · Beam Detailing", "9.82 kg", "9.82 kg", "88%"],
        ["LH-01 lintel detected", "DXF · Structural.dxf", "4 Nr", "4 Nr", "64%"],
      ],
      footnote: "Review and approve quantities detected from CAD drawings and synced beams.",
    },
    related: ["quantity-take-off", "boq-generation", "pdf-drawing-upload"],
  },
  {
    slug: "boq-generation",
    title: "BOQ Generation",
    menuLabel: "BOQ Generation",
    icon: FileText,
    tagline:
      "From measured quantities to a priced, MoUDC-format Bill of Quantities — in minutes, not days.",
    problem:
      "Producing a BOQ by hand means re-typing quantities, hunting rates through PDFs, and re-checking arithmetic. Digital Mehandis generates the bill directly from your take-off items and configured Ethiopian government rates: quantity × rate, section subtotals, and a clean export your consultant or contractor can price against.",
    appTab: "Quantities ▸ BOQ",
    steps: [
      {
        title: "Measure once in Take-off",
        desc: "Enter quantities (substructure and superstructure) in the take-off sheet, or approve detected suggestions.",
      },
      {
        title: "Configure rates and pricing",
        desc: "Pick the MoWUD rate source, contractor grade and markup percentages in Pricing Settings — watch Direct Cost become Final Rate live.",
      },
      {
        title: "Generate the BOQ",
        desc: "One click prices every item into the Detailed Bill of Quantities with section subtotals. Include or exclude lines, or move them between sections.",
      },
      {
        title: "Export and issue",
        desc: "Export the BOQ to Excel in MoUDC format, ready for tendering, valuation or client reporting.",
      },
    ],
    benefits: [
      "No re-typing: quantities flow straight from take-off to bill",
      "MoUDC-format output in Ethiopian Birr (ETB)",
      "Transparent pricing: direct cost, markups and final rate per item",
      "Item selection and section moves without breaking totals",
    ],
    mock: {
      tab: "Quantities ▸ BOQ — Detailed Bill of Quantities",
      columns: ["Item", "Description", "Unit", "Quantity", "Rate (ETB)", "Amount (ETB)"],
      rows: [
        ["01.02", "Bulk excavation, ordinary soil", "m³", "840.50", "120.00", "100,860"],
        ["02.02", "Grade C-25 concrete, foundation", "m³", "320.00", "14,200.00", "4,544,000"],
        ["03.04", "Rebar Ø16 mm, high yield", "kg", "5,820.00", "80.00", "465,600"],
      ],
      footnote: "Total carried to summary — ETB 5,110,460 (illustrative figures).",
    },
    related: ["quantity-take-off", "bar-bending-schedule", "federated-data-design"],
  },
  {
    slug: "bar-bending-schedule",
    title: "Bar Bending Schedule",
    menuLabel: "Bar Bending Schedule",
    icon: BarChart3,
    tagline:
      "Reinforcement cutting lengths, laps and weights — calculated live, exported ready for the steel supplier.",
    problem:
      "BBS errors are expensive: bars cut short, tonnes of steel over-ordered, lap allowances forgotten. The Bar Schedule computes every bar as you type it — cutting length, weight per bar and lap length to EBCS 3 or BS 8666 — and produces a cutting list your supplier can work from directly.",
    appTab: "Bar Schedule",
    steps: [
      {
        title: "Enter each bar",
        desc: "Member name, diameter, shape (straight, L, hook, U, spiral), quantity, clear length, hook length, cover and standard.",
      },
      {
        title: "Watch the live preview",
        desc: "Cutting length, weight per unit and lap length update instantly — before anything is saved.",
      },
      {
        title: "Detail beams in seconds",
        desc: "The Beam Detailing calculator takes span, section size, cover, bottom/top bars and links, then returns the total preliminary steel weight. Save creates BBS bars; Sync sends them for review.",
      },
      {
        title: "Export the cutting list",
        desc: "One Excel export with the full schedule plus a supplier-ready cutting list, grouped by mark and diameter.",
      },
    ],
    benefits: [
      "Live cutting length, weight and lap (50d EBCS · 40d BS 8666) per bar",
      "Beam detailing calculator with worked totals — e.g. 42.818 kg for the default 4 m beam",
      "Supplier-ready cutting list export",
      "Every saved bar traceable in the project audit trail",
    ],
    mock: {
      tab: "Bar Schedule — Beam Detailing · Structural",
      columns: ["Role", "Ø mm", "Qty", "Shape", "Cut (m)", "Wt/unit (kg)", "Total (kg)"],
      rows: [
        ["Bottom bars", "16", "4", "Straight + laps", "4.28", "6.44", "25.75"],
        ["Top bars", "12", "2", "Straight + laps", "4.28", "3.62", "7.25"],
        ["Links Ø8 @200", "8", "20", "Stirrup", "1.24", "0.49", "9.82"],
      ],
      footnote: "Total preliminary weight: 42.818 kg (4.0 m span, 250 × 500 mm, cover 40 mm).",
    },
    related: ["boq-generation", "quantity-take-off", "federated-data-design"],
  },
  {
    slug: "pdf-drawing-upload",
    title: "PDF & DXF Drawing Upload",
    menuLabel: "PDF Drawing Upload",
    icon: FileText,
    tagline:
      "Keep every drawing in the project — organised by discipline, measured from CAD with confidence scoring.",
    problem:
      "Drawings live across drives, inboxes and USB sticks, detached from the quantities measured from them. Digital Mehandis keeps each drawing inside its project by discipline, calibrates its scale, and — for CAD (DXF) files — detects elements and proposes quantities with a confidence score for your review.",
    appTab: "Drawings ▸ Drawings · Calibration",
    steps: [
      {
        title: "Upload by discipline",
        desc: "Drag and drop PDF or DXF files (up to 100 MB each) under Architectural, Structural, Electrical or Sanitary.",
      },
      {
        title: "Calibrate the scale",
        desc: "Enter one known real distance between two points on the drawing; the app computes the scale factor automatically.",
      },
      {
        title: "Detect from CAD",
        desc: "DXF geometry is analysed into quantity suggestions with confidence ratings — clear winners to approve fast, doubtful ones to check by hand.",
      },
      {
        title: "Measure with confidence",
        desc: "Approved detections become quantity sources for your BOQ, traceable to the drawing they came from.",
      },
    ],
    benefits: [
      "Drawings and quantities in one place, organised by discipline",
      "Per-sheet scale calibration for trustworthy measuring",
      "CAD detection with transparent confidence scores",
      "Nothing auto-enters the BOQ without your approval",
    ],
    mock: {
      tab: "Drawings — Structural.dxf uploaded",
      columns: ["Filename", "Category", "Size", "Pages", "Uploaded"],
      rows: [
        ["Structural-Floor1.dxf", "STRUCTURAL", "2.4 MB", "—", "Today"],
        ["Architectural-Plans.pdf", "ARCHITECTURAL", "8.1 MB", "12", "Today"],
        ["Electrical-Layout.pdf", "ELECTRICAL", "3.7 MB", "4", "Yesterday"],
      ],
      footnote: "PDF and DXF supported · max 100 MB per file.",
    },
    related: ["federated-data-design", "quantity-take-off", "boq-generation"],
  },
  {
    slug: "quantity-take-off",
    title: "Quantity Take-off",
    menuLabel: "Quantity Take-off",
    icon: ClipboardList,
    tagline:
      "The measurement sheet that prices itself — quantities in, live ETB totals out.",
    problem:
      "Take-off is where QS work begins, yet the classic workflow re-types every quantity into pricing sheets, with totals that drift out of date. Digital Mehandis' take-off sheet is the single measurement record: enter an item once and its cost contribution updates live through linked BOQ rates.",
    appTab: "Take-off",
    steps: [
      {
        title: "Add measured items",
        desc: "Description, item code, unit (m³, m², m, Nr, kg) and quantity — split between Substructure and Superstructure.",
      },
      {
        title: "Add technical notes",
        desc: "Attach specs and remarks per line so the next person (or auditor) knows exactly what was measured.",
      },
      {
        title: "See live totals",
        desc: "Progressive total and total estimated cost in ETB calculate from linked rates as you work, with a WBS sub/superstructure split.",
      },
      {
        title: "Feed the BOQ",
        desc: "Link take-off lines as quantity sources to BOQ items, or generate the priced BOQ directly.",
      },
    ],
    benefits: [
      "Single measurement record — no spreadsheet re-typing",
      "Live ETB totals driven by your configured rates",
      "Clean substructure / superstructure organisation",
      "Inline editing with instant recalculation",
    ],
    mock: {
      tab: "Take-off — Manual Take-off Sheet · LIVE CALCULATION",
      columns: ["Description", "Item Code", "Unit", "Quantity"],
      rows: [
        ["C-25 concrete — footings", "03.02", "m³", "48.60"],
        ["Hollow block wall 200 mm", "05.11", "m²", "212.00"],
        ["Formwork — slabs", "06.04", "m²", "96.50"],
      ],
      footnote: "Substructure 65% · Superstructure 35% — progressive totals update live.",
    },
    related: ["boq-generation", "federated-data-design", "bar-bending-schedule"],
  },
];

export const featureBySlug = (slug: string) =>
  FEATURES.find((f) => f.slug === slug);

/* ------------------------------------------------------------------ */
/* Glossary (Resources ▸ Glossary)                                     */
/* ------------------------------------------------------------------ */

export const GLOSSARY: { term: string; definition: string }[] = [
  { term: "ASTM A615", definition: "International standard specification for deformed steel reinforcing bars, referenced for material grades in Ethiopian practice." },
  { term: "Audit Trail", definition: "A chronological record of actions in a project — who saved, synced, approved or exported what, and when." },
  { term: "Bar Bending Schedule (BBS)", definition: "A schedule listing every reinforcing bar by mark, diameter, shape, cutting length and weight — used to order and cut steel." },
  { term: "Bill of Quantities (BOQ)", definition: "The priced list of all measured work items in a project: description, unit, quantity, rate and amount." },
  { term: "BS 8666", definition: "British Standard governing scheduling, dimensioning and bending of reinforcement. Lap allowance commonly 40d." },
  { term: "Calibration", definition: "Assigning a real-world scale to a drawing by entering one known distance between two points; the app computes the scale factor." },
  { term: "Confidence Score", definition: "A percentage attached to automatically detected quantities (from CAD or sync). Green > 80%, amber > 50%, red ≤ 50%." },
  { term: "Contractor Grade", definition: "A pricing profile that applies suggested default markups appropriate to the contractor's grade/class." },
  { term: "Cover", definition: "The thickness of concrete between the surface and the nearest reinforcing bar; protects steel from fire and corrosion." },
  { term: "Cutting Length", definition: "The total length of bar to cut for one piece, including bends, hooks and allowances." },
  { term: "Direct Cost", definition: "The base rate for an item before contractor markups are applied (labour, materials and plant at source)." },
  { term: "DXF", definition: "Drawing Exchange Format — a CAD file format whose geometry the app can analyse for quantity suggestions." },
  { term: "EBCS", definition: "Ethiopian Building Code Standard — the national code framework for building design and construction in Ethiopia." },
  { term: "EBCS 3", definition: "The Ethiopian code covering structural steel/concrete provisions used for reinforcement detailing; tension lap allowance commonly 50d." },
  { term: "ETB", definition: "Ethiopian Birr, the local currency used for all rates and amounts in Digital Mehandis." },
  { term: "Final Rate", definition: "The rate after applying markup percentages to the direct cost — the figure used in the BOQ." },
  { term: "Lap Length", definition: "The overlap length between two bars so force transfers through the concrete. Expressed as a multiple of bar diameter (e.g. 50d)." },
  { term: "Markup", definition: "A percentage added to direct costs for overheads, profit and other allowances to reach the final rate." },
  { term: "MoWUD", definition: "Ministry of Works & Urban Development — publisher of the Ethiopian government (MoUDC) schedule of rates used as a rate source." },
  { term: "Quantity Suggestion", definition: "A quantity proposed automatically (from a DXF drawing or synced beam) that waits in the Suggestions tab for human approval before use." },
  { term: "Quantity Take-off", definition: "The process of measuring quantities of work from drawings, recorded item by item (description, unit, quantity)." },
  { term: "Quantity Surveying (QS)", definition: "The profession of measuring, costing and managing construction work — estimating costs, producing BOQs and valuing work." },
  { term: "Rate Matching", definition: "Automatically pairing take-off elements with library rates, presented with a confidence score for review." },
  { term: "Substructure / Superstructure", definition: "The two main work sections: below-ground work (foundations) and above-ground work (frame, walls, finishes)." },
  { term: "Waste Factor", definition: "A percentage allowance added to a quantity or cost to account for material waste during construction." },
  { term: "WBS", definition: "Work Breakdown Structure — here, the split of cost between substructure and superstructure sections." },
];

/* ------------------------------------------------------------------ */
/* FAQs (Resources ▸ FAQs)                                             */
/* ------------------------------------------------------------------ */

export const FAQS: { q: string; a: string }[] = [
  {
    q: "Is Digital Mehandis free?",
    a: "Yes. The Community Edition is free and open source (GNU GPL v3) — you can use the full workflow: drawings, take-off, BBS, BOQ, government rates and Excel export. An Enterprise Edition with organisation features is planned for the future.",
  },
  {
    q: "Who is Digital Mehandis for?",
    a: "Quantity surveyors, civil/structural engineers, contractors, consultants and students working on Ethiopian construction projects — from tender BOQs to site measurement and valuation support.",
  },
  {
    q: "Which standards and rates does it use?",
    a: "Quantities and detailing follow Ethiopian practice: the EBCS codes, BS 8666 / ASTM A615 for reinforcement, and MoWUD (MoUDC) government schedules of rates priced in Ethiopian Birr. Always confirm figures against the current published standards and rates for your project.",
  },
  {
    q: "What files can I upload?",
    a: "PDF and DXF drawings up to 100 MB per file, organised by discipline (Architectural, Structural, Electrical, Sanitary). DXF (CAD) geometry can be analysed into quantity suggestions with confidence scores; PDFs are stored and viewable in the project.",
  },
  {
    q: "Can I export my BOQ and BBS?",
    a: "Yes — export the BOQ to Excel in MoUDC format from the Quantities tab, and the Bar Schedule with its cutting list to Excel from the Bar Schedule tab. In the hosted cloud version, Excel is the supported export format; PDF generation is not currently available there.",
  },
  {
    q: "Does the Beam Detailing calculator replace structural design?",
    a: "No. It produces preliminary detailing and steel weights (bar diameters, quantities, links, laps) to support QS measurement. Laps, anchorage, curtailment and shear must still be checked against EBCS by a responsible engineer before construction.",
  },
  {
    q: "What do the confidence scores in Suggestions mean?",
    a: "They estimate how reliable an automatically detected quantity is. Above 80% (green) is usually safe to approve quickly; 50–80% (amber) deserves a check; below 50% (red) should always be verified against the drawing. Nothing enters your BOQ without your approval.",
  },
  {
    q: "How do I create an account, and what makes a valid password?",
    a: "Click Get Started, enter your name, email, role and a password of at least 8 characters including at least one letter and one number. You are logged in immediately after registering — no email verification step.",
  },
  {
    q: "Are the government rates up to date?",
    a: "The library is based on MoWUD schedules and market surveys. Rates are a professional starting point — confirm against the latest published MoWUD rates and current local market prices, and adjust with your contractor grade and markup settings in Pricing Settings.",
  },
];

/* ------------------------------------------------------------------ */
/* User Guide chapters (Resources ▸ User Guide)                        */
/* ------------------------------------------------------------------ */

export interface GuideChapter {
  slug: string;
  title: string;
  purpose: string;
  provide: string[];
  steps: string[];
  tip?: string;
}

export const GUIDE_CHAPTERS: GuideChapter[] = [
  {
    slug: "getting-started",
    title: "Getting started — account & projects",
    purpose: "Accounts are free, with no email verification. After registering you are logged in automatically. Everything you do happens inside a project.",
    provide: ["Name, email and role (Student / QS Professional / Contractor)", "Password: at least 8 characters with a letter and a number", "For a new project: project name and location (code of practice defaults to EBCS)"],
    steps: ["Sign up or log in from the home page.", "From the dashboard click New Project.", "Enter project name, location, and optionally code of practice and description.", "Click Create Project — it appears in your portfolio as Draft with its BoQ status."],
    tip: "Idle sessions are warned before automatic sign-out, so save as you go.",
  },
  {
    slug: "drawings",
    title: "Drawings — upload & organise",
    purpose: "Keep every drawing quantities are measured from, organised by discipline inside the project.",
    provide: ["PDF or DXF files (max 100 MB each)", "A category per file: Architectural, Structural, Electrical or Sanitary"],
    steps: ["Open the project → Drawings ▾ → Drawings.", "Choose the category, then drag & drop files or click to browse.", "Files appear in the list (filename, category, size, pages, uploaded) and can be opened in the browser."],
    tip: "Keep your originals in your own archive too — quantities live in the project database, but the upload area is not a drawing vault.",
  },
  {
    slug: "calibration",
    title: "Calibration — set each drawing's scale",
    purpose: "Measurements from a drawing are only useful at the right scale. Calibration converts pixels to real metres.",
    provide: ["An uploaded drawing", "One known real distance (e.g. a 5.00 m grid line) and its two points"],
    steps: ["Upload a drawing first (Drawings tab).", "Drawings ▾ → Calibration → add page, reference, floor and real distance.", "Open the drawing, note the canvas pixel coordinates of the two points, and enter them.", "The scale factor is computed automatically — mark the calibration Active when correct."],
    tip: "Calibrate once per sheet/scale. Inactive calibrations are ignored by measuring tools.",
  },
  {
    slug: "take-off",
    title: "Take-off — manual measurement sheet",
    purpose: "The structured record of measured quantities, with live ETB totals from linked rates.",
    provide: ["Per item: description, unit, quantity — optionally item code and technical notes", "Section per item: Substructure or Superstructure"],
    steps: ["Open Take-off and choose Substructure or Superstructure.", "Add rows (description, code, unit, quantity, notes).", "Edit quantities inline; delete rows from the actions column.", "Watch the Progressive Total and Total Estimated Cost update live; link lines to BOQ items as quantity sources."],
  },
  {
    slug: "bar-schedule",
    title: "Bar Schedule & Beam Detailing",
    purpose: "Compute cutting lengths, lap lengths and steel weights to EBCS 3 / BS 8666, then export a supplier-ready cutting list.",
    provide: ["Per bar: member name, diameter, shape, quantity, clear length, hook length, cover, standard", "For beams: mark, span, width/depth, cover, bottom/top bars, link Ø and spacing"],
    steps: ["In Bar Schedule, fill a bar row — cutting length, weight/unit and lap preview live before saving.", "Click Add Bar; bars collect into the schedule table.", "Or open Beam Detailing: enter the beam, read the total preliminary weight, Save to create BBS bars, then Sync to send them to Suggestions for approval.", "Export the schedule + cutting list to Excel."],
    tip: "Example defaults (4.0 m, 250×500, 4Ø16 + 2Ø12, Ø8 @200) total 42.818 kg. Preliminary detailing only — an engineer must verify laps, anchorage and shear to EBCS.",
  },
  {
    slug: "building-3d",
    title: "Building 3D — schematic frame preview",
    purpose: "A rotatable 3D coordination model of columns, beams and slabs to sanity-check the frame while planning quantities.",
    provide: ["Bays in each direction, number of storeys, typical span and storey height"],
    steps: ["Open Building 3D and adjust Building Inputs.", "Toggle Columns / Beams / Slab panels and orbit with the view controls.", "Read the generated counts and lengths (defaults: 3×2 bays, 3 floors → 36 columns, 51 beams, 18 slabs)."],
    tip: "Preview only — it writes no quantities. Bar Schedule and Take-off remain authoritative.",
  },
  {
    slug: "quantities",
    title: "Quantities — BOQ Items & BOQ",
    purpose: "Build priced bill items with linked quantity sources, then generate the detailed BOQ and export it.",
    provide: ["Per BOQ item: item no, section, trade, description, unit, quantity, rate (ETB), waste factor, notes", "Take-off items and configured rates for generation"],
    steps: ["Quantities ▸ BOQ Items → New BOQ Item; link quantity sources (take-off, drawings, BBS) to the item.", "Quantities ▸ BOQ → choose Combined / Substructure / Superstructure → Generate BOQ.", "Amounts = quantity × rate with section subtotals; select/exclude lines or move them between sections.", "Export the BOQ to Excel."],
    tip: "Items without a matching rate price at zero — fix them in BOQ Items or via Rates.",
  },
  {
    slug: "rates",
    title: "Rates & pricing — MoWUD library, markups, matching",
    purpose: "Ethiopian government rates in ETB, turned into final rates with your contractor grade and markups.",
    provide: ["A rate source (year/quarter MoWUD schedule)", "Contractor grade and markup percentages in Pricing Settings"],
    steps: ["Browse Gov. Rates by year, quarter and section; check your project's Cost Data table.", "In Pricing Settings choose the government source, grade and markups — watch Direct Cost → Final Rate update live.", "Use Rate Matching to auto-pair take-off elements with rates and review the confidence of each match."],
    tip: "Rates are a starting point: confirm against current MoWUD publications and live market prices before tendering.",
  },
  {
    slug: "suggestions",
    title: "Suggestions — approve detected quantities",
    purpose: "Quantities detected from CAD drawings and synced beams wait here — nothing enters the BOQ unchecked.",
    provide: ["A DXF upload (CAD detection) or a synced beam from Bar Schedule", "Your review: correct Final Qty, then approve or reject"],
    steps: ["Open Suggestions (top right) and click Refresh.", "Review Element, Source, Raw vs Final Qty and Confidence (green >80%, amber >50%, red ≤50%).", "Approve/reject per item, or tick rows and use Approve Selected.", "Approved quantities become sources for BOQ items."],
    tip: "Red-confidence items always deserve a hand check against the drawing.",
  },
  {
    slug: "audit-export",
    title: "Audit trail & exporting",
    purpose: "Every significant action is recorded; outputs leave the app as Excel workbooks.",
    provide: ["Nothing — audit records automatically", "For export: a generated BOQ and/or a completed BBS"],
    steps: ["Open Audit (top right) to see who did what, and when.", "Export the BOQ from Quantities ▸ BOQ (Excel, MoUDC format).", "Export BBS + Cutting List from Bar Schedule (Excel, two sheets)."],
    tip: "In the hosted cloud version Excel is the supported export; PDF generation is not currently available there.",
  },
];
