"use client";

/**
 * Structural beam detailing panel (clean-room POC).
 * The backend is authoritative for quantities: this component only sends
 * validated beam input to the API and renders the returned typed drawing
 * primitives as real SVG elements (no HTML injection of drawing content).
 * Saving creates BBS bars; QS review still happens via the existing
 * Sync-to-Suggestions flow. See docs/ET_STRUCTURAL_REVIEW.md.
 */
import { useState } from "react";
import { api } from "@/lib/api";
import type { BeamDetailing as BeamDetailingResult, BeamDetailingRequest, DrawingPrimitive, Section } from "@/types";
import { Calculator, Download, Save, TriangleAlert } from "lucide-react";

const DIAMETERS = [6, 8, 10, 12, 16, 20, 25, 32];

const EMPTY: BeamDetailingRequest = {
  member_name: "B1",
  clear_span_m: 4.0,
  width_mm: 250,
  depth_mm: 500,
  cover_mm: 40,
  bottom_bar_diameter_mm: 16,
  bottom_bar_count: 4,
  top_bar_diameter_mm: 12,
  top_bar_count: 2,
  stirrup_diameter_mm: 8,
  stirrup_spacing_mm: 200,
  standard: "EBCS_3",
};

const ROLE_STYLE: Record<string, { fill?: string; stroke: string; strokeWidth: number }> = {
  BEAM: { fill: "#f1f5f9", stroke: "#334155", strokeWidth: 1.5 },
  LONGITUDINAL: { fill: "none", stroke: "#b91c1c", strokeWidth: 2.5 },
  STIRRUP: { fill: "none", stroke: "#2563eb", strokeWidth: 1.5 },
  ANNOTATION: { fill: "none", stroke: "#94a3b8", strokeWidth: 1 },
};

function DrawingPrimitiveEl({ p }: { p: DrawingPrimitive }) {
  const style = ROLE_STYLE[p.role ?? "ANNOTATION"] ?? ROLE_STYLE.ANNOTATION;
  if (p.type === "rect" && p.x2 != null && p.y2 != null) {
    return (
      <rect
        x={Math.min(p.x1, p.x2)}
        y={Math.min(p.y1, p.y2)}
        width={Math.abs(p.x2 - p.x1)}
        height={Math.abs(p.y2 - p.y1)}
        fill={style.fill}
        stroke={style.stroke}
        strokeWidth={style.strokeWidth}
      />
    );
  }
  if (p.type === "line" && p.x2 != null && p.y2 != null) {
    return <line x1={p.x1} y1={p.y1} x2={p.x2} y2={p.y2} stroke={style.stroke} strokeWidth={style.strokeWidth} />;
  }
  if (p.type === "text" && p.text) {
    // Long labels (titles) are start-anchored at the margin; short dimension
    // labels carry their centre position in x1 from the backend.
    const anchor = p.text.length > 40 ? "start" : "middle";
    return (
      <text x={p.x1} y={p.y1} textAnchor={anchor} fontSize={12} fill="#475569">
        {p.text}
      </text>
    );
  }
  return null;
}

interface Props {
  projectId: string;
  section: Section;
  onSaved: () => void | Promise<void>;
}

