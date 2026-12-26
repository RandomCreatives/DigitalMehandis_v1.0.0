import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  Compass,
  GitMerge,
  Layers,
  ScanSearch,
  ShieldCheck,
  Coins,
  Users,
  Globe2,
} from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "Federated Data Design — Our Philosophy | Digital Mehandis",
  description:
    "The idea behind Digital Mehandis: separate discipline drawings carry the data; federation aligns them into one coordination and cost view. Drawings stay authoritative — cost is federated, not typed.",
};

const PRINCIPLES = [
  {
    icon: Layers,
    title: "Drawings are authoritative; we federate",
    desc: "Architects, engineers and QS professionals keep authoring in the tools they already use. Digital Mehandis never tries to replace them — it connects what they produce.",
  },
  {
    icon: Coins,
    title: "Cost is a view, not a document",
    desc: "In BIM this is 5D thinking: quantities from the federated model carry rates, so the BOQ is a live view of the project — change a measurement and the cost view updates.",
  },
  {
    icon: ScanSearch,
    title: "No silent quantities",
    desc: "Every quantity carries provenance — source drawing, confidence, approval. Automation proposes; professionals dispose. Nothing enters the cost view unchecked.",
  },
  {
    icon: Users,
    title: "Discipline-first data",
    desc: "Quantities belong to disciplines — Architectural, Structural, Electrical, Sanitary — with explicit precedence when they overlap, so federation never double-counts.",
  },
  {
    icon: Globe2,
    title: "Open standards as the glue",
    desc: "EBCS, MoUDC rates, BS 8666 and ASTM A615 today; IFC/openBIM as adoption grows. Shared standards are what make federation between independent sources possible at all.",
  },
  {
    icon: ShieldCheck,
    title: "Every birr traceable",
    desc: "If a figure in the BOQ cannot be traced back to a measured source and an approval, it does not belong in the cost view. The audit trail is the evidence.",
  },
  {
    icon: Compass,
    title: "Aligned to BIM, native as BIM grows",
    desc: "BIM-aligned today through 2D drawing federation — the format Ethiopian industry actually produces — and BIM-native tomorrow as model-based workflows spread.",
  },
];

const PIPELINE = [
  {
    icon: Layers,
    title: "Separate discipline drawings",
    desc: "Architectural, structural, electrical and sanitary drawings — each authoritative for its discipline, each carrying measurable data.",
  },
  {
    icon: ScanSearch,
    title: "Extraction with confidence",
    desc: "CAD detection, beam detailing and manual take-off turn drawings into candidate quantities — with provenance and confidence scores.",
  },
  {
    icon: GitMerge,
    title: "Federation & approval",
    desc: "Sources are aligned by calibration, section and trade; humans review and approve. This is the federation layer — the rules that join without merging.",
  },
  {
    icon: Coins,
    title: "Coordination & cost view",
    desc: "Federated quantities meet MoWUD rates: one priced coordination view — the BOQ and BBS — traceable back to every source drawing.",
  },
];

