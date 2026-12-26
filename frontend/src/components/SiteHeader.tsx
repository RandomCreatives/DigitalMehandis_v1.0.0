"use client";
import Link from "next/link";
import { Layers, Sun, Moon, ArrowRight } from "lucide-react";
import { useTheme } from "@/components/ThemeProvider";

const LINKS = [
  { label: "Features", href: "/features" },
  { label: "User Guide", href: "/resources/user-guide" },
  { label: "Glossary", href: "/resources/glossary" },
  { label: "FAQs", href: "/resources/faqs" },
  { label: "About", href: "/about" },
  { label: "Contact", href: "/contact" },
];

export function SiteHeader() {
  const { theme, toggle } = useTheme();
  const dark = theme === "dark";
  const hdrBg = dark ? "rgba(9,20,38,0.85)" : "rgba(255,255,255,0.88)";
  const bdr = dark ? "rgba(255,255,255,0.10)" : "rgba(9,20,38,0.10)";
  const pri = dark ? "#ffffff" : "#091426";
  const muted = dark ? "rgba(255,255,255,0.60)" : "rgba(9,20,38,0.60)";

  return (
    <header
      className="sticky top-0 z-50 border-b"
      style={{ background: hdrBg, backdropFilter: "blur(16px)", WebkitBackdropFilter: "blur(16px)", borderColor: bdr }}
    >
      <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-3 shrink-0">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: "rgba(235,105,5,0.9)", boxShadow: "0 0 16px rgba(235,105,5,0.35)" }}
          >
            <Layers size={16} className="text-white" />
          </div>
          <div>
            <span className="font-bold text-sm" style={{ color: pri }}>Digital Mehandis</span>
            <span className="hidden sm:inline text-xs ml-2" style={{ color: muted }}>
              Quantity Surveying &amp; Cost Management
            </span>
          </div>
        </Link>

        <nav className="hidden lg:flex items-center gap-6">
          {LINKS.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className="text-sm font-medium transition-colors hover:text-[#eb6905]"
              style={{ color: muted }}
            >
              {l.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-3 shrink-0">
          <button
            onClick={toggle}
            aria-label="Toggle theme"
            className="w-9 h-9 rounded-lg flex items-center justify-center transition-all border"
            style={{ background: dark ? "rgba(255,255,255,0.05)" : "rgba(9,20,38,0.04)", borderColor: bdr, color: muted }}
          >
            {dark ? <Sun size={15} /> : <Moon size={15} />}
          </button>
          <Link href="/auth/login" className="text-sm font-semibold px-3 py-2 transition-colors hover:text-[#eb6905]" style={{ color: muted }}>
            Sign In
          </Link>
          <Link
            href="/auth/register"
            className="text-sm font-semibold text-white px-4 py-2 rounded-lg flex items-center gap-1.5 transition-all hover:scale-[1.03]"
            style={{ background: "#eb6905", boxShadow: "0 0 20px rgba(235,105,5,0.3)" }}
          >
            Get Started <ArrowRight size={14} />
          </Link>
        </div>
      </div>
    </header>
  );
}
