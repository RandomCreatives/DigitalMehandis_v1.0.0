"use client";

/**
 * MLightCAD minimal-core DWG viewer (prototype, KB-W16).
 *
 * Read-only embed of @mlightcad/cad-simple-viewer (MIT) with the opt-in
 * LibreDWG converter (@mlightcad/libredwg-converter + libredwg-web,
 * GPL-3.0 — DM itself is GPL-3.0; see public/mlightcad-assets/NOTICE.txt).
 * The DWG file is parsed entirely in the user's browser; our server only
 * delivers the stored file bytes and the static worker/wasm assets
 * (self-hosted under /mlightcad-assets/). No editing surface is exposed:
 * documents open in AcEdOpenMode.Read and export commands are disabled.
 *
 * The component stays mounted after first use (the DocManager singleton
 * binds to this container); closing hides the overlay, reopening reuses
 * the instance and opens the next drawing into it.
 */
import { useEffect, useRef, useState } from "react";
import { X, Loader2, AlertTriangle, Boxes } from "lucide-react";
import { api } from "@/lib/api";

export interface DwgViewerTarget {
  drawingId: string;
  drawingName: string;
}

interface Props {
  projectId: string;
  /** Active drawing to show; null hides the overlay (component stays mounted). */
  target: DwgViewerTarget | null;
  onClose: () => void;
}

// Cache-bust query: worker+wasm are a matched pair per converter release;
// bump ?v= whenever the assets in public/mlightcad-assets/ change.
const ASSET_V = "?v=conv-3.17.6-web-0.10.1";
const WORKER_URLS = {
  mtextRender: `/mlightcad-assets/mtext-renderer-worker.js${ASSET_V}`,
  dwgParser: `/mlightcad-assets/libredwg-parser-worker.js${ASSET_V}`,
};

type Status = "loading-engine" | "parsing" | "ready" | "error";

/** Extract a human-readable detail from an unknown error/event payload. */
function describeEvent(e: any): string {
  try {
    const msg =
      e?.error?.message || e?.message || e?.reason?.message || (typeof e === "string" ? e : "");
    if (msg) return String(msg).slice(0, 300);
    const s = JSON.stringify(e);
    return s && s !== "{}" ? s.slice(0, 300) : "";
  } catch {
    return "";
  }
}

