import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, MessageCircleQuestion } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { FAQS } from "@/lib/site-content";

export const metadata: Metadata = {
  title: "FAQs — Digital Mehandis",
  description:
    "Frequently asked questions about Digital Mehandis: pricing, standards, exports, beam detailing limits, accounts and rates.",
};

export default function FaqsPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Resources · FAQs</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Frequently asked questions
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Quick answers on pricing, standards, exports and what Digital Mehandis does — and doesn&apos;t do.
            </p>
          </div>
        </section>

        <div className="max-w-4xl mx-auto px-6 py-12 space-y-4">
          {FAQS.map((f, i) => (
            <details
              key={f.q}
              open={i === 0}
              className="group bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden"
            >
              <summary className="flex items-center gap-4 px-6 py-5 cursor-pointer list-none hover:bg-slate-50 transition-colors">
                <MessageCircleQuestion size={20} className="shrink-0" style={{ color: "#eb6905" }} />
                <span className="font-bold text-[15px]">{f.q}</span>
                <span className="ml-auto text-slate-400 transition-transform group-open:rotate-180 text-xl leading-none">▾</span>
              </summary>
              <p className="px-6 pb-6 pl-[60px] text-slate-600 leading-relaxed text-[15px]">{f.a}</p>
            </details>
          ))}

          <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm text-center">
            <h2 className="font-bold text-lg mb-2">Still have a question?</h2>
            <p className="text-slate-600 text-[15px] mb-5">
              Browse the User Guide, or get in touch — every message is read by the team.
            </p>
            <div className="flex flex-wrap justify-center gap-3">
              <Link
                href="/resources/user-guide"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50 transition-colors"
              >
                Read the User Guide
              </Link>
              <Link
                href="/contact"
                className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
                style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
              >
                Contact Us <ArrowRight size={16} />
              </Link>
            </div>
          </div>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
