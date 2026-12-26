import {
  Layers,
  FileText,
  BarChart3,
  ClipboardList,
  Database,
  BookOpen,
  Landmark,
  Ruler,
  Lock,
  Building2,
  Route,
  GraduationCap,
  PencilRuler,
  HeartHandshake,
  Calculator,
  Box,
  ShieldCheck,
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
  { term: "5D BIM", definition: "BIM extended with cost: quantities from the federated model carry rates, so cost becomes a live view of the model (3D + schedule + cost)." },
  { term: "Common Data Environment (CDE)", definition: "A managed shared data environment for a project (ISO 19650) where information is stored, versioned and approved — the industry term closest to Digital Mehandis' federated project model." },
  { term: "Coordination View", definition: "The unified view formed by federating discipline sources. In Digital Mehandis: the priced BOQ and BBS views, where every source meets." },
  { term: "Federated Data Design", definition: "Digital Mehandis' guiding philosophy: separate discipline drawings each carry data; the platform federates them — aligns, extracts and verifies — into one coordination and cost view, instead of replacing existing authoring tools." },
  { term: "Federated Model", definition: "In BIM, the combined view formed by overlaying separate discipline models (architectural, structural, MEP) without merging them into one file. Each model stays authoritative for its discipline." },
  { term: "IFC (Industry Foundation Classes)", definition: "The open BIM standard (ISO 16739) for exchanging building models between software — the path to BIM-native federation as IFC adoption grows." },
  { term: "Provenance", definition: "The recorded origin of a quantity: which drawing, sheet, detection or take-off line it came from — and who approved it." },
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

/* ------------------------------------------------------------------ */
/* Standards pages (Product ▸ Standards)                               */
/* ------------------------------------------------------------------ */

export interface StandardPage {
  slug: string;
  menuLabel: string;
  title: string;
  icon: LucideIcon;
  tagline: string;
  overview: string;
  points: { title: string; desc: string }[];
  relatedFeatures: string[];
}

export const STANDARDS: StandardPage[] = [
  {
    slug: "ebcs-compliance",
    menuLabel: "EBCS Compliance",
    title: "EBCS Compliance",
    icon: BookOpen,
    tagline:
      "Ethiopian Building Code Standard defaults built into detailing, laps and project setup — not bolted on afterwards.",
    overview:
      "New projects default to the Ethiopian Building Code Standard (EBCS) as their code of practice. Reinforcement detailing follows EBCS conventions — tension lap allowances of 50× bar diameter, standard cover values and hook allowances — and the Beam Detailing calculator dimensions beams and links the way Ethiopian structural drawings expect. The result is schedules and quantities that read naturally to local consultants, contractors and approvers.",
    points: [
      {
        title: "EBCS lap & detailing rules",
        desc: "Bar Schedule lap lengths use 50d for EBCS 3 tension bars (40d for BS 8666), with shape-based cutting-length formulas for straight, L, hook, U and spiral bars.",
      },
      {
        title: "Code of practice per project",
        desc: "Each project records its code of practice (default EBCS) at creation, so exports and calculations stay anchored to the governing standard.",
      },
      {
        title: "Beam detailing to local practice",
        desc: "Span, section, cover, bottom/top bars and link spacing produce preliminary steel weights using familiar detailing conventions — ready for engineer review.",
      },
      {
        title: "Traceable calculations",
        desc: "Every bar, sync and approval is written to the Audit log, so a reviewer can retrace how a quantity was produced.",
      },
    ],
    relatedFeatures: ["bar-bending-schedule", "boq-generation", "quantity-take-off"],
  },
  {
    slug: "moudc-rates",
    menuLabel: "MoUDC Rates",
    title: "MoUDC Rates",
    icon: Landmark,
    tagline:
      "The Ethiopian government schedule of rates (MoWUD / MoUDC), priced in Birr and applied automatically to your BOQ.",
    overview:
      "Estimates in Ethiopia are built on the Ministry of Works & Urban Development (MoWUD) schedule of rates — known by its MoUDC format. Digital Mehandis ships with a browsable government rate library (by year, quarter and section: excavation, C-20/C-25/C-30 concrete, all rebar diameters, hollow-block walls, formwork, finishes, roofing and more). Select a source in Pricing Settings, add your contractor grade and markups, and generated BOQs price every item in ETB against that official basis.",
    points: [
      {
        title: "Official rate library",
        desc: "Browse direct costs by year, quarter and work section before you ever generate a bill — no more hunting through scanned rate PDFs.",
      },
      {
        title: "From direct cost to final rate",
        desc: "Contractor grade defaults and markup percentages convert direct costs into final BOQ rates, with a live example preview in Pricing Settings.",
      },
      {
        title: "Rate matching with confidence",
        desc: "Auto-match take-off elements to library rates and review each match's confidence before accepting.",
      },
      {
        title: "MoUDC-format BOQ export",
        desc: "Generated bills export to Excel in the Ethiopian MoUDC format that consultants and public tenders expect.",
      },
    ],
    relatedFeatures: ["boq-generation", "quantity-take-off", "federated-data-design"],
  },
  {
    slug: "astm-a615",
    menuLabel: "ASTM A615",
    title: "ASTM A615 Reinforcement",
    icon: Ruler,
    tagline:
      "Deformed steel bar standards used in Ethiopian practice — diameters, unit weights and schedules that match what suppliers sell.",
    overview:
      "Reinforcement in Ethiopia is commonly specified and supplied to ASTM A615 deformed bar standards alongside EBCS/BS detailing rules. Digital Mehandis schedules bars by the diameters Ethiopian suppliers actually stock, applies standard unit weights per metre, and computes cutting lengths and totals that match supplier quotations — so the BBS, the order and the BOQ rebar line all agree.",
    points: [
      {
        title: "Standard bar diameters & weights",
        desc: "From Ø6 to Ø32 mm, unit weights follow standard deformed-bar values, so scheduled kilograms match delivered kilograms.",
      },
      {
        title: "EBCS / BS 8666 detailing",
        desc: "Choose your scheduling standard per bar; laps compute as 50d (EBCS 3) or 40d (BS 8666) with shape-accurate cutting lengths.",
      },
      {
        title: "Supplier-ready cutting lists",
        desc: "Exports group bars by mark and diameter for batch cutting — the same document the steel yard works from.",
      },
      {
        title: "Beam steel in one pass",
        desc: "Beam Detailing totals longitudinal bars and links (e.g. 42.818 kg for the default 4 m beam) ready to sync into the schedule.",
      },
    ],
    relatedFeatures: ["bar-bending-schedule", "boq-generation", "quantity-take-off"],
  },
  {
    slug: "security-data-privacy",
    menuLabel: "Security & Data Privacy",
    title: "Security & Data Privacy",
    icon: Lock,
    tagline:
      "Hashed passwords, role-based accounts, encrypted connections and a complete audit trail on every project.",
    overview:
      "Project cost data is commercially sensitive. Digital Mehandis protects it with bcrypt-hashed passwords (raw passwords are never stored), token-based sessions, and TLS connections with full certificate verification between the app and its database. Accounts carry roles (Student, QS Professional, Contractor, Admin) and every significant action — saves, syncs, approvals, exports — is written to the project audit log, so responsibility is always clear.",
    points: [
      {
        title: "Passwords hashed, never stored raw",
        desc: "Credentials are hashed with bcrypt before storage; session tokens are issued on login and sessions expire after idle periods.",
      },
      {
        title: "Role-based accounts",
        desc: "Registration captures your professional role, and administrator privileges are granted deliberately — never self-assigned.",
      },
      {
        title: "Encrypted end to end",
        desc: "Connections use HTTPS with verified TLS certificates — the app verifies the database server's certificate chain rather than trusting blindly.",
      },
      {
        title: "Accountability by design",
        desc: "The Audit tab records who approved which quantity and when — the paper trail public and consultant work demands.",
      },
    ],
    relatedFeatures: ["federated-data-design", "boq-generation", "pdf-drawing-upload"],
  },
];

export const standardBySlug = (slug: string) =>
  STANDARDS.find((s) => s.slug === slug);

/* ------------------------------------------------------------------ */
/* Solutions pages (Solutions menu)                                    */
/* ------------------------------------------------------------------ */

export interface SolutionPage {
  slug: string;
  menuLabel: string;
  group: "Industries" | "Use Cases";
  title: string;
  icon: LucideIcon;
  tagline: string;
  challenge: string;
  helps: { title: string; desc: string }[];
  featureSlugs: string[];
}

export const SOLUTIONS: SolutionPage[] = [
  {
    slug: "building-construction",
    menuLabel: "Building Construction",
    title: "Building Construction",
    group: "Industries",
    icon: Building2,
    tagline:
      "For developers and contractors building residential, commercial and institutional buildings in Ethiopia.",
    challenge:
      "Building projects live or die on coordination between drawings, quantities and prices. When the architectural plan changes, the take-off, the rebar schedule and the BOQ must all move together — spreadsheets make that a weekly reconciliation exercise.",
    helps: [
      { title: "Measure once, price everywhere", desc: "Take-off quantities feed BOQ items directly, so a design change ripples into cost instantly instead of next week." },
      { title: "Steel without surprises", desc: "Bar Schedule and Beam Detailing produce cutting lists and weights your supplier quotes from — the same numbers in your BOQ." },
      { title: "See the frame before you pour", desc: "Building 3D gives a rotatable structural preview for coordination with architects and site teams." },
    ],
    featureSlugs: ["quantity-take-off", "bar-bending-schedule", "boq-generation"],
  },
  {
    slug: "infrastructure-roads",
    menuLabel: "Infrastructure & Roads",
    title: "Infrastructure & Roads",
    group: "Industries",
    icon: Route,
    tagline:
      "Measured quantities and priced bills for roads, drainage and civil works — in the MoUDC format tenders expect.",
    challenge:
      "Infrastructure bills are quantity-heavy: bulk excavation, concrete volumes, reinforcement tonnages. Producing them from disconnected spreadsheets invites arithmetic drift between the measurement, the pricing and the tender document.",
    helps: [
      { title: "Bulk quantities, cleanly structured", desc: "Substructure/superstructure take-off with units from m³ to kg keeps earthworks and concrete volumes organised for pricing." },
      { title: "Government-rate pricing", desc: "Price every line against the MoWUD schedule with contractor-grade markups, in ETB, ready for tender schedules." },
      { title: "Exportable tender documents", desc: "Generate the BOQ and export to Excel in MoUDC format for bidding and engineer review." },
    ],
    featureSlugs: ["quantity-take-off", "boq-generation", "federated-data-design"],
  },
  {
    slug: "public-government",
    menuLabel: "Public & Government",
    title: "Public & Government",
    group: "Industries",
    icon: Landmark,
    tagline:
      "Transparent, auditable BOQs on the official MoUDC basis — built for public procurement and supervision.",
    challenge:
      "Public projects must defend every birr. Quantities need sources, rates need an official basis, and approvals need a paper trail that survives audit — a spreadsheet edited by many hands cannot provide that.",
    helps: [
      { title: "Official MoUDC basis", desc: "Bills are priced from the MoWUD government schedule with declared contractor grade and markups." },
      { title: "Approval before inclusion", desc: "Detected quantities wait as Suggestions for human approval — nothing enters the bill silently." },
      { title: "Complete audit trail", desc: "Saves, syncs, approvals and exports are logged per project, ready for internal or external audit." },
    ],
    featureSlugs: ["boq-generation", "federated-data-design", "bar-bending-schedule"],
  },
  {
    slug: "universities-research",
    menuLabel: "Universities & Research",
    title: "Universities & Research",
    group: "Industries",
    icon: GraduationCap,
    tagline:
      "A free teaching and research platform for QS and engineering programmes across Ethiopia.",
    challenge:
      "Students learn quantity surveying from textbook examples, then meet real practice — rate schedules, lap rules, BOQ formats — with no safe environment to practise. Universities need tooling that mirrors professional workflow without licence costs.",
    helps: [
      { title: "Free for students and staff", desc: "The Community Edition is free and open source — every student can run the full workflow." },
      { title: "Learn by doing, with guardrails", desc: "Worked examples (e.g. the 42.818 kg beam), a built-in glossary and step-by-step guide teach as they go." },
      { title: "Real standards data", desc: "MoWUD rates, EBCS detailing and BS 8666 laps — the actual references graduates will use at work." },
    ],
    featureSlugs: ["quantity-take-off", "bar-bending-schedule", "boq-generation"],
  },
  {
    slug: "engineering-consultancies",
    menuLabel: "Engineering Consultancies",
    title: "Engineering Consultancies",
    group: "Industries",
    icon: PencilRuler,
    tagline:
      "Consultants' deliverables — BOQs, BBS and cost reports — produced from one traceable project model.",
    challenge:
      "Consultancies issue quantities, estimates and schedules that clients and contractors build from. Rebuilding the same numbers across take-off sheets, BBS workbooks and priced bills wastes senior time and introduces version chaos.",
    helps: [
      { title: "One model, many deliverables", desc: "Drawings, take-off, steel and rates in a single workspace generate consistent BOQ and BBS exports." },
      { title: "Reviewable automation", desc: "CAD-detected quantities arrive with confidence scores for junior-to-senior checking before approval." },
      { title: "Defensible numbers", desc: "Every figure traces back through sources and the audit log when a client queries it." },
    ],
    featureSlugs: ["federated-data-design", "boq-generation", "bar-bending-schedule"],
  },
  {
    slug: "ngos-foundations",
    menuLabel: "NGOs & Foundations",
    title: "NGOs & Foundations",
    group: "Industries",
    icon: HeartHandshake,
    tagline:
      "Cost-transparent project documentation for donor-funded construction — every birr traceable to a measured quantity.",
    challenge:
      "Donor-funded works must demonstrate value for money to boards and back-donors. That means BOQs priced on recognised rates, quantities an auditor can re-measure, and approvals that are recorded — not asserted.",
    helps: [
      { title: "Recognised rate basis", desc: "MoWUD government rates with declared markups give donors a familiar, defensible pricing basis." },
      { title: "Measured, then approved", desc: "Quantities are measured in take-off or detected and approved in Suggestions — never typed straight into a bill." },
      { title: "Reporting-ready exports", desc: "Excel BOQ and cutting-list exports slot directly into donor progress and financial reports." },
    ],
    featureSlugs: ["boq-generation", "quantity-take-off", "federated-data-design"],
  },
  {
    slug: "quantity-surveying",
    menuLabel: "Quantity Surveying",
    title: "Quantity Surveying",
    group: "Use Cases",
    icon: ClipboardList,
    tagline:
      "The complete QS workflow — measure, detail steel, price, verify and export — in one workspace.",
    challenge:
      "A QS's week spans drawing issue, measurement, steel schedules, pricing and reporting. Traditional tooling forces re-entry at every hand-off and loses the thread between measurement and money.",
    helps: [
      { title: "Measure in Take-off", desc: "Substructure and superstructure sheets with live totals keep measurement and cost in the same view." },
      { title: "Detail steel in Bar Schedule", desc: "BBS calculations and the beam calculator turn reinforcement into weights and cutting lists." },
      { title: "Price and hand over", desc: "BOQ generation against MoUDC rates, reviewed suggestions and Excel exports complete the deliverable." },
    ],
    featureSlugs: ["quantity-take-off", "bar-bending-schedule", "boq-generation"],
  },
  {
    slug: "cost-estimation-budgeting",
    menuLabel: "Cost Estimation & Budgeting",
    title: "Cost Estimation & Budgeting",
    group: "Use Cases",
    icon: Calculator,
    tagline:
      "Early estimates to tender prices — live ETB totals that move the moment a quantity or markup changes.",
    challenge:
      "Estimates go stale the moment a spreadsheet is saved. Clients ask 'what changed?' and the answer is a diff of attachments. Live-linked quantities and rates make the estimate a current view, not a snapshot.",
    helps: [
      { title: "Live take-off totals", desc: "The take-off sheet prices itself from linked rates as you measure — no separate costing copy to maintain." },
      { title: "Transparent markups", desc: "Pricing Settings show Direct Cost becoming Final Rate per item with your contractor grade applied." },
      { title: "Budget-grade BOQs", desc: "Generate sectioned BOQs (sub/superstructure) for feasibility budgets and tender pricing alike." },
    ],
    featureSlugs: ["quantity-take-off", "boq-generation", "federated-data-design"],
  },
  {
    slug: "structural-design-support",
    menuLabel: "Structural Design Support",
    title: "Structural Design Support",
    group: "Use Cases",
    icon: Box,
    tagline:
      "Preliminary beam detailing, BBS weights and a 3D frame preview that support — never replace — engineering judgement.",
    challenge:
      "Detailing reinforcement early surfaces coordination problems while they are cheap: congested beams, missing laps, steel tonnages that blow the budget. Engineers need quick preliminary numbers before full design.",
    helps: [
      { title: "Beam Detailing calculator", desc: "Span, section, cover and bar selection return preliminary weights instantly (42.818 kg worked example in the guide)." },
      { title: "Code-based BBS", desc: "EBCS 3 / BS 8666 laps and shape formulas produce schedules ready for engineer checking." },
      { title: "3D coordination preview", desc: "Building 3D visualises columns, beams and slabs to catch grid and constructability issues early." },
    ],
    featureSlugs: ["bar-bending-schedule", "federated-data-design", "quantity-take-off"],
  },
  {
    slug: "project-cost-reporting",
    menuLabel: "Project Cost Reporting",
    title: "Project Cost Reporting",
    group: "Use Cases",
    icon: BarChart3,
    tagline:
      "Sectioned BOQs, sub/superstructure splits and audit trails that turn project data into board-ready reports.",
    challenge:
      "Cost reports assembled from scattered spreadsheets disagree with each other and cannot be reconciled to source measurements when challenged by clients or auditors.",
    helps: [
      { title: "One cost truth", desc: "BOQ amounts derive from the same take-off and rates everywhere — reports reconcile by construction." },
      { title: "Section-level visibility", desc: "Subtotal by substructure/superstructure and WBS distribution show where money sits in the works." },
      { title: "Auditable exports", desc: "Excel exports plus the in-app audit log give finance teams a defensible trail from report to measurement." },
    ],
    featureSlugs: ["boq-generation", "federated-data-design", "quantity-take-off"],
  },
  {
    slug: "tender-documentation",
    menuLabel: "Tender Documentation",
    title: "Tender Documentation",
    group: "Use Cases",
    icon: FileText,
    tagline:
      "MoUDC-format BOQs and cutting lists, exported cleanly for tender issue and bidder pricing.",
    challenge:
      "Tender documents must be unambiguous: same quantities for every bidder, recognised format, no pricing baked in opaquely. Spreadsheet bills invite bidder queries and non-comparable bids.",
    helps: [
      { title: "MoUDC-format BOQ export", desc: "Generate the bill in the Ethiopian MoUDC format from measured quantities and export to Excel for issue." },
      { title: "Consistent for all bidders", desc: "One generated document set — BOQ plus BBS/cutting list — means bids price identical scope." },
      { title: "Version-traceable issue", desc: "Generation and approvals are audit-logged, so the issued set can be identified and reproduced." },
    ],
    featureSlugs: ["boq-generation", "bar-bending-schedule", "quantity-take-off"],
  },
  {
    slug: "boq-verification",
    menuLabel: "BOQ Verification",
    title: "BOQ Verification",
    group: "Use Cases",
    icon: ShieldCheck,
    tagline:
      "Verify every line back to its measurement — confidence-scored suggestions, source links and a full audit trail.",
    challenge:
      "Checking a BOQ means re-measuring in the dark: which lines came from which drawing, which rate, whose approval? Without lineage, verification is re-doing the whole job.",
    helps: [
      { title: "Confidence-scored review", desc: "Detected quantities carry confidence ratings; reviewers focus effort where detection is doubtful." },
      { title: "Sources attached to lines", desc: "BOQ items carry their quantity sources (take-off, drawings, BBS), so any amount can be traced." },
      { title: "Audit log evidence", desc: "Who approved what, and when, is recorded — verification becomes inspection, not archaeology." },
    ],
    featureSlugs: ["federated-data-design", "boq-generation", "pdf-drawing-upload"],
  },
];

export const solutionBySlug = (slug: string) =>
  SOLUTIONS.find((s) => s.slug === slug);

/* ------------------------------------------------------------------ */
/* Global navigation menus (shared by every public page header)        */
/* Items without href render as plain text until their page ships.     */
/* ------------------------------------------------------------------ */

export const NAV_PRODUCT_GROUPS = [
  {
    heading: "Features",
    items: [
      { label: "Federated Data Design", href: "/features/federated-data-design" },
      { label: "BOQ Generation", href: "/features/boq-generation" },
      { label: "Bar Bending Schedule", href: "/features/bar-bending-schedule" },
      { label: "PDF Drawing Upload", href: "/features/pdf-drawing-upload" },
      { label: "Quantity Take-off", href: "/features/quantity-take-off" },
    ],
  },
  {
    heading: "Editions",
    items: [
      { label: "Community Edition", href: "/editions#community" },
      { label: "Enterprise Edition", badge: "Coming Soon", href: "/editions#enterprise" },
    ],
  },
  {
    heading: "Standards",
    items: [
      { label: "EBCS Compliance", href: "/standards/ebcs-compliance" },
      { label: "MoUDC Rates", href: "/standards/moudc-rates" },
      { label: "ASTM A615", href: "/standards/astm-a615" },
      { label: "Security & Data Privacy", href: "/standards/security-data-privacy" },
    ],
  },
];

export const NAV_SOLUTIONS_GROUPS = [
  {
    heading: "Industries",
    items: [
      { label: "Building Construction", href: "/solutions/building-construction" },
      { label: "Infrastructure & Roads", href: "/solutions/infrastructure-roads" },
      { label: "Public & Government", href: "/solutions/public-government" },
      { label: "Universities & Research", href: "/solutions/universities-research" },
      { label: "Engineering Consultancies", href: "/solutions/engineering-consultancies" },
      { label: "NGOs & Foundations", href: "/solutions/ngos-foundations" },
    ],
  },
  {
    heading: "Use Cases",
    items: [
      { label: "Quantity Surveying", href: "/solutions/quantity-surveying" },
      { label: "Cost Estimation & Budgeting", href: "/solutions/cost-estimation-budgeting" },
      { label: "Structural Design Support", href: "/solutions/structural-design-support" },
      { label: "Project Cost Reporting", href: "/solutions/project-cost-reporting" },
      { label: "Tender Documentation", href: "/solutions/tender-documentation" },
      { label: "BOQ Verification", href: "/solutions/boq-verification" },
    ],
  },
];

export const NAV_RESOURCES_GROUPS = [
  {
    heading: "Support",
    items: [
      { label: "Documentation & Help", href: "/resources/user-guide" },
      { label: "FAQs", href: "/resources/faqs" },
      { label: "Glossary", href: "/resources/glossary" },
      { label: "Training & Consulting", href: "/contact" },
      { label: "Contact", href: "/contact" },
    ],
  },
  {
    heading: "Product Resources",
    items: [
      { label: "Roadmap" },
      { label: "Release Notes" },
      { label: "User Guide", href: "/resources/user-guide" },
    ],
  },
  {
    heading: "Company",
    items: [
      { label: "About Us", href: "/about" },
      { label: "Our Philosophy", href: "/philosophy" },
      { label: "GitHub Repository", href: "https://github.com/RandomCreatives/DigitalMehandis_v1.0.0" },
      { label: "Careers", badge: "We are hiring" },
      { label: "Newsletter" },
    ],
  },
];

