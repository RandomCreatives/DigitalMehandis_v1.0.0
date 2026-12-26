import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Check, Clock, Sparkles, Users } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "Editions — Digital Mehandis",
  description:
    "Digital Mehandis Community Edition is free and open source. Enterprise Edition is coming soon — see what is included today and what is planned.",
};

const ROWS: { label: string; community: string; enterprise: string }[] = [
  { label: "Price", community: "Free forever (GPL v3)", enterprise: "Subscription — to be announced" },
  { label: "Drawings, calibration & take-off", community: "Included", enterprise: "Included" },
  { label: "Bar Schedule & Beam Detailing", community: "Included", enterprise: "Included" },
  { label: "Building 3D preview", community: "Included", enterprise: "Included" },
  { label: "BOQ generation & Excel export", community: "Included", enterprise: "Included" },
  { label: "MoWUD government rate library", community: "Included", enterprise: "Included" },
  { label: "CAD suggestions & audit trail", community: "Included", enterprise: "Included" },
  { label: "Individual accounts & roles", community: "Included", enterprise: "Included" },
  { label: "Organisations & teams", community: "—", enterprise: "Planned" },
  { label: "SSO / enterprise login", community: "—", enterprise: "Planned" },
  { label: "Custom rate libraries & branding", community: "—", enterprise: "Planned" },
  { label: "Priority support & SLA", community: "Community support (GitHub)", enterprise: "Planned" },
];

export default function EditionsPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Product · Editions</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              Free for everyone. Enterprise when teams need more.
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              The full quantity surveying workflow is free and open source today.
              Enterprise Edition is in development for organisations that need teams, SSO and support guarantees.
            </p>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6 py-14 space-y-14">
          <div className="grid gap-6 md:grid-cols-2">
            {/* Community */}
            <div id="community" className="scroll-mt-28 bg-white rounded-2xl border-2 border-[#eb6905] p-8 shadow-md relative">
              <span
                className="absolute -top-3 left-6 text-xs font-bold text-white px-3 py-1 rounded-full"
                style={{ background: "#eb6905" }}
              >
                AVAILABLE NOW
              </span>
              <div className="flex items-center gap-3 mb-3">
                <Users size={24} style={{ color: "#eb6905" }} />
                <h2 className="text-2xl font-bold">Community Edition</h2>
              </div>
              <p className="text-3xl font-bold mb-1">Free <span className="text-base font-medium text-slate-500">forever</span></p>
              <p className="text-slate-600 text-[15px] leading-relaxed mb-6">
                The complete platform for individual QS engineers, contractors, consultants and students —
                released under GNU GPL v3.
              </p>
              <ul className="space-y-2.5 text-[15px] text-slate-700 mb-8">
                {["Drawings, calibration, take-off & Building 3D", "Bar Schedule + Beam Detailing", "BOQ generation & Excel export", "MoWUD rate library, pricing & rate matching", "Suggestions review & full audit trail"].map((f) => (
                  <li key={f} className="flex items-start gap-2.5">
                    <Check size={17} className="shrink-0 mt-0.5 text-green-600" /> {f}
                  </li>
                ))}
              </ul>
              <Link
                href="/auth/register"
                className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
                style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
              >
                Get Started Free <ArrowRight size={16} />
              </Link>
            </div>

            {/* Enterprise */}
            <div id="enterprise" className="scroll-mt-28 rounded-2xl border border-slate-700 p-8 shadow-md relative"
              style={{ background: "linear-gradient(135deg,#0a1628,#13253f)" }}
            >
              <span className="absolute -top-3 left-6 inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1 rounded-full bg-amber-400 text-slate-900">
                <Clock size={12} /> COMING SOON
              </span>
              <div className="flex items-center gap-3 mb-3">
                <Sparkles size={24} style={{ color: "#ffb37a" }} />
                <h2 className="text-2xl font-bold text-white">Enterprise Edition</h2>
              </div>
              <p className="text-3xl font-bold mb-1 text-white">Planned <span className="text-base font-medium text-white/50">subscription</span></p>
              <p className="text-white/65 text-[15px] leading-relaxed mb-6">
                For firms and public bodies that need organisations, centralised administration and
                guaranteed support. In active development — no dates promised yet.
              </p>
              <ul className="space-y-2.5 text-[15px] text-white/80 mb-8">
                {["Everything in Community Edition", "Organisations, teams & granular roles", "SSO / enterprise login", "Custom rate libraries & branding", "Priority support with SLA"].map((f) => (
                  <li key={f} className="flex items-start gap-2.5">
                    <Check size={17} className="shrink-0 mt-0.5 text-amber-400" /> {f}
                  </li>
                ))}
              </ul>
              <Link
                href="/auth/register"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-white/30 text-white/90 hover:bg-white/10 transition-colors"
              >
                Start free meanwhile <ArrowRight size={16} />
              </Link>
            </div>
          </div>

          {/* Comparison table */}
          <section>
            <h2 className="text-2xl font-bold mb-6">Compare editions</h2>
            <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50 text-left">
                      <th className="px-6 py-4 font-bold">Capability</th>
                      <th className="px-6 py-4 font-bold">Community</th>
                      <th className="px-6 py-4 font-bold">Enterprise</th>
                    </tr>
                  </thead>
                  <tbody>
                    {ROWS.map((r) => (
                      <tr key={r.label} className="border-b border-slate-100 last:border-0">
                        <td className="px-6 py-3.5 font-medium text-slate-800">{r.label}</td>
                        <td className="px-6 py-3.5 text-slate-600">{r.community}</td>
                        <td className="px-6 py-3.5 text-slate-600">{r.enterprise}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <p className="mt-4 text-sm text-slate-500">
              Community Edition remains free forever under the GNU GPL v3. Enterprise capabilities marked
              &ldquo;Planned&rdquo; are in development and may change before release.
            </p>
          </section>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
