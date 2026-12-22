"use client";

/**
 * Building 3D — Structural coordination preview (clean-room v1).
 * A rotatable schematic frame (columns/beams/slabs) generated from the
 * inputs on this page. It is a VIEW over the model: like ET Detail's own
 * 3D, it never changes BBS/BOQ quantities — those stay authoritative in
 * Take-off, Bar Schedule (BBS), and QS-reviewed suggestions.
 */
import { useMemo, useRef, useState } from "react";
import {
  generateStructuralModel,
  buildFaces,
  summarizeModel,
  type StructuralModelParams,
} from "@/lib/structural3d";
import { RotateCcw, Box, TriangleAlert } from "lucide-react";

const VIEW_W = 880;
const VIEW_H = 540;
const DEFAULT_VIEW = { azimuth: -38, elevation: 28, zoom: 1 };

const DEFAULTS: StructuralModelParams = {
  baysX: 3,
  baysY: 2,
  floors: 3,
  baySpacingX_m: 4,
  baySpacingY_m: 4,
  floorHeight_m: 3.2,
  columnSize_mm: 300,
  beamWidth_mm: 250,
  beamDepth_mm: 500,
  slabThickness_mm: 150,
  showColumns: true,
  showBeams: true,
  showSlabs: true,
};

const COLUMN_SIZES = [250, 300, 350, 400, 500];
const BEAM_WIDTHS = [200, 250, 300, 350];
const BEAM_DEPTHS = [400, 500, 600, 700];
const SLAB_THICKNESSES = [120, 150, 180, 200, 250];