export default function BeamDetailing({ projectId, section, onSaved }: Props) {
  const [form, setForm] = useState<BeamDetailingRequest>(EMPTY);
  const [beam, setBeam] = useState<BeamDetailingResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  function upd(field: keyof BeamDetailingRequest, value: unknown) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  function apiError(e: unknown): string {
    const detail = (e as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d) => (d as { msg?: string })?.msg ?? "Invalid input").join("; ");
    return "Request failed — check the beam inputs and try again.";
  }

  async function calculate() {
    setBusy(true);
    setError(null);
    setSavedMsg(null);
    try {
      const { data } = await api.post(`/projects/${projectId}/bbs/beam-detailing/preview`, {
        ...form,
        section,
      });
      setBeam(data);
    } catch (e) {
      setBeam(null);
      setError(apiError(e));
    } finally {
      setBusy(false);
    }
  }

  async function saveToBbs() {
    setBusy(true);
    setError(null);
    try {
      const { data } = await api.post(`/projects/${projectId}/bbs/beam-detailing`, {
        ...form,
        section,
      });
      setBeam(data.beam);
      setSavedMsg(`✓ ${data.message}. Use “Sync to Suggestions” above for QS review.`);
      await onSaved();
    } catch (e) {
      setError(apiError(e));
    } finally {
      setBusy(false);
    }
  }

  function downloadDxf() {
    if (!beam) return;
    const url = URL.createObjectURL(new Blob([beam.dxf_content], { type: "text/plain" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `${beam.member_name.replace(/[^A-Za-z0-9_-]/g, "_")}-detailing.dxf`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const num = (field: keyof BeamDetailingRequest) => (e: React.ChangeEvent<HTMLInputElement>) =>
    upd(field, e.target.value === "" ? 0 : Number(e.target.value));

  return (
    <div className="card space-y-4">
      <div>
        <h3 className="font-semibold text-on-surface">Beam Detailing — Structural</h3>
        <p className="text-xs text-on-surface-variant mt-1">
          Preliminary quantity detailing from validated beam input. Calculated on the server,
          saved as BBS bars, then sent to QS review via Sync to Suggestions. Not a structural
          design check — verify laps, anchorage and code compliance before use.
        </p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Beam Mark</label>
          <input className="input" value={form.member_name} onChange={(e) => upd("member_name", e.target.value)} required />
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Clear Span (m)</label>
          <input type="number" step="0.01" min={0} className="input" value={form.clear_span_m} onChange={num("clear_span_m")} />
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Width b (mm)</label>
          <input type="number" min={0} className="input" value={form.width_mm} onChange={num("width_mm")} />
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Depth h (mm)</label>
          <input type="number" min={0} className="input" value={form.depth_mm} onChange={num("depth_mm")} />
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Cover (mm)</label>
          <input type="number" min={0} className="input" value={form.cover_mm} onChange={num("cover_mm")} />
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Bottom Bars</label>
          <div className="flex gap-2">
            <select className="input" value={form.bottom_bar_diameter_mm} onChange={(e) => upd("bottom_bar_diameter_mm", parseInt(e.target.value))}>
              {DIAMETERS.map((d) => <option key={d} value={d}>Ø{d}</option>)}
            </select>
            <input type="number" min={1} max={12} className="input w-20" value={form.bottom_bar_count} onChange={num("bottom_bar_count")} aria-label="Bottom bar count" />
          </div>
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Top Bars</label>
          <div className="flex gap-2">
            <select className="input" value={form.top_bar_diameter_mm} onChange={(e) => upd("top_bar_diameter_mm", parseInt(e.target.value))}>
              {DIAMETERS.map((d) => <option key={d} value={d}>Ø{d}</option>)}
            </select>
            <input type="number" min={0} max={12} className="input w-20" value={form.top_bar_count} onChange={num("top_bar_count")} aria-label="Top bar count" />
          </div>
        </div>
        <div>
          <label className="block text-label-caps text-on-surface-variant mb-1">Links Ø / Spacing</label>
          <div className="flex gap-2">
            <select className="input" value={form.stirrup_diameter_mm} onChange={(e) => upd("stirrup_diameter_mm", parseInt(e.target.value))}>
              {DIAMETERS.map((d) => <option key={d} value={d}>Ø{d}</option>)}
            </select>
            <input type="number" min={1} className="input w-24" value={form.stirrup_spacing_mm} onChange={num("stirrup_spacing_mm")} aria-label="Link spacing in millimetres" />
          </div>
        </div>
      </div>

      {error && (
        <p className="text-sm px-3 py-2 rounded-lg bg-red-50 text-red-700">{error}</p>
      )}
      {savedMsg && (
        <p className="text-sm px-3 py-2 rounded-lg bg-green-50 text-green-700">{savedMsg}</p>
      )}

      <div className="flex justify-end gap-2">
        <button type="button" className="btn-secondary flex items-center gap-2" onClick={calculate} disabled={busy}>
          <Calculator size={14} /> {busy ? "Calculating…" : "Calculate Beam"}
        </button>
        <button type="button" className="btn-secondary flex items-center gap-2 disabled:opacity-40" onClick={downloadDxf} disabled={!beam || busy}>
          <Download size={14} /> DXF
        </button>
        <button type="button" className="btn-primary flex items-center gap-2 disabled:opacity-40" onClick={saveToBbs} disabled={!beam || busy}>
          <Save size={15} /> Save to BBS
        </button>
      </div>

      {beam && (
        <div className="space-y-4">
          {beam.warnings.length > 0 && (
            <div className="space-y-1">
              {beam.warnings.map((w, i) => (
                <p key={i} className="text-xs px-3 py-2 rounded-lg bg-amber-50 text-amber-800 flex items-center gap-2">
                  <TriangleAlert size={13} className="shrink-0" /> {w}
                </p>
              ))}
            </div>
          )}

          <svg
            viewBox={`0 0 ${beam.drawing.width} ${beam.drawing.height}`}
            className="w-full h-auto bg-white border border-outline-variant rounded-lg"
            role="img"
            aria-label={`Schematic elevation of beam ${beam.member_name}`}
          >
            {beam.drawing.primitives.map((p, i) => (
              <DrawingPrimitiveEl key={i} p={p} />
            ))}
          </svg>

          <div className="overflow-x-auto">
            <table className="data-table text-xs">
              <thead>
                <tr>
                  <th>Role</th>
                  <th className="num">Ø mm</th>
                  <th className="num">Qty</th>
                  <th>Shape</th>
                  <th className="num">Cut (m)</th>
                  <th className="num">Wt/unit (kg)</th>
                  <th className="num">Total (kg)</th>
                  <th className="num">Lap (mm)</th>
                </tr>
              </thead>
              <tbody>
                {beam.lines.map((line, i) => (
                  <tr key={i}>
                    <td className="font-semibold">{line.role}</td>
                    <td className="num">Ø{line.bar_diameter_mm}</td>
                    <td className="num">{line.quantity}</td>
                    <td className="text-on-surface-variant">{line.bar_shape.replace("_", " ")}</td>
                    <td className="num">{line.cutting_length_m.toFixed(3)}</td>
                    <td className="num">{line.weight_per_unit_kg.toFixed(3)}</td>
                    <td className="num font-bold">{line.total_weight_kg.toFixed(3)}</td>
                    <td className="num">{line.lap_length_mm ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr>
                  <td colSpan={6} className="text-right font-bold text-xs uppercase">Total preliminary weight</td>
                  <td className="num font-bold text-accent">{beam.total_weight_kg.toFixed(3)} kg</td>
                  <td />
                </tr>
              </tfoot>
            </table>
          </div>
          <p className="text-xs text-on-surface-variant">{beam.disclaimer}</p>
        </div>
      )}
    </div>
  );
}
