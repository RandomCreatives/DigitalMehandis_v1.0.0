"use client";
import Link from "next/link";
import { Layers, Sun, Moon, ArrowRight } from "lucide-react";
import { useTheme } from "@/components/ThemeProvider";
import { NavDropdown } from "@/components/NavDropdown";
import {
  NAV_PRODUCT_GROUPS,
  NAV_SOLUTIONS_GROUPS,
  NAV_RESOURCES_GROUPS,
} from "@/lib/site-content";

/**
 * The single global header used on every public page (landing, auth,
 * marketing and resource pages) so the full Product / Solutions /
 * Resources navigation is reachable from anywhere without returning
 * to the home page first.
 */
export function SiteHeader() {
  const { theme, toggle } = useTheme();
  const dark = theme === "dark";
  const hdrBg = dark ? "rgba(9,20,38,0.85)" : "rgba(255,255,255,0.90)";
  const bdr = dark ? "rgba(255,255,255,0.10)" : "rgba(9,20,38,0.10)";
  const pri = dark ? "#ffffff" : "#091426";
  const muted = dark ? "rgba(255,255,255,0.60)" : "rgba(9,20,38,0.60)";

  return (
    <header
      className="sticky top-0 z-50 border-b"
      style={{ background: hdrBg, backdropFilter: "blur(16px)", WebkitBackdropFilter: "blur(16px)", borderColor: bdr }}
    >
      <div className="max-w-[1440px] mx-auto px-4 md:px-6 py-3.5 flex items-center justify-between gap-4">
        {/* Brand */}
        <Link href="/" className="flex items-center gap-3 shrink-0">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
            style={{ background: "rgba(235,105,5,0.9)", boxShadow: "0 0 16px rgba(235,105,5,0.35)" }}
          >
            <Layers size={16} className="text-white" />
          </div>
          <div className="flex items-baseline gap-2 min-w-0">
            <span className="font-bold text-sm whitespace-nowrap" style={{ color: pri }}>Digital Mehandis</span>
            <span className="hidden 2xl:inline text-xs whitespace-nowrap" style={{ color: muted }}>
              Quantity Surveying &amp; Cost Management
            </span>
          </div>
        </Link>

        {/* Global navigation — identical on every public page */}
        <nav className="hidden lg:flex items-center gap-7 xl:gap-9">
          <NavDropdown label="Product" groups={NAV_PRODUCT_GROUPS} />
          <NavDropdown label="Solutions" groups={NAV_SOLUTIONS_GROUPS} />
          <NavDropdown label="Resources" groups={NAV_RESOURCES_GROUPS} />
          <Link
            href="/contact"
            className="text-sm font-medium whitespace-nowrap transition-colors hover:text-[#eb6905]"
            style={{ color: muted }}
          >
            Contact Us
          </Link>
        </nav>

        {/* Actions */}
        <div className="flex items-center gap-2.5 md:gap-3 shrink-0">
          <button
            onClick={toggle}
            aria-label="Toggle theme"
            className="w-9 h-9 rounded-lg flex items-center justify-center transition-all border shrink-0"
            style={{ background: dark ? "rgba(255,255,255,0.05)" : "rgba(9,20,38,0.04)", borderColor: bdr, color: muted }}
          >
            {dark ? <Sun size={15} /> : <Moon size={15} />}
          </button>
          <Link
            href="/auth/login"
            className="hidden sm:block text-sm font-semibold px-2.5 py-2 whitespace-nowrap transition-colors hover:text-[#eb6905]"
            style={{ color: muted }}
          >
            Sign In
          </Link>
          <Link
            href="/auth/register"
            className="text-sm font-semibold text-white px-4 py-2 rounded-lg inline-flex items-center gap-1.5 whitespace-nowrap transition-all hover:scale-[1.03]"
            style={{ background: "#eb6905", boxShadow: "0 0 20px rgba(235,105,5,0.3)" }}
          >
            Get Started <ArrowRight size={14} />
          </Link>
        </div>
      </div>
    </header>
  );
}
