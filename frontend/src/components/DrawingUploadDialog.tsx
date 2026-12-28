"use client";
import React, { useState } from "react";

// Dev Concepts dialogue: when an AR/ST drawing is chosen for upload, ask the
// QS what they prepared so the system knows what it is looking at before
// extraction. Each field feeds a later stage of the BOQ engine.

export type SheetSubtype =
  | "floor_plan"
  | "rcp"
  | "elevation"
  | "section"
  | "door_window_schedule"
  | "finishes";

export type StructuralSheetSubtype =
  | "foundation_plan"
  | "column_plan"
  | "beam_plan"
  | "slab_plan"
  | "bbs_schedule"
  | "general_plan";

export type OpeningDeductionMode = "area_threshold" | "deduct_all" | "none";
export type MeasurementStandard = "MOWUD_ETH" | "NRM2" | "CUSTOM";

export interface UploadMetadataPayload {
  discipline: "architectural" | "structural";
  sheet_subtype: string;
  level: { name: string; zone: string; clear_height_m: number };
  geometry_rules: {
    units: "mm" | "m";
    scale_ratio: number | null; // null => calibrate on canvas
    default_wall_thickness_mm?: number;
    opening_deduction_mode?: OpeningDeductionMode;
    deduction_min_area_m2?: number;
  };
  defaults: {
    wall_material?: string;
    floor_finish?: string;
    ceiling_finish?: string;
    standard: MeasurementStandard;
    revision: string;
  };
  layer_map: Record<string, string>;
}

interface DrawingUploadDialogProps {
  isOpen: boolean;
  discipline: "architectural" | "structural";
  file: File | null;
  onClose: () => void;
  onSubmit: (metadata: UploadMetadataPayload, file: File | null) => void;
}

const parseLayers = (raw: string): string =>
  raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .join(",");

const AR_SHEET_SUBTYPES: { value: SheetSubtype; label: string }[] = [
  { value: "floor_plan", label: "Floor Plan" },
  { value: "rcp", label: "Reflected Ceiling Plan (RCP)" },
  { value: "elevation", label: "Elevation" },
  { value: "section", label: "Section" },
  { value: "door_window_schedule", label: "Door / Window Schedule" },
  { value: "finishes", label: "Finishes Layout" },
];

const ST_SHEET_SUBTYPES: { value: StructuralSheetSubtype; label: string }[] = [
  { value: "foundation_plan", label: "Foundation Plan" },
  { value: "column_plan", label: "Column Plan" },
  { value: "beam_plan", label: "Beam Plan" },
  { value: "slab_plan", label: "Slab Plan" },
  { value: "bbs_schedule", label: "Bar Bending Schedule" },
  { value: "general_plan", label: "General / Layout Plan" },
];

