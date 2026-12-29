"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { useProjectStore } from "@/store/projectStore";
import { api, getApiErrorMessage } from "@/lib/api";
import type { Drawing, DrawingCategory } from "@/types";
import { Upload, Trash2, FileText, Maximize2, Eye, Boxes, X, CheckCircle2 } from "lucide-react";
import dynamic from "next/dynamic";

// Dynamically import MeasurementCanvas to avoid SSR issues with Fabric.js / PDF.js
const MeasurementCanvas = dynamic(
  () => import("@/components/MeasurementCanvas"),
  { ssr: false }
);

// In-Browser CAD 1.0 viewer (SVG from stored DXF entities)
const CadViewer = dynamic(
  () => import("@/components/CadViewer"),
  { ssr: false }
);

// MLightCAD minimal-core DWG viewer (prototype, KB-W16): parses DWG in-browser.
// Stays mounted after first open (DocManager singleton binds to its container).
const MlightCadViewer = dynamic(
  () => import("@/components/MlightCadViewer"),
  { ssr: false }
);

// Dev Concepts upload dialogue — asks what the QS prepared before uploading
const DrawingUploadDialog = dynamic(
  () => import("@/components/DrawingUploadDialog"),
  { ssr: false }
);
type UploadDialogPayload = import("@/components/DrawingUploadDialog").UploadMetadataPayload;

// Category choices: Electrical and Sanitary are greyed out for this phase —
// only Architectural and Structural are supported (AR + ST scope).
const CATEGORY_OPTIONS: { value: DrawingCategory; label: string; disabled: boolean }[] = [
  { value: "ARCHITECTURAL", label: "ARCHITECTURAL", disabled: false },
  { value: "STRUCTURAL", label: "STRUCTURAL", disabled: false },
  { value: "ELECTRICAL", label: "ELECTRICAL (not yet supported)", disabled: true },
  { value: "SANITARY", label: "SANITARY (not yet supported)", disabled: true },
];

// Ordered upload wizard — Choose → Upload → Define Parameter → Import & Extract.
const UPLOAD_STEPS: { id: "choose" | "upload" | "parameter" | "extract"; label: string }[] = [
  { id: "choose", label: "Choose" },
  { id: "upload", label: "Upload" },
  { id: "parameter", label: "Define Parameter" },
  { id: "extract", label: "Import & Extract" },
];

// Platform function bodies are capped (Vercel: 4.5 MB). Files larger than
// SINGLE_UPLOAD_MAX_MB go through the multi-chunk path in 1.5 MB pieces.
const SINGLE_UPLOAD_MAX_MB = 3.5;
const CHUNK_SIZE_MB = 1.5;

interface ViewerState {
  drawingId: string;
  blobUrl: string;
  drawingName: string;
}

type UploadStatus = "queued" | "uploading" | "processing" | "done" | "error" | "cancelled";

interface UploadItem {
  key: string;
  name: string;
  sizeMb: number;
  ext: string;
  progress: number; // upload bytes %, 0-100
  status: UploadStatus;
  detail?: string;
  error?: string;
  drawingId?: string;
  controller?: AbortController;
  metadata?: Record<string, unknown>; // Dev Concepts upload dialogue payload
}

