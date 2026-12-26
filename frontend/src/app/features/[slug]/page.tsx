import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, BookOpen, CheckCircle2, ChevronRight, MonitorSmartphone } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { FEATURES, featureBySlug } from "@/lib/site-content";

export function generateStaticParams() {
  return FEATURES.map((f) => ({ slug: f.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const f = featureBySlug(slug);
  if (!f) return { title: "Feature — Digital Mehandis" };
  return {
    title: `${f.title} — Digital Mehandis`,
    description: f.tagline,
  };
}

export default async function FeaturePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const f = featureBySlug(slug);
  if (!f) notFound();

  const related = f.related
    .map((s) => featureBySlug(s))
    .filter((x): x is NonNullable<typeof x> => Boolean(x));
  const Icon = f.icon;

  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        {/* Hero */}
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <nav className="flex items-center gap-1.5 text-xs text-white/50 mb-8" aria-label="Breadcrumb">
              <Link href="/" className="hover:text-white transition-colors">Home</Link>
              <ChevronRight size={12} />
              <Link href="/features" className="hover:text-white transition-colors">Features</Link>
              <ChevronRight size={12} />
              <span className="text-white/85">{f.title}</span>
            </nav>
            <div className="flex items-start gap-5">
              <div
                className="hidden sm:flex w-14 h-14 rounded-2xl items-center justify-center shrink-0"
                style={{ background: "rgba(235,105,5,0.9)", boxShadow: "0 0 24px rgba(235,105,5,0.35)" }}
              >
                <Icon size={26} className="text-white" />
              </div>
              <div>
                <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-3">Digital Mehandis Feature</p>
                <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight">{f.title}</h1>
                <p className="mt-4 text-lg text-white/65 max-w-2xl leading-relaxed">{f.tagline}</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-3 mt-9">
              <Link
                href="/auth/register"
                className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
                style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.4)" }}
              >
                Get Started Free <ArrowRight size={16} />
              </Link>
              <Link
                href="/resources/user-guide"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-white/25 text-white/85 hover:bg-white/10 transition-colors"
              >
                <BookOpen size={16} /> Read the User Guide
              </Link>
            </div>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6">
          {/* The problem */}
          <section className="py-14 max-w-3xl">
            <h2 className="text-2xl font-bold mb-4">The problem it solves</h2>
            <p className="text-slate-600 leading-relaxed text-[16px]">{f.problem}</p>
            <p className="mt-5 inline-flex items-center gap-2 text-sm font-medium text-slate-500 bg-white border border-slate-200 rounded-full px-4 py-2">
              <MonitorSmartphone size={15} style={{ color: "#eb6905" }} /> In the app: {f.appTab}
            </p>
            {f.slug === "federated-data-design" && (
              <Link
                href="/philosophy"
                className="group mt-6 flex items-center gap-4 rounded-2xl border border-orange-200 bg-orange-50 px-6 py-4 hover:shadow-md transition-shadow"
              >
                <span className="flex-1">
                  <span className="block font-bold text-[15px]">The philosophy behind this feature</span>
                  <span className="block text-sm text-slate-600 mt-0.5">
                    How separate discipline drawings federate into one coordination and cost view — the BIM-inspired idea behind Digital Mehandis.
                  </span>
                </span>
                <ArrowRight size={18} className="shrink-0 text-[#eb6905] transition-transform group-hover:translate-x-1" />
              </Link>
            )}
          </section>

          {/* App preview mock */}
          <section className="pb-14">
            <div className="rounded-2xl border border-slate-300 bg-white shadow-xl overflow-hidden">
              <div className="flex items-center gap-2 px-5 py-3 border-b border-slate-200 bg-slate-50">
                <span className="w-3 h-3 rounded-full bg-red-400" />
                <span className="w-3 h-3 rounded-full bg-amber-400" />
                <span className="w-3 h-3 rounded-full bg-green-400" />
                <span className="ml-3 text-xs font-semibold text-slate-500">{f.mock.tab}</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wide text-slate-400">
                      {f.mock.columns.map((c) => (
                        <th key={c} className="px-5 py-3 font-semibold whitespace-nowrap">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {f.mock.rows.map((r, i) => (
                      <tr key={i} className="border-b border-slate-100 last:border-0">
                        {r.map((cell, j) => (
                          <td
                            key={j}
                            className={`px-5 py-3 whitespace-nowrap ${j === 0 ? "font-medium text-slate-800" : "text-slate-600"}`}
                          >
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="px-5 py-3 bg-slate-50 border-t border-slate-200 text-xs text-slate-500">{f.mock.footnote}</p>
            </div>
          </section>

          {/* How it works */}
          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-8">How it works</h2>
            <div className="grid gap-5 md:grid-cols-2">
              {f.steps.map((s, i) => (
                <div key={s.title} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
                  <div
                    className="w-9 h-9 rounded-full flex items-center justify-center font-bold text-white text-sm mb-4"
                    style={{ background: "#eb6905" }}
                  >
                    {i + 1}
                  </div>
                  <h3 className="font-bold text-[16px] mb-2">{s.title}</h3>
                  <p className="text-slate-600 leading-relaxed text-[15px]">{s.desc}</p>
                </div>
              ))}
            </div>
          </section>

          {/* Benefits */}
          <section className="pb-14 max-w-3xl">
            <h2 className="text-2xl font-bold mb-6">Why professionals use it</h2>
            <ul className="space-y-3.5">
              {f.benefits.map((b) => (
                <li key={b} className="flex items-start gap-3 text-[15px] text-slate-700 leading-relaxed">
                  <CheckCircle2 size={19} className="shrink-0 mt-0.5" style={{ color: "#eb6905" }} />
                  <span>{b}</span>
                </li>
              ))}
            </ul>
          </section>

          {/* Related */}
          <section className="pb-16">
            <h2 className="text-2xl font-bold mb-6">Related features</h2>
            <div className="grid gap-5 md:grid-cols-3">
              {related.map((r) => {
                const RIcon = r.icon;
                return (
                  <Link
                    key={r.slug}
                    href={`/features/${r.slug}`}
                    className="group bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition-all"
                  >
                    <RIcon size={22} style={{ color: "#eb6905" }} className="mb-4" />
                    <h3 className="font-bold mb-2 group-hover:text-[#eb6905] transition-colors">{r.title}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{r.tagline}</p>
                  </Link>
                );
              })}
            </div>
          </section>
        </div>

        {/* CTA band */}
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 text-center">
            <h2 className="text-3xl font-bold mb-3">Try {f.title} in your next project</h2>
            <p className="text-white/60 mb-8">Free and open source. No credit card, no setup — just sign up and start.</p>
            <Link
              href="/auth/register"
              className="inline-flex items-center gap-2 font-semibold text-white px-8 py-3.5 rounded-lg transition-all hover:scale-[1.03]"
              style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.4)" }}
            >
              Get Started Free <ArrowRight size={16} />
            </Link>
          </div>
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}
