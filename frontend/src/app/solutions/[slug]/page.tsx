import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, CheckCircle2, ChevronRight } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { SOLUTIONS, solutionBySlug, featureBySlug } from "@/lib/site-content";

export function generateStaticParams() {
  return SOLUTIONS.map((s) => ({ slug: s.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const s = solutionBySlug(slug);
  if (!s) return { title: "Solution — Digital Mehandis" };
  return { title: `${s.title} — Digital Mehandis`, description: s.tagline };
}

export default async function SolutionPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const s = solutionBySlug(slug);
  if (!s) notFound();

  const Icon = s.icon;
  const features = s.featureSlugs
    .map((fslug) => featureBySlug(fslug))
    .filter((x): x is NonNullable<typeof x> => Boolean(x));
  const siblings = SOLUTIONS.filter((o) => o.group === s.group && o.slug !== s.slug).slice(0, 3);

  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <nav className="flex items-center gap-1.5 text-xs text-white/50 mb-8" aria-label="Breadcrumb">
              <Link href="/" className="hover:text-white transition-colors">Home</Link>
              <ChevronRight size={12} />
              <Link href="/solutions" className="hover:text-white transition-colors">Solutions</Link>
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
                <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-3">
                  Solutions · {s.group === "Industries" ? "Industry" : "Use Case"}
                </p>
                <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight">{s.title}</h1>
                <p className="mt-4 text-lg text-white/65 max-w-2xl leading-relaxed">{s.tagline}</p>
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
                href="/features"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-white/25 text-white/85 hover:bg-white/10 transition-colors"
              >
                Explore all features
              </Link>
            </div>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6">
          <section className="py-14 max-w-3xl">
            <h2 className="text-2xl font-bold mb-4">The challenge</h2>
            <p className="text-slate-600 leading-relaxed text-[16px]">{s.challenge}</p>
          </section>

          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-8">How Digital Mehandis helps</h2>
            <div className="grid gap-5 md:grid-cols-3">
              {s.helps.map((h, i) => (
                <div key={h.title} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
                  <div
                    className="w-9 h-9 rounded-full flex items-center justify-center font-bold text-white text-sm mb-4"
                    style={{ background: "#eb6905" }}
                  >
                    {i + 1}
                  </div>
                  <h3 className="font-bold text-[16px] mb-2">{h.title}</h3>
                  <p className="text-slate-600 leading-relaxed text-[15px]">{h.desc}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="pb-14">
            <h2 className="text-2xl font-bold mb-6">Built on these features</h2>
            <div className="grid gap-5 md:grid-cols-3">
              {features.map((f) => {
                const FIcon = f.icon;
                return (
                  <Link
                    key={f.slug}
                    href={`/features/${f.slug}`}
                    className="group bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition-all"
                  >
                    <FIcon size={22} style={{ color: "#eb6905" }} className="mb-4" />
                    <h3 className="font-bold mb-2 group-hover:text-[#eb6905] transition-colors">{f.title}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{f.tagline}</p>
                  </Link>
                );
              })}
            </div>
            <ul className="mt-8 grid gap-2.5 sm:grid-cols-2 max-w-3xl">
              {["Free Community Edition — no credit card", "MoUDC-format BOQ & Excel exports", "EBCS-aligned reinforcement detailing"].map((b) => (
                <li key={b} className="flex items-start gap-2.5 text-[15px] text-slate-700">
                  <CheckCircle2 size={18} className="shrink-0 mt-0.5" style={{ color: "#eb6905" }} /> {b}
                </li>
              ))}
            </ul>
          </section>

          <section className="pb-16">
            <h2 className="text-2xl font-bold mb-6">More {s.group.toLowerCase()}</h2>
            <div className="grid gap-5 md:grid-cols-3">
              {siblings.map((o) => {
                const OIcon = o.icon;
                return (
                  <Link
                    key={o.slug}
                    href={`/solutions/${o.slug}`}
                    className="group bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-lg hover:-translate-y-0.5 transition-all"
                  >
                    <OIcon size={22} style={{ color: "#eb6905" }} className="mb-4" />
                    <h3 className="font-bold mb-2 group-hover:text-[#eb6905] transition-colors">{o.title}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{o.tagline}</p>
                  </Link>
                );
              })}
            </div>
          </section>
        </div>

        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 text-center">
            <h2 className="text-3xl font-bold mb-3">Start your first project today</h2>
            <p className="text-white/60 mb-8">Free forever. No credit card. No setup. Just open the app and start surveying.</p>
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