export default function PhilosophyPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        {/* Hero */}
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-16 md:py-20">
            <nav className="flex items-center gap-1.5 text-xs text-white/50 mb-8" aria-label="Breadcrumb">
              <Link href="/" className="hover:text-white transition-colors">Home</Link>
              <ChevronRight size={12} />
              <Link href="/about" className="hover:text-white transition-colors">Company</Link>
              <ChevronRight size={12} />
              <span className="text-white/85">Our Philosophy</span>
            </nav>
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Our Philosophy · Federated Data Design</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Drawings stay separate. Cost comes together.
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Every discipline&apos;s drawings carry the data a project is measured and priced from.
              Digital Mehandis federates those separate sources into one coordination and cost view —
              without interrupting how the industry already works.
            </p>
            <div className="flex flex-wrap gap-3 mt-9">
              <Link
                href="/auth/register"
                className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
                style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.4)" }}
              >
                Get Started Free <ArrowRight size={16} />
              </Link>
              <Link
                href="/features/federated-data-design"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-white/25 text-white/85 hover:bg-white/10 transition-colors"
              >
                See it in the product
              </Link>
            </div>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6">
          {/* The idea */}
          <section className="py-14 max-w-3xl">
            <h2 className="text-2xl font-bold mb-4">The idea</h2>
            <p className="text-slate-600 leading-relaxed text-[16px] mb-4">
              In BIM, a <strong className="text-slate-800">federated model</strong> is formed by overlaying
              separate discipline models — architectural, structural, MEP — into one coordination view,
              without merging them into a single file. Each model stays authoritative for its discipline;
              federation is alignment with rules, not replacement.
            </p>
            <p className="text-slate-600 leading-relaxed text-[16px] mb-6">
              Digital Mehandis extends that idea from geometry into <strong className="text-slate-800">cost</strong>.
              Separate drawings — today mostly 2D PDF and DXF, tomorrow BIM models — each carry measurable data.
              The platform federates them: aligning scales, extracting candidate quantities, verifying them with
              human approval, and pricing the result. The BOQ stops being a separate document someone types,
              and becomes what it should be — a <em>view</em> of the federated project data.
            </p>
            <blockquote className="border-l-4 border-[#eb6905] bg-white rounded-r-2xl border border-slate-200 px-6 py-5 shadow-sm">
              <p className="text-lg font-semibold leading-relaxed">
                &ldquo;Cost data isn&apos;t entered — it&apos;s federated into existence.&rdquo;
              </p>
              <cite className="block mt-2 text-sm text-slate-500 not-italic">— The Digital Mehandis thesis</cite>
            </blockquote>
          </section>

          {/* Pipeline */}
          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-8">How federation flows</h2>
            <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
              {PIPELINE.map((p, i) => (
                <div key={p.title} className="relative bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
                  <div
                    className="w-11 h-11 rounded-xl flex items-center justify-center mb-4"
                    style={{ background: "rgba(235,105,5,0.12)" }}
                  >
                    <p.icon size={20} style={{ color: "#eb6905" }} />
                  </div>
                  <h3 className="font-bold text-[15px] mb-2">{p.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{p.desc}</p>
                  {i < PIPELINE.length - 1 && (
                    <ArrowRight
                      size={18}
                      className="hidden lg:block absolute top-1/2 -right-[15px] -translate-y-1/2 z-10 text-[#eb6905]"
                    />
                  )}
                </div>
              ))}
            </div>
          </section>

          {/* Principles */}
          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-3">Seven principles</h2>
            <p className="text-slate-600 leading-relaxed text-[16px] max-w-3xl mb-8">
              Every feature, screen and export in Digital Mehandis is judged against these.
              If a capability doesn&apos;t strengthen the federation, it waits.
            </p>
            <div className="grid gap-5 md:grid-cols-2">
              {PRINCIPLES.map((p, i) => (
                <div key={p.title} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex gap-4">
                  <div
                    className="w-11 h-11 rounded-xl flex items-center justify-center shrink-0"
                    style={{ background: "rgba(235,105,5,0.12)" }}
                  >
                    <p.icon size={20} style={{ color: "#eb6905" }} />
                  </div>
                  <div>
                    <h3 className="font-bold text-[15px] mb-1.5">
                      <span className="text-[#eb6905] mr-1.5">{i + 1}.</span>{p.title}
                    </h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{p.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Today / heading */}
          <section className="pb-14 grid gap-5 md:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
              <h3 className="font-bold text-lg mb-4">Where we are today</h3>
              <ul className="space-y-3">
                {[
                  "Discipline-organised drawing upload (Architectural → Sanitary)",
                  "Scale calibration — aligning each drawing to real metres",
                  "CAD detection and beam sync arriving as confidence-scored Suggestions",
                  "Human approval, source-linked BOQ items, MoWUD pricing",
                  "BOQ & BBS as coordination views, with a full audit trail",
                ].map((t) => (
                  <li key={t} className="flex items-start gap-2.5 text-[15px] text-slate-700 leading-relaxed">
                    <CheckCircle2 size={18} className="shrink-0 mt-0.5" style={{ color: "#eb6905" }} /> {t}
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-2xl border border-slate-700 p-7 shadow-sm" style={{ background: "linear-gradient(135deg,#0a1628,#13253f)" }}>
              <h3 className="font-bold text-lg mb-4 text-white">Where federation goes next</h3>
              <ul className="space-y-3">
                {[
                  "Element-level quantities with level, grid and material attributes",
                  "Automatic identity matching across discipline drawings",
                  "Explicit precedence rules so overlaps never double-count",
                  "Revision propagation — drawing changes flag affected quantities",
                  "IFC/BIM ingestion alongside DXF, toward live 5D cost views",
                ].map((t) => (
                  <li key={t} className="flex items-start gap-2.5 text-[15px] text-white/80 leading-relaxed">
                    <CheckCircle2 size={18} className="shrink-0 mt-0.5 text-amber-400" /> {t}
                  </li>
                ))}
              </ul>
            </div>
          </section>

          {/* Honest note */}
          <section className="pb-16 max-w-3xl">
            <div className="rounded-2xl bg-amber-50 border border-amber-200 px-6 py-5">
              <p className="text-sm text-amber-900 leading-relaxed">
                <strong>An honest note on BIM:</strong> Digital Mehandis is BIM-aligned today and becomes
                BIM-native as model-based workflows spread in Ethiopia. It does not replace structural design
                or authoring tools — preliminary detailing still requires checking against EBCS by a
                responsible engineer. Federation strengthens professional judgement; it doesn&apos;t substitute for it.
              </p>
            </div>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/features/federated-data-design"
                className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
                style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
              >
                See Federated Data Design in the product <ArrowRight size={16} />
              </Link>
              <Link
                href="/resources/user-guide"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 transition-colors"
              >
                <BookOpen size={16} /> Read the User Guide
              </Link>
            </div>
          </section>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