export const DrawingUploadDialog: React.FC<DrawingUploadDialogProps> = ({
  isOpen,
  discipline,
  file,
  onClose,
  onSubmit,
}) => {
  const isArch = discipline === "architectural";

  const [sheetSubtype, setSheetSubtype] = useState<string>(
    isArch ? "floor_plan" : "foundation_plan"
  );
  const [levelName, setLevelName] = useState("Ground Floor");
  const [zone, setZone] = useState("Block A");
  const [clearHeightM, setClearHeightM] = useState<number>(3.0);

  const [units, setUnits] = useState<"mm" | "m">("mm");
  const [scaleMode, setScaleMode] = useState<"preset" | "calibrate">("preset");
  const [scaleRatio, setScaleRatio] = useState<number>(100);

  const [showAdvanced, setShowAdvanced] = useState(false);
  const [wallThickness, setWallThickness] = useState<number>(200);
  const [deductionMode, setDeductionMode] = useState<OpeningDeductionMode>(
    "area_threshold"
  );
  const [deductionMinArea, setDeductionMinArea] = useState<number>(0.5);

  const [standard, setStandard] = useState<MeasurementStandard>("MOWUD_ETH");
  const [revision, setRevision] = useState("R01");
  const [wallMaterial, setWallMaterial] = useState("HCB_200");
  const [floorFinish, setFloorFinish] = useState("CERAMIC_TILE");
  const [ceilingFinish, setCeilingFinish] = useState("GYPSUM_PLASTER");

  // Layer/color mapping presets (AR: trade buckets; ST: structural elements)
  const [wallLayers, setWallLayers] = useState("A-WALL, WALLS");
  const [doorLayers, setDoorLayers] = useState("A-DOOR");
  const [windowLayers, setWindowLayers] = useState("A-GLAZ, WIN");
  const [scheduleLayers, setScheduleLayers] = useState("A-SCHED");
  const [foundationLayers, setFoundationLayers] = useState("S-FOUND, FOUNDATION");
  const [columnLayers, setColumnLayers] = useState("S-COL, COLUMN");
  const [beamLayers, setBeamLayers] = useState("S-BEAM, BEAM");
  const [slabLayers, setSlabLayers] = useState("S-SLAB, SLAB");
  const [rebarLayers, setRebarLayers] = useState("S-REBAR, REBAR");

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const metadata: UploadMetadataPayload = {
      discipline,
      sheet_subtype: sheetSubtype,
      level: {
        name: levelName.trim() || "Unspecified Level",
        zone: zone.trim() || "General",
        clear_height_m: Number(clearHeightM) || 3.0,
      },
      geometry_rules: {
        units,
        scale_ratio: scaleMode === "calibrate" ? null : Number(scaleRatio),
        ...(isArch
          ? {
              default_wall_thickness_mm: Number(wallThickness) || 200,
              opening_deduction_mode: deductionMode,
              deduction_min_area_m2:
                deductionMode === "area_threshold"
                  ? Number(deductionMinArea) || 0
                  : 0,
            }
          : {}),
      },
      defaults: {
        standard,
        revision: revision.trim() || "R01",
        ...(isArch
          ? {
              wall_material: wallMaterial,
              floor_finish: floorFinish,
              ceiling_finish: ceilingFinish,
            }
          : {}),
      },
      layer_map: isArch
        ? {
            walls: parseLayers(wallLayers),
            doors: parseLayers(doorLayers),
            windows: parseLayers(windowLayers),
            schedules: parseLayers(scheduleLayers),
          }
        : {
            foundations: parseLayers(foundationLayers),
            columns: parseLayers(columnLayers),
            beams: parseLayers(beamLayers),
            slabs: parseLayers(slabLayers),
            rebar: parseLayers(rebarLayers),
          },
    };
    onSubmit(metadata, file);
  };

  const sheetOptions = isArch ? AR_SHEET_SUBTYPES : ST_SHEET_SUBTYPES;
  const title = isArch
    ? "Architectural Drawing Parameters"
    : "Structural Drawing Parameters";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="upload-dialog-title"
    >
      <div className="card p-6 w-full max-w-2xl space-y-4 max-h-[85vh] overflow-auto">
        <div className="flex items-start justify-between">
          <div>
            <h2
              id="upload-dialog-title"
              className="text-title-sm text-on-surface font-semibold"
            >
              {title}
            </h2>
            <p className="text-xs text-on-surface-variant mt-0.5">
              {file ? (
                <>
                  File: <span className="font-mono">{file.name}</span>{" "}
                  ({(file.size / 1024).toFixed(1)} KB) — tell the system what
                  this sheet is so it can extract it correctly.
                </>
              ) : (
                <>
                  No file selected yet — fill in what you are preparing, then
                  drop the drawing. The answers will be saved with your next
                  upload.
                </>
              )}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="btn-ghost p-1.5"
            aria-label="Close dialog"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Row 1: Sheet / Sub-type & Revision */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <label className="block sm:col-span-2">
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Sheet / Sub-type
              </span>
              <select
                value={sheetSubtype}
                onChange={(e) => setSheetSubtype(e.target.value)}
                className="input mt-1 w-full"
              >
                {sheetOptions.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Revision
              </span>
              <input
                type="text"
                value={revision}
                onChange={(e) => setRevision(e.target.value)}
                placeholder="R01"
                className="input mt-1 w-full font-mono"
              />
            </label>
          </div>

          {/* Row 2: Level, Zone & Clear Height */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <label className="block">
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Level / Storey
              </span>
              <input
                type="text"
                required
                value={levelName}
                onChange={(e) => setLevelName(e.target.value)}
                className="input mt-1 w-full"
              />
            </label>
            <label className="block">
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Zone / Block
              </span>
              <input
                type="text"
                value={zone}
                onChange={(e) => setZone(e.target.value)}
                className="input mt-1 w-full"
              />
            </label>
            <label className="block">
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Clear Height (m) <span className="text-error">*</span>
              </span>
              <input
                type="number"
                step="0.05"
                min="0.5"
                required
                value={clearHeightM}
                onChange={(e) => setClearHeightM(Number(e.target.value))}
                className="input mt-1 w-full font-mono"
              />
            </label>
          </div>

          {/* Row 3: Units & Scale */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Drawing Units
              </span>
              <div className="mt-1 flex overflow-hidden rounded border border-outline-variant">
                {(["mm", "m"] as const).map((u) => (
                  <button
                    key={u}
                    type="button"
                    onClick={() => setUnits(u)}
                    className={`flex-1 py-2 text-sm font-mono ${
                      units === u
                        ? "bg-primary text-on-primary font-semibold"
                        : "bg-surface text-on-surface hover:bg-surface-highest"
                    }`}
                  >
                    {u}
                  </button>
                ))}
              </div>
            </div>
            <label className="block">
              <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                Scale Mode
              </span>
              <select
                value={scaleMode}
                onChange={(e) =>
                  setScaleMode(e.target.value as "preset" | "calibrate")
                }
                className="input mt-1 w-full"
              >
                <option value="preset">Known Ratio</option>
                <option value="calibrate">Calibrate on Canvas</option>
              </select>
            </label>
            {scaleMode === "preset" && (
              <label className="block">
                <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                  Scale (1:N)
                </span>
                <select
                  value={scaleRatio}
                  onChange={(e) => setScaleRatio(Number(e.target.value))}
                  className="input mt-1 w-full font-mono"
                >
                  <option value={20}>1:20</option>
                  <option value={50}>1:50</option>
                  <option value={100}>1:100</option>
                  <option value={200}>1:200</option>
                </select>
              </label>
            )}
          </div>

          {isArch && (
            <>
              {/* Row 4: Deduction & wall thickness */}
              <div className="grid grid-cols-1 gap-4 rounded-md border border-outline-variant bg-surface-container p-4 sm:grid-cols-3">
                <label className="block">
                  <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                    Opening Deduction
                  </span>
                  <select
                    value={deductionMode}
                    onChange={(e) =>
                      setDeductionMode(e.target.value as OpeningDeductionMode)
                    }
                    className="input mt-1 w-full"
                  >
                    <option value="area_threshold">
                      Deduct above threshold
                    </option>
                    <option value="deduct_all">Deduct all openings</option>
                    <option value="none">No deduction</option>
                  </select>
                </label>
                {deductionMode === "area_threshold" && (
                  <label className="block">
                    <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                      Min Area (m²)
                    </span>
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      value={deductionMinArea}
                      onChange={(e) =>
                        setDeductionMinArea(Number(e.target.value))
                      }
                      className="input mt-1 w-full font-mono"
                    />
                  </label>
                )}
                <label className="block">
                  <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                    Fallback Wall (mm)
                  </span>
                  <input
                    type="number"
                    step="10"
                    min="50"
                    value={wallThickness}
                    onChange={(e) => setWallThickness(Number(e.target.value))}
                    className="input mt-1 w-full font-mono"
                  />
                </label>
              </div>
            </>
          )}

          {/* Collapsible advanced: defaults & layer map */}
          <div className="rounded-md border border-outline-variant">
            <button
              type="button"
              onClick={() => setShowAdvanced((v) => !v)}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wide text-on-surface hover:bg-surface-highest"
            >
              <span>
                Advanced / Calculation Defaults &amp; Layer Map
              </span>
              <span>{showAdvanced ? "−" : "+"}</span>
            </button>

            {showAdvanced && (
              <div className="space-y-4 border-t border-outline-variant px-4 py-4">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <label className="block">
                    <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                      Measurement Standard
                    </span>
                    <select
                      value={standard}
                      onChange={(e) =>
                        setStandard(e.target.value as MeasurementStandard)
                      }
                      className="input mt-1 w-full"
                    >
                      <option value="MOWUD_ETH">
                        MoWUD / MoUDC (Ethiopia)
                      </option>
                      <option value="NRM2">NRM2</option>
                      <option value="CUSTOM">Custom Firm Rule</option>
                    </select>
                  </label>

                  {isArch ? (
                    <>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Default Wall Material
                        </span>
                        <input
                          type="text"
                          value={wallMaterial}
                          onChange={(e) => setWallMaterial(e.target.value)}
                          className="input mt-1 w-full font-mono"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Default Floor Finish
                        </span>
                        <input
                          type="text"
                          value={floorFinish}
                          onChange={(e) => setFloorFinish(e.target.value)}
                          className="input mt-1 w-full font-mono"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Default Ceiling Finish
                        </span>
                        <input
                          type="text"
                          value={ceilingFinish}
                          onChange={(e) => setCeilingFinish(e.target.value)}
                          className="input mt-1 w-full font-mono"
                        />
                      </label>
                    </>
                  ) : (
                    <label className="block">
                      <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                        Notes
                      </span>
                      <input
                        type="text"
                        placeholder="structural defaults…"
                        className="input mt-1 w-full"
                      />
                    </label>
                  )}
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {isArch ? (
                    <>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Wall Layers (comma-separated)
                        </span>
                        <input
                          type="text"
                          value={wallLayers}
                          onChange={(e) => setWallLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Door Layers
                        </span>
                        <input
                          type="text"
                          value={doorLayers}
                          onChange={(e) => setDoorLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Window Layers
                        </span>
                        <input
                          type="text"
                          value={windowLayers}
                          onChange={(e) => setWindowLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Schedule Layers
                        </span>
                        <input
                          type="text"
                          value={scheduleLayers}
                          onChange={(e) => setScheduleLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                    </>
                  ) : (
                    <>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Foundation Layers
                        </span>
                        <input
                          type="text"
                          value={foundationLayers}
                          onChange={(e) => setFoundationLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Column Layers
                        </span>
                        <input
                          type="text"
                          value={columnLayers}
                          onChange={(e) => setColumnLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Beam Layers
                        </span>
                        <input
                          type="text"
                          value={beamLayers}
                          onChange={(e) => setBeamLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Slab Layers
                        </span>
                        <input
                          type="text"
                          value={slabLayers}
                          onChange={(e) => setSlabLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                      <label className="block sm:col-span-2">
                        <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wide">
                          Rebar / BBS Layers
                        </span>
                        <input
                          type="text"
                          value={rebarLayers}
                          onChange={(e) => setRebarLayers(e.target.value)}
                          className="input mt-1 w-full font-mono text-xs"
                        />
                      </label>
                    </>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={onClose}
              className="btn-ghost py-2 px-4"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn-primary py-2 px-4"
            >
              {scaleMode === "calibrate"
                ? "Upload & Calibrate"
                : "Upload & Extract"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default DrawingUploadDialog;
