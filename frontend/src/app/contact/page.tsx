import type { Metadata } from "next";
import Link from "next/link";
import { Bug, Lightbulb, GraduationCap, Mail, Github, BookOpen, ArrowRight } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "Contact — Digital Mehandis",
  description:
    "Contact the Digital Mehandis team: report a bug, request a feature, ask about training and consulting, or general enquiries.",
};

const ISSUES_URL = "https://github.com/RandomCreatives/DigitalMehandis_v1.0.0/issues";
const REPO_URL = "https://github.com/RandomCreatives/DigitalMehandis_v1.0.0";

const CARDS = [
  {
    icon: Bug,
    title: "Bug Reports",
    desc: "Found something broken? Tell us exactly what happened — which tab, what you entered, and what you expected — and we will fix it fast.",
    cta: "Report a bug",
    href: ISSUES_URL,
  },
  {
    icon: Lightbulb,
    title: "Feature Requests",
    desc: "Have an idea that would help Ethiopian QS professionals? We are listening — suggestions become the roadmap.",
    cta: "Suggest a feature",
    href: ISSUES_URL,
  },
  {
    icon: GraduationCap,
    title: "Training & Consulting",
    desc: "Need help getting your team onboarded, or customising rates and workflows for your practice? Open an issue with your requirements.",
    cta: "Ask about training",
    href: ISSUES_URL,
  },
  {
    icon: Mail,
    title: "General Enquiries",
    desc: "Anything else — partnerships, press, or just feedback on the platform. Every message is read by the team.",
    cta: "Get in touch",
    href: REPO_URL,
  },
];

export default function ContactPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#f0f4f8] text-slate-900 font-sans">
      <SiteHeader />

      <main className="flex-1">
        <section className="bg-[linear-gradient(135deg,#0a1628_0%,#0f2040_55%,#1a1a2e_100%)] text-white">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20">
            <p className="text-xs font-bold uppercase tracking-widest text-[#eb6905] mb-4">Support · Contact</p>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight leading-tight max-w-3xl">
              We&apos;d love to hear from you
            </h1>
            <p className="mt-5 text-lg text-white/65 max-w-2xl leading-relaxed">
              Report a bug, suggest a feature, ask a question, or just say hello.
              Digital Mehandis is community software — your feedback shapes it.
            </p>
          </div>
        </section>

        <div className="max-w-6xl mx-auto px-6 py-14">
          <div className="grid gap-5 md:grid-cols-2">
            {CARDS.map((c) => (
              <div key={c.title} className="bg-white rounded-2xl border border-slate-200 p-7 shadow-sm flex flex-col">
                <div
                  className="w-12 h-12 rounded-xl flex items-center justify-center mb-5"
                  style={{ background: "rgba(235,105,5,0.12)" }}
                >
                  <c.icon size={22} style={{ color: "#eb6905" }} />
                </div>
                <h2 className="text-lg font-bold mb-2">{c.title}</h2>
                <p className="text-slate-600 leading-relaxed text-[15px] flex-1">{c.desc}</p>
                <a
                  href={c.href}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 mt-5 text-sm font-semibold text-[#eb6905] hover:gap-3 transition-all"
                >
                  {c.cta} <ArrowRight size={15} />
                </a>
              </div>
            ))}
          </div>

          <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-7 shadow-sm flex flex-col md:flex-row md:items-center gap-6">
            <Github size={32} className="shrink-0 text-slate-700" />
            <div className="flex-1">
              <h2 className="font-bold text-lg mb-1.5">Prefer GitHub?</h2>
              <p className="text-slate-600 text-[15px] leading-relaxed">
                Browse the source, contributing guide and community rate data in the repository — pull requests are welcome.
              </p>
            </div>
            <a
              href={REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 font-semibold px-5 py-3 rounded-lg bg-slate-900 text-white hover:bg-slate-800 transition-colors shrink-0"
            >
              <Github size={16} /> Open the repository
            </a>
          </div>

          <div className="mt-8 text-center">
            <p className="text-slate-600 text-[15px] mb-4">Before writing in, the answer might already be here:</p>
            <div className="flex flex-wrap justify-center gap-3">
              <Link
                href="/resources/user-guide"
                className="inline-flex items-center gap-2 font-semibold px-6 py-3 rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 transition-colors"
              >
                <BookOpen size={16} /> User Guide
              </Link>
              <Link
                href="/resources/faqs"
                className="inline-flex items-center gap-2 font-semibold text-white px-6 py-3 rounded-lg transition-all hover:scale-[1.03]"
                style={{ background: "#eb6905", boxShadow: "0 4px 24px rgba(235,105,5,0.35)" }}
              >
                FAQs <ArrowRight size={16} />
              </Link>
            </div>
          </div>
        </div>
      </main>

      <SiteFooter />
    </div>
  );
}
