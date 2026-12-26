import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { SOLUTIONS } from "@/lib/site-content";

export const metadata: Metadata = {
  title: "Solutions — Digital Mehandis",
  description:
    "Digital Mehandis for every audience: building construction, infrastructure, government, universities, consultancies and NGOs — plus core QS use cases.",
};

export default function SolutionsHubPage() {
  const industries = SOLUTIONS.filter((s) => s.group === "Industries");
  const useCases = SOLUTIONS.filter((s) => s.group === "Use Cases");

  const renderCards = (items: typeof SOLUTIONS) =>
    items.map((s) => (
      <Link
        key={s.slug}
        href={`/solutions/${s.slug}`}
        className="group bg-white rounded-2xl border border-slate-200 p-7 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition-all"
      >
        <div
          className="w-12 h-12 rounded-xl flex items-center justify-center mb-5"
          style={{ background: "rgba(235,105,5,0.12)" }}
        >
          <s.icon size={22} style={{ color: "#eb6905" }} />
        </div>
        <h3 className="text-lg font-bold mb-2 group-hover:text-[#eb6905] transition-colors">{s.title}</h3>
        <p className="text-slate-600 leading-relaxed text-[15px]">{s.tagline}</p>
        <span className="inline-flex items-center gap-1.5 mt-5 text-sm font-semibold text-[#eb6905]">
          See how it helps <ArrowRight size={15} className="transition-transform group-hover:translate-x-1" />
        </span>
      </Link>
    ));

  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-16 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Solutions</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              One workflow, many kinds of projects
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Whether you build, teach, audit or fund construction — the measurement-to-BOQ workflow
              is the same. Here is how Digital Mehandis fits each audience and job.
            </p>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6 py-14 space-y-14">
          <section>
            <h2 className="text-2xl font-bold mb-6">Industries</h2>
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">{renderCards(industries)}</div>
          </section>
          <section>
            <h2 className="text-2xl font-bold mb-6">Use cases</h2>
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">{renderCards(useCases)}</div>
          </section>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
