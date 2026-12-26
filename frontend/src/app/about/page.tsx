import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Github, HeartHandshake, GraduationCap, Building2, Landmark } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { FEATURES } from "@/lib/site-content";

export const metadata: Metadata = {
  title: "About Us — Digital Mehandis",
  description:
    "Digital Mehandis is a free, open-source quantity surveying platform built for Ethiopian construction professionals, students and contractors.",
};

const VALUES = [
  {
    icon: Building2,
    title: "Built for Ethiopian practice",
    desc: "EBCS codes, MoUDC-format BOQs, MoWUD government rates and ETB pricing — the formats Ethiopian consultants and contractors actually issue.",
  },
  {
    icon: GraduationCap,
    title: "For professionals and students",
    desc: "From practicing QS engineers to university students learning measurement, the workflow follows real project practice step by step.",
  },
  {
    icon: HeartHandshake,
    title: "Free and open source",
    desc: "Digital Mehandis is released under the GNU GPL v3. The Community Edition is free forever — no credit card, no setup, just open the app and start surveying.",
  },
];

export default function AboutPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Company · About Us</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Quantity surveying software, made in Ethiopia for Ethiopian construction
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Digital Mehandis unifies drawings, quantities, reinforcement schedules and cost data
              into one project workspace — so a quantity measured once is trusted everywhere.
            </p>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6 py-14 space-y-16">
          <section className="max-w-3xl">
            <h2 className="text-2xl font-bold mb-4">Why we built it</h2>
            <p className="text-slate-600 leading-relaxed text-[16px] mb-4">
              Quantity surveyors in Ethiopia have long worked between disconnected tools: CAD files on one
              drive, take-offs in spreadsheets, bar schedules in another workbook, and government rate PDFs
              somewhere else entirely. Every hand-off is a chance for numbers to drift apart.
            </p>
            <p className="text-slate-600 leading-relaxed text-[16px]">
              Digital Mehandis was built to close that gap. Upload drawings, calibrate their scale, measure
              quantities, detail reinforcement, price everything with MoWUD rates, and export a clean BOQ —
              with every automatically detected quantity reviewed and approved by a person, and a full audit
              trail behind every figure.
            </p>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-3">Our Philosophy · Federated Data Design</p>
            <h2 className="text-2xl font-bold mb-3">Drawings stay separate. Cost comes together.</h2>
            <p className="text-slate-600 leading-relaxed text-[16px] mb-4 max-w-3xl">
              In BIM, a federated model overlays separate discipline models into one coordination view —
              each stays authoritative, none is overwritten. Digital Mehandis extends that idea into cost:
              separate discipline drawings each carry data, and the platform federates them into one
              trusted coordination and pricing view, with human approval and a full audit trail.
            </p>
            <Link href="/philosophy" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#eb6905] hover:gap-2.5 transition-all">
              Read the Federated Data Design philosophy <ArrowRight size={15} />
            </Link>
          </section>

          <section>
            <div className="grid gap-5 md:grid-cols-3">
              {VALUES.map((v) => (
                <div key={v.title} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
                  <div
                    className="w-11 h-11 rounded-xl flex items-center justify-center mb-4"
                    style={{ background: "rgba(235,105,5,0.12)" }}
                  >
                    <v.icon size={21} style={{ color: "#eb6905" }} />
                  </div>
                  <h3 className="font-bold mb-2">{v.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{v.desc}</p>
                </div>
              ))}
            </div>
          </section>

          <section>
            <h2 className="text-2xl font-bold mb-6">What the platform does</h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map((f) => {
                const Icon = f.icon;
                return (
                  <Link
                    key={f.slug}
                    href={`/features/${f.slug}`}
                    className="group flex items-start gap-3.5 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow"
                  >
                    <Icon size={20} className="shrink-0 mt-0.5" style={{ color: "#eb6905" }} />
                    <span>
                      <span className="block font-bold text-[15px] group-hover:text-[#eb6905] transition-colors">{f.title}</span>
                      <span className="block text-sm text-slate-600 leading-relaxed mt-1">{f.tagline}</span>
                    </span>
                  </Link>
                );
              })}
            </div>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm flex flex-col md:flex-row md:items-center gap-6">
            <Landmark size={34} className="shrink-0" style={{ color: "#eb6905" }} />
            <div className="flex-1">
              <h2 className="font-bold text-lg mb-1.5">Open source, community built</h2>
              <p className="text-slate-600 text-[15px] leading-relaxed">
                Digital Mehandis is free software under the GNU GPL v3. Contributions — rates data, CAD block
                libraries, QS review and code — are welcome from the Ethiopian construction community.
              </p>
            </div>
            <a
              href="https://github.com/RandomCreatives/DigitalMehandis_v1.0.0"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 font-semibold px-5 py-3 rounded-lg bg-slate-900 text-white hover:bg-slate-800 transition-colors shrink-0"
            >
              <Github size={16} /> View on GitHub
            </a>
          </section>

          <div className="text-center pb-4">
            <Link
              href="/auth/register"
              className="inline-flex items-center gap-2 font-semibold text-white px-8 py-3.5 rounded-lg transition-all hover:scale-[1.03]"
              style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
            >
              Start your first project <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
