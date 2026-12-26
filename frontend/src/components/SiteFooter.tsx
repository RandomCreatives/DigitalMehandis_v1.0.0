import Link from "next/link";
import { Layers } from "lucide-react";

const COLUMNS: { heading: string; links: { label: string; href: string; external?: boolean }[] }[] = [
  {
    heading: "Product",
    links: [
      { label: "Federated Data Design", href: "/features/federated-data-design" },
      { label: "BOQ Generation", href: "/features/boq-generation" },
      { label: "Bar Bending Schedule", href: "/features/bar-bending-schedule" },
      { label: "PDF & DXF Drawing Upload", href: "/features/pdf-drawing-upload" },
      { label: "Quantity Take-off", href: "/features/quantity-take-off" },
    ],
  },
  {
    heading: "Resources",
    links: [
      { label: "User Guide", href: "/resources/user-guide" },
      { label: "Glossary", href: "/resources/glossary" },
      { label: "FAQs", href: "/resources/faqs" },
      { label: "Our Philosophy", href: "/philosophy" },
      { label: "About Us", href: "/about" },
      { label: "Contact", href: "/contact" },
    ],
  },
  {
    heading: "Standards",
    links: [
      { label: "EBCS Compliance", href: "/standards/ebcs-compliance" },
      { label: "MoUDC Rates", href: "/standards/moudc-rates" },
      { label: "ASTM A615 Reinforcement", href: "/standards/astm-a615" },
      { label: "Security & Data Privacy", href: "/standards/security-data-privacy" },
      { label: "GNU GPL v3 License", href: "https://github.com/RandomCreatives/DigitalMehandis_v1.0.0", external: true },
    ],
  },
];

export function SiteFooter() {
  return (
    <footer className="bg-[#0a1628] text-white/70">
      <div className="max-w-6xl mx-auto px-6 py-12 grid gap-10 md:grid-cols-4">
        <div>
          <div className="flex items-center gap-2 mb-3">
            <div className="w-7 h-7 rounded-lg flex items-center justify-center" style={{ background: "rgba(235,105,5,0.9)" }}>
              <Layers size={13} className="text-white" />
            </div>
            <span className="font-bold text-sm text-white">Digital Mehandis</span>
          </div>
          <p className="text-xs leading-relaxed text-white/50">
            Quantity surveying and cost management for Ethiopian construction — drawings, take-off, BOQ and BBS in one place.
          </p>
        </div>
        {COLUMNS.map((col) => (
          <div key={col.heading}>
            <p className="text-xs font-semibold uppercase tracking-widest mb-4 text-white/40">{col.heading}</p>
            <ul className="space-y-2.5 text-sm">
              {col.links.map((l) =>
                l.external ? (
                  <li key={l.label}>
                    <a href={l.href} target="_blank" rel="noreferrer" className="hover:text-[#eb6905] transition-colors">
                      {l.label}
                    </a>
                  </li>
                ) : (
                  <li key={l.label}>
                    <Link href={l.href} className="hover:text-[#eb6905] transition-colors">
                      {l.label}
                    </Link>
                  </li>
                )
              )}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-white/10">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between text-xs text-white/40">
          <span>© {new Date().getFullYear()} Digital Mehandis · Free &amp; open source (GPL v3)</span>
          <span className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-green-400 inline-block" /> System Online
          </span>
        </div>
      </div>
    </footer>
  );
}
