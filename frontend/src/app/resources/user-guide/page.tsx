import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, BookOpen, CheckCircle2, ListOrdered, Package, Lightbulb } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { GUIDE_CHAPTERS } from "@/lib/site-content";

export const metadata: Metadata = {
  title: "User Guide — Digital Mehandis",
  description:
    "Step-by-step Digital Mehandis user guide: accounts, projects, drawings, calibration, take-off, bar schedule, BOQ, rates, suggestions and audit.",
};

export default function UserGuidePage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Resources · User Guide</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Digital Mehandis User Guide
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Everything you need to run a project: from account creation to priced BOQ export.
              Work through the chapters in order the first time — they follow the app&apos;s tabs,
              which follow one idea: separate discipline drawings federate into a single cost view
              (<Link href="/philosophy" className="underline decoration-[#eb6905] underline-offset-4 hover:text-white">Federated Data Design</Link>).
            </p>
            <div className="flex flex-wrap gap-2 mt-8">
              {GUIDE_CHAPTERS.map((c) => (
                <a
                  key={c.slug}
                  href={`#${c.slug}`}
                  className="text-xs font-semibold px-3 py-1.5 rounded-full border border-white/25 text-white/80 hover:bg-white/10 transition-colors"
                >
                  {c.title.split("—")[0].trim()}
                </a>
              ))}
            </div>
          </div>
        </section>

        <div className="max-w-4xl mx-auto px-6 py-12 space-y-5">
          {GUIDE_CHAPTERS.map((c, idx) => (
            <details
              key={c.slug}
              id={c.slug}
              open={idx === 0}
              className="group bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden scroll-mt-28"
            >
              <summary className="flex items-center gap-4 px-6 py-5 cursor-pointer list-none hover:bg-slate-50 transition-colors">
                <span
                  className="w-9 h-9 rounded-full flex items-center justify-center font-bold text-white text-sm shrink-0"
                  style={{ background: "#eb6905" }}
                >
                  {idx + 1}
                </span>
                <span className="font-bold text-[16px]">{c.title}</span>
                <span className="ml-auto text-slate-400 transition-transform group-open:rotate-180 text-xl leading-none">▾</span>
              </summary>
              <div className="px-6 pb-6 pt-1">
                <p className="text-slate-600 leading-relaxed text-[15px]">{c.purpose}</p>

                <div className="mt-5">
                  <h3 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wide text-slate-500 mb-2.5">
                    <Package size={15} style={{ color: "#eb6905" }} /> You provide
                  </h3>
                  <ul className="space-y-2">
                    {c.provide.map((p) => (
                      <li key={p} className="flex items-start gap-2.5 text-[15px] text-slate-700 leading-relaxed">
                        <CheckCircle2 size={17} className="shrink-0 mt-0.5" style={{ color: "#eb6905" }} />
                        <span>{p}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-5">
                  <h3 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wide text-slate-500 mb-2.5">
                    <ListOrdered size={15} style={{ color: "#eb6905" }} /> Step by step
                  </h3>
                  <ol className="space-y-2">
                    {c.steps.map((s, i) => (
                      <li key={i} className="flex items-start gap-3 text-[15px] text-slate-700 leading-relaxed">
                        <span className="font-bold text-[#eb6905] shrink-0">{i + 1}.</span>
                        <span>{s}</span>
                      </li>
                    ))}
                  </ol>
                </div>

                {c.tip && (
                  <p className="mt-5 flex items-start gap-2.5 rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-sm text-amber-900 leading-relaxed">
                    <Lightbulb size={16} className="shrink-0 mt-0.5 text-amber-600" />
                    <span><strong>Good to know:</strong> {c.tip}</span>
                  </p>
                )}
              </div>
            </details>
          ))}

          <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm text-center">
            <BookOpen size={26} style={{ color: "#eb6905" }} className="mx-auto mb-3" />
            <h2 className="font-bold text-lg mb-2">Ready to try it?</h2>
            <p className="text-slate-600 text-[15px] mb-5">
              Create a free account and run your first project — the worked example in the guide takes a few minutes.
            </p>
            <Link
              href="/auth/register"
              className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
              style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
            >
              Get Started Free <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
