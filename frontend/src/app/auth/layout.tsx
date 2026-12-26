"use client";
import Link from "next/link";
import { Layers, Sun, Moon } from "lucide-react";
import { useTheme } from "@/components/ThemeProvider";
import { SiteHeader } from "@/components/SiteHeader";


export default function AuthLayout({ children }: { children: React.ReactNode }) {
  const { theme, toggle } = useTheme();
  const dark = theme === "dark";

  const pageBg    = dark ? "linear-gradient(135deg, #0a1628 0%, #0f2040 40%, #1a1a2e 100%)" : "linear-gradient(135deg, #f0f4f8 0%, #e2eaf4 40%, #dce6f0 100%)";
  const glassBdr  = dark ? "rgba(255,255,255,0.10)"  : "rgba(9,20,38,0.10)";
  const textPri   = dark ? "#ffffff"                 : "#091426";
  const textFaint = dark ? "rgba(255,255,255,0.35)"  : "rgba(9,20,38,0.40)";
  const divider   = dark ? "rgba(255,255,255,0.08)"  : "rgba(9,20,38,0.08)";

  return (
    <div className="min-h-screen flex flex-col font-sans" style={{ background: pageBg }}>

      {/* ── Header ── */}
      <SiteHeader />

      {/* ── Page content ── */}
      <main className="flex-1 flex items-center justify-center py-12 px-4">
        {children}
      </main>

      {/* ── Footer ── */}
      <footer className="border-t"
        style={{ background: dark ? "rgba(0,0,0,0.3)" : "rgba(9,20,38,0.06)", backdropFilter: "blur(8px)", borderColor: divider }}>
        <div className="max-w-6xl mx-auto px-6 py-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs" style={{ color: textFaint }}>
          <div className="flex items-center gap-2">
            <div className="w-5 h-5 rounded flex items-center justify-center" style={{ background: "rgba(235,105,5,0.8)" }}>
              <Layers size={11} className="text-white" />
            </div>
            <span style={{ color: textPri }} className="font-semibold">Digital Mehandis</span>
            <span>· Quantity takeoff, BOQ &amp; bar bending schedules</span>
          </div>
          <div className="flex items-center gap-5">
            <Link href="/" className="hover:text-orange-400 transition-colors">Home</Link>
            <Link href="/contact" className="hover:text-orange-400 transition-colors">Contact</Link>
            <button onClick={toggle} className="flex items-center gap-1.5 hover:text-orange-400 transition-colors">
              {dark ? <Sun size={12} /> : <Moon size={12} />} {dark ? "Light" : "Dark"}
            </button>
            <span className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-green-400 inline-block" /> System Online
            </span>
          </div>
        </div>
      </footer>

    </div>
  );
}