export default function MlightCadViewer({ projectId, target, onClose }: Props) {
  const paneRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const managerRef = useRef<any>(null);
  const registeredRef = useRef(false);
  const openedForRef = useRef<string | null>(null);
  const readyRef = useRef(false);
  const targetRef = useRef<DwgViewerTarget | null>(target);
  targetRef.current = target;

  const [status, setStatus] = useState<Status>("loading-engine");
  const [message, setMessage] = useState<string>("Loading CAD engine…");
  const [error, setError] = useState<string | null>(null);

  async function openTarget(mgr: any, viewer: any, t: DwgViewerTarget) {
    setStatus("parsing");
    setError(null);
    setMessage(`Parsing ${t.drawingName} in your browser…`);

    let buffer: ArrayBuffer;
    try {
      const res = await api.get(
        `/projects/${projectId}/drawings/${t.drawingId}/file`,
        { responseType: "arraybuffer" }
      );
      buffer = res.data as ArrayBuffer;
    } catch (e) {
      console.error("MLightCAD: fetching drawing bytes failed:", e);
      setStatus("error");
      setError(`Failed to load "${t.drawingName}" from the server. ${describeEvent(e)}`);
      return;
    }

    try {
      const mode = viewer?.AcEdOpenMode?.Read ?? 0; // AcEdOpenMode.Read
      const ok = await mgr.openDocument(t.drawingName, buffer, {
        mode,
        progressiveRendering: true,
        circleSides: 50,
        drawNoPlotLayers: false,
      });
      openedForRef.current = t.drawingId;
      if (!ok) {
        setStatus("error");
        setError(
          "MLightCAD could not open this DWG. The file may use entities the LibreDWG parser does not cover yet — please also keep the DXF version for CAD 1.0. (Detail in browser console: F12)"
        );
      }
    } catch (e) {
      console.error("MLightCAD parse/open failed:", e);
      setStatus("error");
      setError(
        `MLightCAD could not parse this DWG. ${describeEvent(e)} The DXF version works in CAD 1.0.`
      );
    }
  }

  // One-time engine init.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        setMessage("Loading CAD engine (DWG parser downloads once, then caches)…");
        const viewer: any = await import("@mlightcad/cad-simple-viewer");
        if (cancelled) return;
        const { AcApDocManager } = viewer;

        if (!registeredRef.current) {
          const dm: any = await import("@mlightcad/data-model");
          const conv: any = await import("@mlightcad/libredwg-converter");
          const converter = new conv.AcDbLibreDwgConverter({
            convertByEntityType: false,
            useWorker: true,
            parserWorkerUrl: WORKER_URLS.dwgParser,
          });
          dm.AcDbDatabaseConverterManager.instance.register(dm.AcDbFileType.DWG, converter);
          registeredRef.current = true;
        }

        const workersReady = await AcApDocManager.checkWebworkerReadiness(WORKER_URLS);
        if (cancelled) return;
        if (!workersReady) {
          setStatus("error");
          setError(
            "CAD worker scripts are missing or blocked (/mlightcad-assets/). Check the deployment serves the MLightCAD assets."
          );
          return;
        }

        try {
          viewer.acedApplyUiTheme?.("dark", paneRef.current);
        } catch {
          /* theme is cosmetic */
        }

        let mgr: any = null;
        try {
          mgr = AcApDocManager.instance;
        } catch {
          mgr = null;
        }
        if (!mgr) {
          AcApDocManager.createInstance({
            container: containerRef.current,
            busyIndicatorHost: paneRef.current,
            autoResize: true,
            webworkerFileUrls: WORKER_URLS,
            checkWorkersOnInit: true,
            useMainThreadDraw: false,
            disableExport: true,
            notificationCenter: { showDefaultUi: false },
          });
          mgr = AcApDocManager.instance;
        }
        managerRef.current = mgr;
        readyRef.current = true;

        mgr.events?.openFailed?.addEventListener((args: any) => {
          console.error("MLightCAD openFailed event:", args);
          if (!cancelled) {
            setStatus("error");
            const detail = describeEvent(args);
            setError(
              `MLightCAD failed to open this DWG (parser coverage or a damaged file). ${detail} The DXF version works in CAD 1.0.`
            );
          }
        });
        mgr.events?.initialSceneReady?.addEventListener(() => {
          if (!cancelled) setStatus("ready");
        });

        const t = targetRef.current;
        if (t && openedForRef.current !== t.drawingId) {
          await openTarget(mgr, viewer, t);
        } else if (t) {
          setStatus("ready");
        }
      } catch (e) {
        console.error("MLightCAD init failed:", e);
        if (!cancelled) {
          setStatus("error");
          setError(
            "The CAD engine failed to start in this browser. A recent Chromium/Edge/Firefox or Safari with WebGL2 is required."
          );
        }
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Open subsequent drawings into the live instance.
  useEffect(() => {
    if (!target || !readyRef.current || !managerRef.current) return;
    if (openedForRef.current === target.drawingId) return;
    (async () => {
      const viewer: any = await import("@mlightcad/cad-simple-viewer");
      await openTarget(managerRef.current, viewer, target);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target?.drawingId]);

  const visible = target !== null;

  return (
    <div
      className={`fixed inset-0 z-50 flex flex-col bg-black text-white ${visible ? "" : "hidden"}`}
      role="dialog"
      aria-label="DWG viewer"
    >
      <div className="flex items-center gap-3 px-4 py-2 bg-neutral-900 border-b border-neutral-800">
        <Boxes size={16} className="text-sky-400" />
        <span className="text-sm font-medium truncate">
          {target?.drawingName ?? "DWG Viewer"}
        </span>
        <span className="hidden sm:inline-flex text-[11px] px-2 py-0.5 rounded-full bg-sky-900/60 text-sky-300 border border-sky-800">
          MLightCAD minimal · read-only · parsed in your browser
        </span>
        <button
          onClick={onClose}
          className="ml-auto btn-ghost !text-neutral-300 hover:!text-white flex items-center gap-1 text-sm"
          aria-label="Close DWG viewer"
        >
          <X size={16} /> Close
        </button>
      </div>

      <div ref={paneRef} className="relative flex-1 min-h-0">
        <div ref={containerRef} className="absolute inset-0" />

        {status !== "ready" && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="flex flex-col items-center gap-3 max-w-md text-center px-6">
              {status === "error" ? (
                <>
                  <AlertTriangle size={28} className="text-amber-400" />
                  <p className="text-sm text-neutral-200">{error}</p>
                  <button
                    onClick={onClose}
                    className="pointer-events-auto text-sm px-3 py-1.5 rounded bg-neutral-800 hover:bg-neutral-700 border border-neutral-700"
                  >
                    Back to drawings
                  </button>
                </>
              ) : (
                <>
                  <Loader2 size={28} className="animate-spin text-sky-400" />
                  <p className="text-sm text-neutral-300">{message}</p>
                  <p className="text-xs text-neutral-500">
                    First DWG open downloads the parser (~9 MB) and caches it on this device.
                  </p>
                </>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="px-4 py-1.5 bg-neutral-900 border-t border-neutral-800 text-[11px] text-neutral-400 flex items-center gap-2">
        <span>
          Pan: drag · Zoom: wheel / pinch · Select: click · Layers &amp; measure: toolbar/batch as available
        </span>
        <span className="ml-auto hidden md:inline">Prototype (KB-W16) — DXF drawings use CAD 1.0</span>
      </div>
    </div>
  );
}
