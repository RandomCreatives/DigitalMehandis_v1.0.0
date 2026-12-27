"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import {
  X, Plus, Minus, Maximize2, Layers, Loader2, Info, MousePointer2,
} from "lucide-react";

interface CadViewerProps {
  projectId: string;
  drawingId: string;
  drawingName: string;
  onClose: () => void;
}

interface LayerMeta {
  name: string;
  count: number;
}

interface SelectedInfo {
  eid: string;
  type: string;
  layer: string;
  handle?: string;
  text?: string;
}

const HIGHLIGHT_STROKE = "#ea580c";

export default function CadViewer({ projectId, drawingId, drawingName, onClose }: CadViewerProps) {
  const [svgHtml, setSvgHtml] = useState<string | null>(null);
  const [layers, setLayers] = useState<LayerMeta[]>([]);
  const [entityCount, setEntityCount] = useState(0);
  const [hiddenLayers, setHiddenLayers] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<SelectedInfo | null>(null);
  const [transform, setTransform] = useState({ k: 1, x: 0, y: 0 });

  const viewportRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<{ startX: number; startY: number; moved: number } | null>(null);
  const highlightedRef = useRef<SVGElement | null>(null);

  // ── Load SVG rendered from stored DXF entities ──
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const { data } = await api.get(
          `/projects/${projectId}/drawings/${drawingId}/viewer-svg`
        );
        if (cancelled) return;
        setSvgHtml(data.svg);
        setLayers(data.meta?.layers ?? []);
        setEntityCount(data.meta?.entity_count ?? 0);
      } catch (err) {
        if (cancelled) return;
        const detail =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
        setError(detail || "Could not load this drawing in CAD 1.0. Process the drawing first, or open PDFs in the measurement viewer.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [projectId, drawingId]);

  // ── Layer visibility ──
  useEffect(() => {
    if (!svgHtml || !viewportRef.current) return;
    viewportRef.current
      .querySelectorAll<SVGGElement>("g[data-layer]")
      .forEach((g) => {
        g.style.display = hiddenLayers.has(g.dataset.layer || "") ? "none" : "";
      });
  }, [svgHtml, hiddenLayers]);

  const zoomAt = useCallback((cx: number, cy: number, factor: number) => {
    setTransform((t) => {
      const k = Math.min(60, Math.max(0.05, t.k * factor));
      const f = k / t.k;
      return { k, x: cx - (cx - t.x) * f, y: cy - (cy - t.y) * f };
    });
  }, []);

  const zoomCenter = useCallback((factor: number) => {
    const rect = viewportRef.current?.getBoundingClientRect();
    if (!rect) return;
    zoomAt(rect.width / 2, rect.height / 2, factor);
  }, [zoomAt]);

  // ── Wheel zoom (non-passive so the page behind doesn't scroll) ──
  useEffect(() => {
    const el = viewportRef.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const rect = el.getBoundingClientRect();
      zoomAt(e.clientX - rect.left, e.clientY - rect.top, e.deltaY < 0 ? 1.12 : 1 / 1.12);
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [zoomAt]);

  // ── Pan (pointer drag) ──
  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    (e.currentTarget as HTMLDivElement).setPointerCapture(e.pointerId);
    dragRef.current = { startX: e.clientX, startY: e.clientY, moved: 0 };
  };
  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d) return;
    const dx = e.clientX - d.startX;
    const dy = e.clientY - d.startY;
    d.moved = Math.max(d.moved, Math.abs(dx) + Math.abs(dy));
    d.startX = e.clientX;
    d.startY = e.clientY;
    setTransform((t) => ({ ...t, x: t.x + dx, y: t.y + dy }));
  };
  const onPointerUp = () => {
    dragRef.current = null;
  };

  // ── Click element → highlight + info (ignored right after a pan-drag) ──
  const onViewportClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (dragRef.current && dragRef.current.moved > 4) return;
    const target = e.target as Element;
    const el = target.closest?.("[data-eid]") as SVGElement | null;

    if (highlightedRef.current) {
      highlightedRef.current.style.stroke = "";
      highlightedRef.current.style.fill = "";
      highlightedRef.current = null;
    }
    if (!el) {
      setSelected(null);
      return;
    }
    el.style.stroke = HIGHLIGHT_STROKE;
    if (el.tagName.toLowerCase() === "text") el.style.fill = HIGHLIGHT_STROKE;
    highlightedRef.current = el;
    setSelected({
      eid: el.dataset.eid || "",
      type: el.dataset.type || "—",
      layer: el.dataset.layer || "—",
      handle: el.dataset.handle || undefined,
      text: el.dataset.text || undefined,
    });
  };

  function toggleLayer(name: string) {
    setHiddenLayers((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  }

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-[#f7f9fb]">
      {/* ── Header ── */}
      <div className="flex items-center justify-between px-4 py-2 bg-[#091426] text-white shrink-0">
        <div className="min-w-0">
          <div className="font-semibold text-sm truncate">
            CAD 1.0 — {drawingName}
          </div>
          <div className="text-[11px] text-white/60">
            {entityCount > 0 ? `${entityCount.toLocaleString()} entities · ${layers.length} layers` : "In-browser CAD viewer"}
          </div>
        </div>
        <div className="flex items-center gap-1">
          <button onClick={() => zoomCenter(1.25)} className="p-1.5 rounded hover:bg-white/10" aria-label="Zoom in">
            <Plus size={16} />
          </button>
          <button onClick={() => zoomCenter(1 / 1.25)} className="p-1.5 rounded hover:bg-white/10" aria-label="Zoom out">
            <Minus size={16} />
          </button>
          <button onClick={() => setTransform({ k: 1, x: 0, y: 0 })} className="p-1.5 rounded hover:bg-white/10" aria-label="Reset view">
            <Maximize2 size={15} />
          </button>
          <button onClick={onClose} className="p-1.5 rounded hover:bg-white/10 ml-1" aria-label="Close viewer">
            <X size={17} />
          </button>
        </div>
      </div>

      <div className="flex flex-1 min-h-0">
        {/* ── Layers panel ── */}
        <aside className="w-60 shrink-0 bg-white border-r border-outline-variant overflow-y-auto p-3 hidden md:block">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-on-surface-variant mb-2">
            <Layers size={13} /> Layers
          </div>
          {layers.length === 0 ? (
            <p className="text-xs text-on-surface-variant">No layer data.</p>
          ) : (
            <ul className="space-y-1">
              {layers.map((l) => (
                <li key={l.name} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={!hiddenLayers.has(l.name)}
                    onChange={() => toggleLayer(l.name)}
                    className="accent-[#091426]"
                  />
                  <span className="flex-1 truncate" title={l.name}>{l.name}</span>
                  <span className="text-[11px] text-on-surface-variant">{l.count.toLocaleString()}</span>
                </li>
              ))}
            </ul>
          )}
          <p className="text-[11px] text-on-surface-variant mt-4 leading-relaxed">
            Rendered from the drawing&apos;s stored DXF entities. PDF drawings open in the measurement viewer (with scale calibration).
          </p>
        </aside>

        {/* ── Viewport ── */}
        <main
          ref={viewportRef}
          className="flex-1 relative overflow-hidden bg-white cursor-grab active:cursor-grabbing touch-none select-none"
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onClick={onViewportClick}
        >
          {loading ? (
            <div className="absolute inset-0 flex items-center justify-center gap-2 text-on-surface-variant">
              <Loader2 size={18} className="animate-spin" /> Rendering drawing…
            </div>
          ) : error ? (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center">
              <Info size={22} className="text-on-surface-variant" />
              <p className="text-sm text-on-surface-variant max-w-md">{error}</p>
              <button onClick={onClose} className="btn-primary px-4 py-1.5 text-sm">Close</button>
            </div>
          ) : (
            <div
              className="absolute top-0 left-0 will-change-transform"
              style={{ transform: `translate(${transform.x}px, ${transform.y}px) scale(${transform.k})`, transformOrigin: "0 0", width: "100%" }}
            >
              <div dangerouslySetInnerHTML={{ __html: svgHtml || "" }} />
            </div>
          )}

          {/* Selected element info */}
          {selected && (
            <div className="absolute right-3 top-3 w-72 card p-3 shadow-lg cursor-auto" onClick={(e) => e.stopPropagation()}>
              <div className="flex items-start justify-between gap-2">
                <div className="text-xs font-semibold uppercase tracking-wide text-on-surface-variant">
                  {selected.type}
                </div>
                <button onClick={() => setSelected(null)} aria-label="Clear selection" className="text-on-surface-variant hover:text-on-surface">
                  <X size={14} />
                </button>
              </div>
              <dl className="mt-2 space-y-1 text-sm">
                <div className="flex justify-between gap-2">
                  <dt className="text-on-surface-variant">Layer</dt>
                  <dd className="font-medium truncate" title={selected.layer}>{selected.layer}</dd>
                </div>
                {selected.handle && (
                  <div className="flex justify-between gap-2">
                    <dt className="text-on-surface-variant">Handle</dt>
                    <dd className="font-mono text-xs">{selected.handle}</dd>
                  </div>
                )}
                {selected.text && (
                  <div>
                    <dt className="text-on-surface-variant">Text</dt>
                    <dd className="font-medium break-words mt-0.5">{selected.text}</dd>
                  </div>
                )}
              </dl>
            </div>
          )}

          <div className="absolute left-3 bottom-3 flex items-center gap-1.5 text-[11px] text-on-surface-variant bg-white/85 border border-outline-variant rounded-full px-3 py-1 pointer-events-none">
            <MousePointer2 size={11} /> Scroll to zoom · Drag to pan · Click an element
          </div>
        </main>
      </div>
    </div>
  );
}