export default function DrawingsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { fetchProject } = useProjectStore();
  const [drawings, setDrawings] = useState<Drawing[]>([]);
  const [uploads, setUploads] = useState<UploadItem[]>([]);
  const uploadsRef = useRef<UploadItem[]>([]);
  const filesRef = useRef<Map<string, File>>(new Map());
  const runnerActiveRef = useRef(false);
  // Key of the UploadItem currently being guided through the wizard (step 2).
  // When its upload completes, the wizard advances to the Define Parameter step.
  const activeUploadKeyRef = useRef<string | null>(null);
  // Category is unset until the user explicitly chooses AR or ST at step 1 —
  // the choose step gates the upload (a drop before choosing is rejected).
  const [category, setCategory] = useState<DrawingCategory | null>(null);
  // Ordered upload flow (wizard): 1) Choose AR/ST → 2) Upload the file →
  // 3) Define parameters (Dev Concepts dialogue) → 4) Import & Extract.
  const [step, setStep] = useState<"choose" | "upload" | "parameter" | "extract">("choose");
  // The drawing currently being guided through the wizard (uploaded at step
  // 2), the parameters defined for it (step 3), and the extract result (step 4).
  const [activeDrawingId, setActiveDrawingId] = useState<string | null>(null);
  const [activeMetadata, setActiveMetadata] = useState<Record<string, unknown> | null>(null);
  const [extractResult, setExtractResult] = useState<{ suggestions_count: number; entities: number } | null>(null);
  const [extracting, setExtracting] = useState(false);
  // Feedback for drops that the dropzone rejects (no file-type match) or that
  // onDrop filters out. Without this, a rejected drop is completely silent —
  // the user drags a file in and sees nothing happen.
  const [dropError, setDropError] = useState<string | null>(null);
  const [viewer, setViewer] = useState<ViewerState | null>(null);
  const [cadViewer, setCadViewer] = useState<{ drawingId: string; drawingName: string } | null>(null);
  const [dwgTarget, setDwgTarget] = useState<{ drawingId: string; drawingName: string } | null>(null);
  const [dwgEverOpen, setDwgEverOpen] = useState(false);
  const [openingId, setOpeningId] = useState<string | null>(null);

  useEffect(() => { fetchProject(projectId); }, [projectId, fetchProject]);

  async function load() {
    const { data } = await api.get(`/projects/${projectId}/drawings`);
    setDrawings(data);
  }
  useEffect(() => { load(); }, [projectId]);

  // Warn before closing/reloading the tab mid-upload (cancel from the row instead).
  const hasActiveUpload = uploads.some(
    (u) => u.status === "queued" || u.status === "uploading"
  );
  useEffect(() => {
    if (!hasActiveUpload) return;
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [hasActiveUpload]);

  function patchUpload(key: string, patch: Partial<UploadItem>) {
    setUploads((prev) => {
      const next = prev.map((u) => (u.key === key ? { ...u, ...patch } : u));
      uploadsRef.current = next;
      return next;
    });
  }

  async function uploadOne(item: UploadItem) {
    const file = filesRef.current.get(item.key);
    if (!file) {
      patchUpload(item.key, { status: "error", error: "File missing — please upload again." });
      return;
    }
    const controller = new AbortController();
    patchUpload(item.key, { status: "uploading", progress: 0, controller });
    const isChunked = file.size > SINGLE_UPLOAD_MAX_MB * 1024 * 1024;
    const cat = category ?? "ARCHITECTURAL";
    try {
      const { data } = isChunked
        ? await uploadChunked(file, item, controller)
        : await api.post(
            `/projects/${projectId}/drawings/upload?category=${cat}&discipline=${cat}&auto_process=false`,
            buildFormData(file, item.metadata),
            {
              headers: { "Content-Type": "multipart/form-data" },
              signal: controller.signal,
              onUploadProgress: (e) => {
                if (e.total) {
                  patchUpload(item.key, {
                    progress: Math.min(100, Math.round((e.loaded / e.total) * 100)),
                  });
                }
              },
            }
          );
      const drawingId = data?.drawing?.id as string | undefined;
      patchUpload(item.key, { progress: 100, drawingId });
      await load();
      if (!drawingId) {
        patchUpload(item.key, { status: "done", detail: "Uploaded — processing in the background" });
      } else if (item.key === activeUploadKeyRef.current) {
        // This is the wizard's active file: it is stored (not extracted yet).
        // Move to the Define Parameter step; extraction happens at step 4.
        activeUploadKeyRef.current = null;
        setActiveDrawingId(drawingId);
        setExtractResult(null);
        setStep("parameter");
        patchUpload(item.key, { status: "done", detail: "Uploaded — define parameters to extract" });
      } else {
        // Non-wizard upload: stored, awaiting a manual extract.
        patchUpload(item.key, { status: "done", detail: "Uploaded — stored, ready to extract" });
      }
    } catch (err: any) {
      if (controller.signal.aborted || err?.code === "ERR_CANCELED") {
        patchUpload(item.key, { status: "cancelled" });
      } else {
        patchUpload(item.key, {
          status: "error",
          error: getApiErrorMessage(err, "Upload failed. Please try again."),
        });
      }
    } finally {
      filesRef.current.delete(item.key);
    }
  }

  /**
   * Multi-chunk upload for large files: platform function bodies are
   * capped (Vercel: 4.5 MB), so the file is split into small pieces that
   * pass the cap; the server reassembles them in upload-complete.
   */
  async function uploadChunked(file: File, item: UploadItem, controller: AbortController) {
    const sessionId = `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    const total = file.size;
    let uploaded = 0;
    const chunkSize = CHUNK_SIZE_MB * 1024 * 1024;
    const chunkCount = Math.ceil(total / chunkSize);

    try {
      for (let i = 0; i < chunkCount; i++) {
        if (controller.signal.aborted) {
          throw Object.assign(new Error("aborted"), { code: "ERR_CANCELED" });
        }
        const start = i * chunkSize;
        const slice = file.slice(start, Math.min(start + chunkSize, total));
        const fd = new FormData();
        fd.append("file", slice, `${file.name}.part${i}`);
        const { data } = await api.post(
          `/projects/${projectId}/drawings/upload-chunk?session_id=${encodeURIComponent(sessionId)}&chunk_index=${i}`,
          fd,
          {
            headers: { "Content-Type": "multipart/form-data" },
            signal: controller.signal,
            onUploadProgress: (e) => {
              uploaded = start + Math.min(e.loaded ?? 0, slice.size);
              patchUpload(item.key, { progress: Math.min(99, Math.round((uploaded / total) * 100)) });
            },
          }
        );
        void data;
      }

      const metaParam = item.metadata
        ? `&metadata=${encodeURIComponent(JSON.stringify(item.metadata))}`
        : "";
      const qs = `session_id=${encodeURIComponent(sessionId)}&filename=${encodeURIComponent(file.name)}&category=${category}&discipline=${category}${metaParam}`;
      return await api.post(`/projects/${projectId}/drawings/upload-complete?${qs}`);
    } catch (err) {
      // Drop any already-sent chunks so the session doesn't linger server-side.
      try {
        await api.delete(
          `/projects/${projectId}/drawings/upload-session/${encodeURIComponent(sessionId)}`
        );
      } catch {
        /* cleanup is best-effort */
      }
      throw err;
    }
  }

  function buildFormData(file: File, metadata?: Record<string, unknown>) {
    const fd = new FormData();
    fd.append("file", file);
    if (metadata) {
      fd.append("metadata", JSON.stringify(metadata));
    }
    return fd;
  }

  async function runQueue() {
    if (runnerActiveRef.current) return;
    runnerActiveRef.current = true;
    try {
      for (;;) {
        const next = uploadsRef.current.find((u) => u.status === "queued");
        if (!next) break;
        await uploadOne(next);
      }
    } finally {
      runnerActiveRef.current = false;
    }
  }

  function cancelUpload(key: string) {
    const it = uploadsRef.current.find((u) => u.key === key);
    if (!it) return;
    if (it.status === "queued") patchUpload(key, { status: "cancelled" });
    else if (it.status === "uploading") it.controller?.abort();
    else if (it.status === "processing") {
      patchUpload(key, {
        status: "cancelled",
        detail: "Stopped watching — processing continues on the server.",
      });
    }
  }

  function removeUpload(key: string) {
    setUploads((prev) => {
      const next = prev.filter((u) => u.key !== key);
      uploadsRef.current = next;
      return next;
    });
    filesRef.current.delete(key);
  }

  function viewUpload(item: UploadItem) {
    if (!item.drawingId) return;
    if (item.ext === "dwg") {
      setDwgEverOpen(true);
      setDwgTarget({ drawingId: item.drawingId, drawingName: item.name });
    } else if (item.ext === "dxf") {
      setCadViewer({ drawingId: item.drawingId, drawingName: item.name });
    } else {
      handleOpen({ id: item.drawingId, filename: item.name } as Drawing);
    }
  }

  // Queue files for upload (duplicate-aware), attaching optional metadata.
  function enqueueFiles(files: File[], metadata?: Record<string, unknown>) {
    const newItems: UploadItem[] = [];
    for (const file of files) {
      const dupExisting = drawings.some(
        (d) => d.filename.toLowerCase() === file.name.toLowerCase()
      );
      const dupQueue = uploadsRef.current.some(
        (u) =>
          u.name.toLowerCase() === file.name.toLowerCase() &&
          (u.status === "queued" || u.status === "uploading")
      );
      if (
        (dupExisting || dupQueue) &&
        !confirm(
          `"${file.name}" ${dupQueue ? "is already uploading in this session" : "already exists in this project"}. Upload another copy anyway?`
        )
      ) {
        continue;
      }
      const key = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      filesRef.current.set(key, file);
      newItems.push({
        key,
        name: file.name,
        sizeMb: file.size / (1024 * 1024),
        ext: file.name.split(".").pop()?.toLowerCase() ?? "",
        progress: 0,
        status: "queued",
        metadata,
      });
    }
    if (newItems.length === 0) return [];
    // New files queue behind any in-flight upload (wait-by-default);
    // the current one can be cancelled from its row at any time.
    const next = [...uploadsRef.current, ...newItems];
    uploadsRef.current = next;
    setUploads(next);
    void runQueue();
    return newItems.map((i) => i.key);
  }

  const onDrop = useCallback(
    async (files: File[]) => {
      setDropError(null);
      const accepted = files.filter((f) => {
        const name = f.name.toLowerCase();
        return name.endsWith(".pdf") || name.endsWith(".dxf") || name.endsWith(".dwg");
      });
      if (accepted.length === 0) {
        setDropError(
          `"${files[0]?.name ?? "the file"}" is not a supported drawing type. Please drop a PDF, DXF, or DWG file.`
        );
        return;
      }
      // Gate: the choose step must come first. Reject any drop before the
      // user has picked AR or ST.
      if (!category) {
        setDropError(
          `Please choose AR or ST first — "${accepted[0].name}" was not uploaded.`
        );
        return;
      }
      // Only the Upload step accepts a drop. At other steps, guide back.
      if (step !== "upload") {
        setDropError(
          `Upload happens at step 2. Return to the "Upload" step to add "${accepted[0].name}".`
        );
        setStep("upload");
        return;
      }
      // Step 2: store the file (auto_process=false). It is not extracted
      // until Import & Extract at step 4.
      const keys = enqueueFiles(accepted);
      if (keys.length) {
        activeUploadKeyRef.current = keys[0];
        setActiveDrawingId(null);
        setExtractResult(null);
      }
      // eslint-disable-next-line react-hooks/exhaustive-deps
    },
    [projectId, step, category, drawings]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    // react-dropzone fires onDropRejected for any file that fails the
    // accept match (e.g. an unsupported MIME type). Without a handler
    // here the rejection is completely silent — drag a file in and
    // nothing appears to happen. Show a clear message instead.
    onDropRejected: (rejected) => {
      const first = rejected[0];
      const reason =
        first?.errors?.[0]?.message ??
        "This file type isn't supported by the drop zone.";
      setDropError(
        `Could not accept "${first?.file?.name ?? "the file"}". ${reason} — please drop a PDF, DXF, or DWG file.`
      );
    },
    accept: { "application/pdf": [".pdf"], "image/vnd.dxf": [".dxf"], "application/octet-stream": [".dwg"] },
  });

  const [pendingDelete, setPendingDelete] = useState<Drawing | null>(null);
  // Dev Concepts upload dialogue (Configure step): ask what the QS prepared.
  // The file itself is dropped at the Upload step, so no file here.
  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogFile, setDialogFile] = useState<File | null>(null);
  // Element inventory: discipline + element census of the drawing
  const [inventoryFor, setInventoryFor] = useState<Drawing | null>(null);
  const [inventory, setInventory] = useState<any>(null);
  const [inventoryLoading, setInventoryLoading] = useState(false);
  const [deleting, setDeleting] = useState(false);

  function handleDelete(drawing: Drawing) {
    setPendingDelete(drawing);
  }

  async function openInventory(drawing: Drawing) {
    setInventoryFor(drawing);
    setInventory(null);
    setInventoryLoading(true);
    try {
      const { data } = await api.get(`/projects/${projectId}/drawings/${drawing.id}/inventory`);
      setInventory(data);
    } catch {
      alert("Failed to load element inventory");
    } finally {
      setInventoryLoading(false);
    }
  }

  async function reAnalyzeInventory() {
    if (!inventoryFor) return;
    setInventoryLoading(true);
    try {
      const { data } = await api.post(
        `/projects/${projectId}/drawings/${inventoryFor.id}/inventory/analyze`
      );
      setInventory(data);
    } catch {
      alert("Failed to analyze drawing");
    } finally {
      setInventoryLoading(false);
    }
  }

  // Dev Concepts dialogue submit (Define Parameter step → Import & Extract):
  // save the parameters on the drawing, then advance to the extract step.
  async function submitUploadDialog(metadata: UploadDialogPayload) {
    if (!activeDrawingId) {
      setDialogOpen(false);
      setStep("upload");
      return;
    }
    const discipline = category === "STRUCTURAL" ? "structural" : "architectural";
    const full = { ...metadata, discipline } as Record<string, unknown>;
    setActiveMetadata(full);
    setDialogOpen(false);
    setDialogFile(null);
    setDropError(null);
    try {
      await api.put(
        `/projects/${projectId}/drawings/${activeDrawingId}/metadata`,
        { upload_metadata: full }
      );
      setStep("extract");
    } catch (err: any) {
      setDropError(getApiErrorMessage(err, "Failed to save parameters. Please try again."));
    }
  }

  function cancelUploadDialog() {
    setDialogOpen(false);
    setDialogFile(null);
    // Back to the Define Parameter step (or Choose if nothing is active).
    setStep(activeDrawingId ? "parameter" : "choose");
  }

  // Import & Extract (step 4): run the extraction pipeline on the drawing with
  // the parameters defined at step 3. DWG is converted to DXF first.
  async function runExtract() {
    if (!activeDrawingId) return;
    setExtracting(true);
    setExtractResult(null);
    setDropError(null);
    try {
      const { data } = await api.post(
        `/projects/${projectId}/drawings/${activeDrawingId}/extract`
      );
      setExtractResult({
        suggestions_count: data?.suggestions_count ?? 0,
        entities: Object.keys(data?.entities ?? {}).length,
      });
    } catch (err: any) {
      setDropError(getApiErrorMessage(err, "Extraction failed. The file is stored — you can try again."));
    } finally {
      setExtracting(false);
    }
  }

  async function confirmDelete() {
    if (!pendingDelete) return;
    setDeleting(true);
    try {
      await api.delete(`/projects/${projectId}/drawings/${pendingDelete.id}`);
      setDrawings((d) => d.filter((x) => x.id !== pendingDelete.id));
      setPendingDelete(null);
    } catch {
      alert("Failed to delete drawing");
    } finally {
      setDeleting(false);
    }
  }

  async function handleOpen(drawing: Drawing) {
    setOpeningId(drawing.id);
    try {
      const { data } = await api.get(
        `/projects/${projectId}/drawings/${drawing.id}/file`,
        { responseType: "blob" }
      );
      // For DXF, we might want to check the actual file type or rely on extension
      const isDxf = drawing.filename.toLowerCase().endsWith(".dxf");
      const url = URL.createObjectURL(data);
      setViewer({ drawingId: drawing.id, blobUrl: url, drawingName: drawing.filename });
    } catch {
      alert("Failed to open drawing");
    } finally {
      setOpeningId(null);
    }
  }

  function closeViewer() {
    if (viewer?.blobUrl) URL.revokeObjectURL(viewer.blobUrl);
    setViewer(null);
  }

  return (
    <>
      {/* Measurement canvas overlay */}
      {viewer && (
        <MeasurementCanvas
          drawingId={viewer.drawingId}
          projectId={projectId}
          blobUrl={viewer.blobUrl}
          drawingName={viewer.drawingName}
          onClose={closeViewer}
        />
      )}

      {/* In-Browser CAD 1.0 viewer (DXF) */}
      {cadViewer && (
        <CadViewer
          projectId={projectId}
          drawingId={cadViewer.drawingId}
          drawingName={cadViewer.drawingName}
          onClose={() => setCadViewer(null)}
        />
      )}

      {/* MLightCAD minimal DWG viewer (prototype, KB-W16) */}
      {dwgEverOpen && (
        <MlightCadViewer
          projectId={projectId}
          target={dwgTarget}
          onClose={() => setDwgTarget(null)}
        />
      )}

      <div className="flex flex-col h-full">
        <div className="flex-1 p-6 space-y-5 overflow-auto">
          <h2 className="text-title-sm text-on-surface">Drawings</h2>

          {/* Upload */}
          <div className="card space-y-4">
            {/* Ordered flow: Choose → Configure → Upload & Extract */}
            <div className="flex items-center gap-3">
              {UPLOAD_STEPS.map((s, i) => (
                <div key={s.id} className="flex items-center gap-2">
                  <span
                    className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold ${
                      step === s.id
                        ? "bg-primary text-on-primary"
                        : "bg-surface-container text-on-surface-variant"
                    }`}
                  >
                    {i + 1}
                  </span>
                  <span
                    className={`text-xs ${
                      step === s.id
                        ? "font-semibold text-on-surface"
                        : "text-on-surface-variant"
                    }`}
                  >
                    {s.label}
                  </span>
                  {i < UPLOAD_STEPS.length - 1 && (
                    <span className="text-outline-variant">›</span>
                  )}
                </div>
              ))}
            </div>
            {step === "choose" && (
              <div className="space-y-2">
                <p className="text-sm text-on-surface-variant">
                  Choose the drawing discipline. You must pick AR or ST before you can upload.
                </p>
                <div className="flex gap-2">
                  {CATEGORY_OPTIONS.filter((o) => !o.disabled).map((o) => (
                    <button
                      key={o.value}
                      type="button"
                      onClick={() => {
                        setCategory(o.value);
                        setStep("upload");
                        setDropError(null);
                      }}
                      className={`py-2 px-5 rounded-lg text-sm font-medium border transition-colors ${
                        category === o.value
                          ? "bg-primary text-on-primary border-primary"
                          : "bg-surface-container text-on-surface border-outline-variant hover:border-primary"
                      }`}
                    >
                      {o.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {step === "upload" && (
              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors
                  ${isDragActive ? "border-accent bg-orange-50" : "border-outline-variant hover:border-primary"}`}
              >
                <input {...getInputProps()} />
                <Upload size={32} className="mx-auto text-outline mb-3" />
                <p className="text-on-surface font-medium">
                  {isDragActive
                    ? "Drop files here"
                    : "Drag & drop your PDF / DXF / DWG file to upload"}
                </p>
                <p className="text-on-surface-variant text-sm mt-1">Max 100MB per file · PDF, DXF, DWG (Beta)</p>
              </div>
            )}
            {step === "parameter" && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm">
                  <span className="chip chip-draft">{category}</span>
                  <span className="text-on-surface-variant">
                    Define the drawing parameters — they shape the auto-quantities at extraction.
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setDialogFile(null);
                    setDialogOpen(true);
                  }}
                  className="btn-primary py-2 px-5"
                >
                  Define Parameter
                </button>
                {activeMetadata && (
                  <p className="text-xs text-green-700">Parameters saved — ready to import &amp; extract.</p>
                )}
              </div>
            )}
            {step === "extract" && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm">
                  <span className="chip chip-draft">{category}</span>
                  <span className="text-on-surface-variant">
                    Run extraction with the defined parameters.
                  </span>
                </div>
                <button
                  type="button"
                  onClick={runExtract}
                  disabled={extracting}
                  className="btn-primary py-2 px-5"
                >
                  {extracting ? "Importing & Extracting…" : "Import and Extract"}
                </button>
                {extractResult && (
                  <div className="rounded-lg border border-green-400/40 bg-green-50 px-3 py-2 text-sm text-green-700">
                    Extraction complete — {extractResult.suggestions_count} suggestions · {extractResult.entities} layers
                  </div>
                )}
              </div>
            )}
            {dropError && (
              <div className="flex items-center gap-2 rounded-lg border border-error/40 bg-error/10 px-3 py-2 text-sm text-error">
                <span className="font-medium">{dropError}</span>
                <button
                  type="button"
                  onClick={() => setDropError(null)}
                  className="ml-auto btn-ghost py-0.5 px-1.5 text-error"
                  aria-label="Dismiss"
                >
                  <X size={13} />
                </button>
              </div>
            )}
            {uploads.length > 0 && (
              <div className="space-y-2">
                {hasActiveUpload && (
                  <div className="flex items-center gap-2 text-sm text-on-surface-variant">
                    <Upload size={14} className="animate-pulse" />
                    <span>Upload in progress — leaving this tab will ask first. You can also just let it finish in the background.</span>
                    <button
                      onClick={() => uploads.forEach((u) => cancelUpload(u.key))}
                      className="btn-ghost py-0.5 px-2 text-error text-xs"
                    >
                      Stop all
                    </button>
                  </div>
                )}
                {uploads.map((u) => (
                  <div key={u.key} className="border border-outline-variant rounded-lg px-3 py-2 space-y-1.5">
                    <div className="flex items-center gap-2 text-sm">
                      {u.status === "done" && <CheckCircle2 size={15} className="text-green-600 shrink-0" />}
                      <span className="font-medium truncate">{u.name}</span>
                      <span className="text-on-surface-variant text-xs shrink-0">{u.sizeMb.toFixed(1)} MB</span>
                      <span className="ml-auto text-xs shrink-0 flex items-center gap-2">
                        {u.status === "queued" && <span className="text-on-surface-variant">Queued</span>}
                        {u.status === "uploading" && (
                          <span className="text-accent">Uploading… {u.progress}%</span>
                        )}
                        {u.status === "processing" && (
                          <span className="text-accent animate-pulse">Processing data…</span>
                        )}
                        {u.status === "done" && <span className="text-green-700">{u.detail ?? "Done"}</span>}
                        {u.status === "cancelled" && (
                          <span className="text-on-surface-variant">{u.detail ?? "Cancelled"}</span>
                        )}
                        {(u.status === "queued" || u.status === "uploading" || u.status === "processing") && (
                          <button
                            onClick={() => cancelUpload(u.key)}
                            className="btn-ghost py-0.5 px-2 text-error text-xs flex items-center gap-1"
                            aria-label={`Stop ${u.name}`}
                          >
                            <X size={12} /> Stop
                          </button>
                        )}
                        {u.status === "done" && u.drawingId && (
                          <>
                            <button
                              onClick={() => viewUpload(u)}
                              className="btn-ghost py-0.5 px-2 text-primary text-xs font-medium"
                            >
                              View in CAD
                            </button>
                            <button
                              onClick={() => removeUpload(u.key)}
                              className="btn-ghost py-0.5 px-1.5 text-on-surface-variant"
                              aria-label="Dismiss"
                            >
                              <X size={13} />
                            </button>
                          </>
                        )}
                        {(u.status === "error" || u.status === "cancelled") && (
                          <button
                            onClick={() => removeUpload(u.key)}
                            className="btn-ghost py-0.5 px-1.5 text-on-surface-variant"
                            aria-label="Dismiss"
                          >
                            <X size={13} />
                          </button>
                        )}
                      </span>
                    </div>
                    {(u.status === "uploading" || u.status === "queued") && (
                      <div className="h-1.5 rounded bg-outline-variant/40 overflow-hidden">
                        <div
                          className="h-full bg-accent transition-[width] duration-200"
                          style={{ width: `${u.status === "queued" ? 2 : u.progress}%` }}
                        />
                      </div>
                    )}
                    {u.status === "error" && (
                      <p className="text-xs text-error">{u.error}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Drawing list */}
          {drawings.length > 0 && (
            <div className="panel overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Filename</th>
                    <th>Category</th>
                    <th className="num">Size</th>
                    <th className="num">Pages</th>
                    <th>Uploaded</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {drawings.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <span className="flex items-center gap-2 font-medium text-on-surface">
                          <FileText size={14} className="text-accent shrink-0" />
                          {d.filename}
                        </span>
                      </td>
                      <td>
                        <span className="chip chip-draft">{d.category}</span>
                      </td>
                      <td className="num text-on-surface-variant">
                        {d.file_size_mb?.toFixed(1)} MB
                      </td>
                      <td className="num text-on-surface-variant">
                        {d.page_count ?? "—"}
                      </td>
                      <td className="text-on-surface-variant">
                        {new Date(d.uploaded_at).toLocaleDateString()}
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => handleOpen(d)}
                            disabled={openingId === d.id}
                            className="btn-ghost py-1 px-2 flex items-center gap-1 text-primary disabled:opacity-50"
                            aria-label="Open in viewer"
                          >
                            <Maximize2 size={14} />
                            {openingId === d.id ? "Opening…" : "Open in Viewer"}
                          </button>
                          {d.filename.toLowerCase().endsWith(".dxf") && (
                            <button
                              onClick={() => setCadViewer({ drawingId: d.id, drawingName: d.filename })}
                              className="btn-ghost py-1 px-2 flex items-center gap-1 text-primary"
                              aria-label="Open in CAD 1.0 viewer"
                            >
                              <Eye size={14} />
                              CAD 1.0
                            </button>
                          )}
                          <button
                            onClick={() => openInventory(d)}
                            className="btn-ghost py-1 px-2 flex items-center gap-1 text-sky-600"
                            aria-label="Show element inventory"
                          >
                            <Boxes size={14} />
                            Elements
                          </button>
                          {d.filename.toLowerCase().endsWith(".dwg") && (
                            <button
                              onClick={() => {
                                setDwgEverOpen(true);
                                setDwgTarget({ drawingId: d.id, drawingName: d.filename });
                              }}
                              className="btn-ghost py-1 px-2 flex items-center gap-1 text-sky-600 disabled:opacity-50"
                              aria-label="Open in DWG viewer (MLightCAD prototype)"
                            >
                              <Boxes size={14} />
                              DWG Viewer
                            </button>
                          )}
                          <button
                            onClick={() => handleDelete(d)}
                            className="btn-ghost py-1 px-2 text-error"
                            aria-label="Delete"
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Dev Concepts upload dialogue — ask what the QS prepared (AR/ST only) */}
      {dialogOpen && (
        <DrawingUploadDialog
          isOpen={dialogOpen}
          discipline={category === "STRUCTURAL" ? "structural" : "architectural"}
          file={dialogFile}
          onClose={cancelUploadDialog}
          onSubmit={submitUploadDialog}
        />
      )}

      {/* Element inventory panel — what drawing is this + what's on it */}
      {inventoryFor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" role="dialog" aria-modal="true">
          <div className="card p-6 w-full max-w-2xl space-y-4 max-h-[85vh] overflow-auto">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold text-on-surface flex items-center gap-2">
                  <Boxes size={16} className="text-sky-600" /> Element Inventory
                </h3>
                <p className="text-sm text-on-surface-variant break-all">{inventoryFor.filename}</p>
              </div>
              <button onClick={() => { setInventoryFor(null); setInventory(null); }} className="btn-ghost p-1.5">
                <X size={18} />
              </button>
            </div>

            {inventoryLoading ? (
              <div className="animate-pulse h-32 bg-surface-low rounded-xl" />
            ) : inventory ? (
              <>
                <div className="flex items-center gap-3 flex-wrap">
                  <span className={`chip ${inventory.discipline === "STRUCTURAL" ? "chip-blue" : inventory.discipline === "ARCHITECTURAL" ? "chip-green" : "chip-draft"}`}>
                    {inventory.discipline ?? "UNKNOWN"}
                  </span>
                  {inventory.discipline_confidence != null && (
                    <span className="text-xs text-on-surface-variant">
                      confidence {Math.round(inventory.discipline_confidence * 100)}%
                    </span>
                  )}
                  <button onClick={reAnalyzeInventory} className="btn-ghost text-xs py-1">
                    Re-analyze
                  </button>
                </div>

                {inventory.status === "NO_DXF_DATA" && (
                  <p className="text-sm text-on-surface-variant">{inventory.detail}</p>
                )}

                {inventory.elements && Object.keys(inventory.elements).length > 0 && (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Element</th>
                        <th className="num">Count</th>
                        <th>Method</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(inventory.elements).map(([name, info]: [string, any]) => (
                        <tr key={name}>
                          <td className="font-medium text-on-surface capitalize">
                            {name.replace(/_/g, " ")}
                          </td>
                          <td className="num font-mono font-bold text-accent">
                            {info.count || "—"}
                          </td>
                          <td className="text-xs text-on-surface-variant">
                            {info.method === "none_detected" ? "not detected" : info.method}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}

                {inventory.levels_detected && inventory.levels_detected.length > 0 && (
                  <p className="text-xs text-on-surface-variant">
                    Levels detected: {inventory.levels_detected.join(" · ")}
                  </p>
                )}

                {inventory.totals && (
                  <p className="text-xs text-on-surface-variant">
                    {inventory.totals.layers ?? 0} layers · {inventory.totals.blocks ?? 0} blocks ·
                    {inventory.totals.entities ?? 0} entities parsed
                  </p>
                )}

                <p className="text-[11px] text-on-surface-variant/70">
                  Candidate census for QS review — structural elements feed the BBS (Sub/Super);
                  architectural elements feed the areal tasks. Not approved quantities.
                </p>
              </>
            ) : null}
          </div>
        </div>
      )}

      {/* Delete confirmation — proper Yes/No dialog (native confirm() is
          suppressed in some preview iframes, which made delete look dead) */}
      {pendingDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" role="dialog" aria-modal="true">
          <div className="card p-6 w-full max-w-md space-y-4">
            <p className="font-semibold text-on-surface">Are you sure you want to delete this drawing?</p>
            <p className="text-sm text-on-surface-variant break-all">
              {pendingDelete.filename}
            </p>
            <p className="text-xs text-on-surface-variant">
              Its extracted layers, blocks and suggestions will also be removed. This cannot be undone.
            </p>
            <div className="flex justify-end gap-2">
              <button onClick={() => setPendingDelete(null)} disabled={deleting} className="btn-ghost py-2 px-4">
                No
              </button>
              <button onClick={confirmDelete} disabled={deleting} className="btn-primary py-2 px-4 bg-error text-white">
                {deleting ? "Deleting…" : "Yes, delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
