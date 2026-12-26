import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, BookOpen } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { FEATURES } from "@/lib/site-content";

export const metadata: Metadata = {
  title: "Features — Digital Mehandis",
  description:
    "Explore Digital Mehandis features: federated data design, BOQ generation, bar bending schedules, drawing upload and quantity take-off for Ethiopian construction.",
};

export default function FeaturesHubPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-16 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Product · Features</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Everything a QS needs, in one project workspace
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              From drawing upload to final BOQ export — the features below follow the real
              workflow of an Ethiopian quantity surveying project.
            </p>
          </div>
        </section>

        <section className="max-w-6xl mx-auto px-6 py-14">
          <div className="grid gap-6 md:grid-cols-2">
            {FEATURES.map((f) => (
              <Link
                key={f.slug}
                href={`/features/${f.slug}`}
                className="group bg-white rounded-2xl border border-slate-200 p-7 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition-all"
              >
                <div
                  className="w-12 h-12 rounded-xl flex items-center justify-center mb-5"
                  style={{ background: "rgba(235,105,5,0.12)" }}
                >
                  <f.icon size={22} style={{ color: "#eb6905" }} />
                </div>
                <h2 className="text-xl font-bold mb-2 group-hover:text-[#eb6905] transition-colors">{f.title}</h2>
                <p className="text-slate-600 leading-relaxed text-[15px]">{f.tagline}</p>
                <span className="inline-flex items-center gap-1.5 mt-5 text-sm font-semibold text-[#eb6905]">
                  Explore feature <ArrowRight size={15} className="transition-transform group-hover:translate-x-1" />
                </span>
              </Link>
            ))}

            <Link
              href="/resources/user-guide"
              className="group rounded-2xl border border-slate-700 p-7 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition-all"
              style={{ background: "linear-gradient(135deg,#0a1628,#13253f)" }}
            >
              <div
                className="w-12 h-12 rounded-xl flex items-center justify-center mb-5"
                style={{ background: "rgba(235,105,5,0.25)" }}
              >
                <BookOpen size={22} style={{ color: "#ffb37a" }} />
              </div>
              <h2 className="text-xl font-bold mb-2 text-white">New to Digital Mehandis?</h2>
              <p className="text-white/65 leading-relaxed text-[15px]">
                Read the step-by-step User Guide — account setup, every tab explained, and a
                worked end-to-end example.
              </p>
              <span className="inline-flex items-center gap-1.5 mt-5 text-sm font-semibold text-[#eb6905]">
                Open the User Guide <ArrowRight size={15} className="transition-transform group-hover:translate-x-1" />
              </span>
            </Link>
          </div>
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}
