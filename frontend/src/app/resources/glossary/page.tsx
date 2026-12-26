import type { Metadata } from "next";
import Link from "next/link";
import { BookOpen, ArrowRight } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { GLOSSARY } from "@/lib/site-content";

export const metadata: Metadata = {
  title: "Glossary — Digital Mehandis",
  description:
    "Plain-English glossary of quantity surveying terms used in Digital Mehandis: BOQ, BBS, lap length, direct cost, MoWUD, EBCS and more.",
};

export default function GlossaryPage() {
  const letters = Array.from(new Set(GLOSSARY.map((g) => g.term[0].toUpperCase()))).sort();

  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Resources · Glossary</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Quantity surveying, explained plainly
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Every technical term used in Digital Mehandis — BOQ, BBS, laps, cover, direct cost,
              MoWUD rates — defined in one or two sentences.
            </p>
            <div className="flex flex-wrap gap-1.5 mt-8">
              {letters.map((l) => (
                <a
                  key={l}
                  href={`#letter-${l}`}
                  className="w-8 h-8 flex items-center justify-center rounded-lg border border-white/25 text-sm font-semibold text-white/80 hover:bg-[#eb6905] hover:border-[#eb6905] transition-colors"
                >
                  {l}
                </a>
              ))}
            </div>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6 py-12">
          {letters.map((letter) => (
            <section key={letter} id={`letter-${letter}`} className="mb-12 scroll-mt-28">
              <h2 className="flex items-center gap-3 text-2xl font-bold mb-5">
                <span
                  className="w-9 h-9 rounded-lg flex items-center justify-center text-white text-base"
                  style={{ background: "#eb6905" }}
                >
                  {letter}
                </span>
              </h2>
              <div className="grid gap-4 md:grid-cols-2">
                {GLOSSARY.filter((g) => g.term[0].toUpperCase() === letter).map((g) => (
                  <div key={g.term} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
                    <h3 className="font-bold text-[15px] mb-1.5">{g.term}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{g.definition}</p>
                  </div>
                ))}
              </div>
            </section>
          ))}

          <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm text-center">
            <BookOpen size={24} style={{ color: "#eb6905" }} className="mx-auto mb-3" />
            <p className="text-slate-600 text-[15px] mb-4">See these terms in action inside the step-by-step guide.</p>
            <Link
              href="/resources/user-guide"
              className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
              style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
            >
              Open the User Guide <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