export default function Structural3DPage() {
  const [params, setParams] = useState<StructuralModelParams>(DEFAULTS);
  const [view, setView] = useState(DEFAULT_VIEW);
  const dragRef = useRef<{ x: number; y: number } | null>(null);

  const elements = useMemo(() => generateStructuralModel(params), [params]);
  const faces = useMemo(
    () => buildFaces(elements, view.azimuth, view.elevation),
    [elements, view.azimuth, view.elevation],
  );
  const summary = useMemo(() => summarizeModel(elements), [elements]);

  // Fit projected faces into the viewBox (y-up model space → SVG y-down).
  const fitted = useMemo(() => {
    if (faces.length === 0) return [];
    const pts = faces.flatMap((f) => f.points);
    const xs = pts.map((p) => p.x);
    const ys = pts.map((p) => p.y);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const w = Math.max(maxX - minX, 0.001);
    const h = Math.max(maxY - minY, 0.001);
    const scale = Math.min((VIEW_W - 48) / w, (VIEW_H - 48) / h) * view.zoom;
    const midX = (minX + maxX) / 2;
    const midY = (minY + maxY) / 2;
    return faces.map((f) => ({
      ...f,
      svgPoints: f.points
        .map((p) => `${((p.x - midX) * scale + VIEW_W / 2).toFixed(1)},${(VIEW_H / 2 - (p.y - midY) * scale).toFixed(1)}`)
        .join(" "),
    }));
  }, [faces, view.zoom]);

  function upd(field: keyof StructuralModelParams, value: number | boolean) {
    setParams((p) => ({ ...p, [field]: value }));
  }

  function onPointerDown(e: React.PointerEvent<HTMLDivElement>) {
    dragRef.current = { x: e.clientX, y: e.clientY };
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function onPointerMove(e: React.PointerEvent<HTMLDivElement>) {
    if (!dragRef.current) return;
    const dx = e.clientX - dragRef.current.x;
    const dy = e.clientY - dragRef.current.y;
    dragRef.current = { x: e.clientX, y: e.clientY };
    setView((v) => ({
      ...v,
      azimuth: v.azimuth + dx * 0.45,
      elevation: Math.max(-5, Math.min(85, v.elevation + dy * 0.35)),
    }));
  }
  function endDrag() {
    dragRef.current = null;
  }

  const numField = (
    label: string,
    field: keyof StructuralModelParams,
    step: number,
  ) => (
    <div key={field}>
      <label className="block text-label-caps text-on-surface-variant mb-1">{label}</label>
      <input
        type="number"
        step={step}
        min={0}
        className="input"
        value={String(params[field])}
        onChange={(e) => upd(field, e.target.value === "" ? 0 : Number(e.target.value))}
      />
    </div>
  );

  const selectField = (
    label: string,
    field: keyof StructuralModelParams,
    options: number[],
    suffix: string,
  ) => (
    <div key={field}>
      <label className="block text-label-caps text-on-surface-variant mb-1">{label}</label>
      <select
        className="input"
        value={String(params[field])}
        onChange={(e) => upd(field, parseInt(e.target.value))}
      >
        {options.map((o) => (
          <option key={o} value={o}>{o} {suffix}</option>
        ))}
      </select>
    </div>
  );

  const toggle = (label: string, field: "showColumns" | "showBeams" | "showSlabs", swatch: string) => (
    <label key={field} className="flex items-center gap-2 text-sm cursor-pointer">
      <input
        type="checkbox"
        checked={params[field]}
        onChange={(e) => upd(field, e.target.checked)}
        className="h-4 w-4"
      />
      <span className="inline-block h-3 w-3 rounded-sm border border-outline-variant" style={{ background: swatch }} />
      {label}
    </label>
  );

  const viewButton = (label: string, azimuth: number, elevation: number) => (
    <button
      type="button"
      className="btn-secondary text-xs px-3 py-1.5"
      onClick={() => setView((v) => ({ ...v, azimuth, elevation }))}
    >
      {label}
    </button>
  );

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 p-6 space-y-5 max-w-7xl mx-auto w-full overflow-auto">
        <div className="flex items-center gap-3 flex-wrap">
          <h2 className="text-title-sm text-on-surface">Building 3D — Structural</h2>
          <span className="chip chip-draft">Coordination preview</span>
        </div>

        <p className="text-sm text-on-surface-variant flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
          <TriangleAlert size={15} className="shrink-0 mt-0.5 text-amber-600" />
          <span>
            Schematic frame generated from the inputs below — **preview only**. This view never
            changes your BOQ or Bar Schedule quantities: those stay authoritative in Take-off,
            Bar Schedule (BBS), and QS-reviewed suggestions. Stairs and reinforcement-in-3D come in later versions.
          </span>
        </p>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-5 items-start">
          {/* Controls */}
          <div className="card space-y-4">
            <h3 className="font-semibold text-on-surface">Building Inputs</h3>
            <div className="grid grid-cols-3 gap-3">
              {selectField("Bays (X)", "baysX", [1, 2, 3, 4, 5, 6], "")}
              {selectField("Bays (Y)", "baysY", [1, 2, 3, 4, 5, 6], "")}
              {selectField("Floors", "floors", [1, 2, 3, 4, 5, 6, 8, 10], "")}
            </div>
            <div className="grid grid-cols-3 gap-3">
              {numField("Bay X (m)", "baySpacingX_m", 0.1)}
              {numField("Bay Y (m)", "baySpacingY_m", 0.1)}
              {numField("Floor ht (m)", "floorHeight_m", 0.1)}
            </div>
            <div className="grid grid-cols-2 gap-3">
              {selectField("Column", "columnSize_mm", COLUMN_SIZES, "mm sq")}
              {selectField("Slab", "slabThickness_mm", SLAB_THICKNESSES, "mm")}
              {selectField("Beam width", "beamWidth_mm", BEAM_WIDTHS, "mm")}
              {selectField("Beam depth", "beamDepth_mm", BEAM_DEPTHS, "mm")}
            </div>

            <div className="border-t border-outline-variant pt-3 space-y-2">
              <p className="text-label-caps text-on-surface-variant">Show elements</p>
              {toggle("Columns", "showColumns", "rgb(37,99,235)")}
              {toggle("Beams", "showBeams", "rgb(217,119,6)")}
              {toggle("Slabs", "showSlabs", "rgb(148,163,184)")}
            </div>

            <div className="border-t border-outline-variant pt-3 space-y-3">
              <p className="text-label-caps text-on-surface-variant">View</p>
              <div className="flex flex-wrap gap-2">
                {viewButton("Isometric", DEFAULT_VIEW.azimuth, DEFAULT_VIEW.elevation)}
                {viewButton("Front", -90, 8)}
                {viewButton("Side", 0, 8)}
                {viewButton("Top", -38, 80)}
                <button
                  type="button"
                  className="btn-secondary text-xs px-3 py-1.5 flex items-center gap-1"
                  onClick={() => setView(DEFAULT_VIEW)}
                >
                  <RotateCcw size={12} /> Reset
                </button>
              </div>
              <div>
                <label className="block text-label-caps text-on-surface-variant mb-1">
                  Zoom: {Math.round(view.zoom * 100)}%
                </label>
                <input
                  type="range"
                  min={0.6}
                  max={1.8}
                  step={0.05}
                  value={view.zoom}
                  onChange={(e) => setView((v) => ({ ...v, zoom: Number(e.target.value) }))}
                  className="w-full"
                />
              </div>
              <p className="text-xs text-on-surface-variant">
                Drag the model to rotate. Azimuth {Math.round(((view.azimuth % 360) + 360) % 360)}° · Elevation {Math.round(view.elevation)}°
              </p>
            </div>
          </div>

          {/* 3D canvas + summary */}
          <div className="lg:col-span-3 space-y-4">
            <div className="panel overflow-hidden">
              <div
                className="bg-slate-50 cursor-grab active:cursor-grabbing touch-none select-none"
                onPointerDown={onPointerDown}
                onPointerMove={onPointerMove}
                onPointerUp={endDrag}
                onPointerCancel={endDrag}
              >
                <svg
                  viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
                  className="w-full h-auto"
                  role="img"
                  aria-label="Rotatable schematic 3D structural frame: columns, beams and slabs"
                >
                  {fitted.map((f, i) => (
                    <polygon
                      key={`${f.elementId}-${i}`}
                      points={f.svgPoints}
                      fill={f.fill}
                      stroke="rgba(15,23,42,0.35)"
                      strokeWidth={0.7}
                    >
                      <title>{f.label}</title>
                    </polygon>
                  ))}
                  {fitted.length === 0 && (
                    <text x={VIEW_W / 2} y={VIEW_H / 2} textAnchor="middle" fontSize={16} fill="#64748b">
                      No elements selected — tick Columns, Beams, or Slabs.
                    </text>
                  )}
                </svg>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div className="card py-3 text-center">
                <p className="text-label-caps text-on-surface-variant">Columns</p>
                <p className="font-bold text-on-surface">{summary.columns}</p>
                <p className="text-xs text-on-surface-variant">{summary.totalColumnHeight_m.toFixed(1)} m total height</p>
              </div>
              <div className="card py-3 text-center">
                <p className="text-label-caps text-on-surface-variant">Beams</p>
                <p className="font-bold text-on-surface">{summary.beams}</p>
                <p className="text-xs text-on-surface-variant">{summary.totalBeamLength_m.toFixed(1)} m total length</p>
              </div>
              <div className="card py-3 text-center">
                <p className="text-label-caps text-on-surface-variant">Slab panels</p>
                <p className="font-bold text-on-surface">{summary.slabs}</p>
                <p className="text-xs text-on-surface-variant">{summary.totalSlabArea_m2.toFixed(1)} m² total area</p>
              </div>
              <div className="card py-3 text-center">
                <p className="text-label-caps text-on-surface-variant">Storeys</p>
                <p className="font-bold text-on-surface flex items-center justify-center gap-1">
                  <Box size={15} /> {params.floors}
                </p>
                <p className="text-xs text-on-surface-variant">
                  {(params.floors * params.floorHeight_m).toFixed(1)} m overall height
                </p>
              </div>
            </div>

            <p className="text-xs text-on-surface-variant">
              Hover any member to see its label. This schematic uses the same shared building
              geometry Architectural and Structural both reference (grids, bays, levels) — as the
              shared element model lands, this view will be driven by the project's real captured
              elements instead of page inputs, and per-member previews (beam/column/stair) will
              link to their BBS/detailing records. Quantities for BOQ and pricing continue to come
              only from reviewed Take-off and Bar Schedule entries.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
