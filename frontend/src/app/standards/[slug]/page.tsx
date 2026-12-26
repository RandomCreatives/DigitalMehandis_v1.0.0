import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, BookOpen, CheckCircle2, ChevronRight } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { STANDARDS, standardBySlug, featureBySlug } from "@/lib/site-content";

export function generateStaticParams() {
  return STANDARDS.map((s) => ({ slug: s.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const s = standardBySlug(slug);
  if (!s) return { title: "Standard — Digital Mehandis" };
  return { title: `${s.title} — Digital Mehandis`, description: s.tagline };
}

export default async function StandardPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const s = standardBySlug(slug);
  if (!s) notFound();

  const related = s.relatedFeatures
    .map((fslug) => featureBySlug(fslug))
    .filter((x): x is NonNullable<typeof x> => Boolean(x));
  const Icon = s.icon;
  const others = STANDARDS.filter((o) => o.slug !== s.slug);

  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <nav className="flex items-center gap-1.5 text-xs text-white/50 mb-8" aria-label="Breadcrumb">
              <Link href="/" className="hover:text-white transition-colors">Home</Link>
              <ChevronRight size={12} />
              <span className="text-white/85">Standards</span>
              <ChevronRight size={12} />
              <span className="text-white/85">{s.title}</span>
            </nav>
            <div className="flex items-start gap-5">
              <div
                className="hidden sm:flex w-14 h-14 rounded-2xl items-center justify-center shrink-0"
                style={{ background: "rgba(235,105,5,0.9)", boxShadow: "0 0 24px rgba(235,105,5,0.35)" }}
              >
                <Icon size={26} className="text-white" />
              </div>
              <div>
                <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-3">Digital Mehandis · Standards</p>
                <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight">{s.title}</h1>
                <p className="mt-4 text-lg text-white/65 max-w-2xl leading-relaxed">{s.tagline}</p>
              </div>
            </div>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6">
          <section className="py-14 max-w-3xl">
            <h2 className="text-2xl font-bold mb-4">Overview</h2>
            <p className="text-slate-600 leading-relaxed text-[16px]">{s.overview}</p>
          </section>

          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-8">How Digital Mehandis applies it</h2>
            <div className="grid gap-5 md:grid-cols-2">
              {s.points.map((p, i) => (
                <div key={p.title} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
                  <div className="flex items-center gap-3 mb-3">
                    <CheckCircle2 size={20} className="shrink-0" style={{ color: "#eb6905" }} />
                    <h3 className="font-bold text-[16px]">{p.title}</h3>
                  </div>
                  <p className="text-slate-600 leading-relaxed text-[15px]">{p.desc}</p>
                  <span className="sr-only">Point {i + 1}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-6">Where it appears in the app</h2>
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

          <section className="pb-16">
            <h2 className="text-2xl font-bold mb-6">More standards</h2>
            <div className="flex flex-wrap gap-3">
              {others.map((o) => (
                <Link
                  key={o.slug}
                  href={`/standards/${o.slug}`}
                  className="inline-flex items-center gap-2 bg-white border border-slate-200 rounded-full px-4 py-2 text-sm font-semibold text-slate-700 hover:border-[#eb6905] hover:text-[#eb6905] transition-colors"
                >
                  <o.icon size={15} style={{ color: "#eb6905" }} /> {o.title}
                </Link>
              ))}
              <Link
                href="/resources/glossary"
                className="inline-flex items-center gap-2 bg-white border border-slate-200 rounded-full px-4 py-2 text-sm font-semibold text-slate-700 hover:border-[#eb6905] hover:text-[#eb6905] transition-colors"
              >
                <BookOpen size={15} style={{ color: "#eb6905" }} /> Glossary
              </Link>
            </div>
          </section>
        </div>

        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 text-center">
            <h2 className="text-3xl font-bold mb-3">Work to the standards, without the spreadsheet archaeology</h2>
            <p className="text-white/60 mb-8">Free and open source. No credit card, no setup.</p>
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
