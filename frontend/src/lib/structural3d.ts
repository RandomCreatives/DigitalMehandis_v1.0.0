/**
 * Building 3D model generation + orthographic projection for the Structural
 * section (clean-room implementation).
 *
 * Written independently for Digital Mehandis from the product requirement
 * "a rotatable 3D building view in Structural". It intentionally follows the
 * same principle ET Detail labels in its own UI: the 3D view is a preview
 * over the model — BBS/BOQ quantities stay unchanged and authoritative in
 * the reviewed takeoff/BBS pipeline. No ET code, assets, or branding is used.
 *
 * Geometry is in metres, Z-up. Rendering is dependency-free SVG polygons
 * (orthographic projection, painter's algorithm), matching the lightweight
 * custom-projection approach rather than adding a WebGL dependency.
 */

export type Vec3 = [number, number, number];
export type ElementType = "column" | "beam" | "slab";

export interface StructuralElement {
  id: string;
  type: ElementType;
  label: string;
  min: Vec3;
  max: Vec3;
  /** Beams/columns: member length in metres. Slabs: panel area in m². */
  length_m?: number;
  area_m2?: number;
}

export interface StructuralModelParams {
  baysX: number;
  baysY: number;
  floors: number;
  baySpacingX_m: number;
  baySpacingY_m: number;
  floorHeight_m: number;
  columnSize_mm: number;
  beamWidth_mm: number;
  beamDepth_mm: number;
  slabThickness_mm: number;
  showColumns: boolean;
  showBeams: boolean;
  showSlabs: boolean;
}

export interface ProjectedFace {
  elementId: string;
  label: string;
  type: ElementType;
  /** Screen-space model coordinates (x right, y up), metres. */
  points: { x: number; y: number }[];
  fill: string;
  depth: number;
}

const BASE_RGB: Record<ElementType, [number, number, number]> = {
  column: [37, 99, 235],
  beam: [217, 119, 6],
  slab: [148, 163, 184],
};

// Fixed world-space light direction (from upper front-left).
const LIGHT: Vec3 = [-0.45, -0.35, 0.82];

function box(
  elements: StructuralElement[],
  type: ElementType,
  id: string,
  label: string,
  min: Vec3,
  max: Vec3,
  extra: Partial<StructuralElement> = {},
) {
  elements.push({ id, type, label, min, max, ...extra });
}

/** Generate a schematic reinforced-concrete frame (columns, beams, slabs). */
export function generateStructuralModel(p: StructuralModelParams): StructuralElement[] {
  const elements: StructuralElement[] = [];
  const col = p.columnSize_mm / 1000;
  const bw = p.beamWidth_mm / 1000;
  const bd = p.beamDepth_mm / 1000;
  const slab = p.slabThickness_mm / 1000;
  const gridX = Array.from({ length: p.baysX + 1 }, (_, i) => i * p.baySpacingX_m);
  const gridY = Array.from({ length: p.baysY + 1 }, (_, j) => j * p.baySpacingY_m);

  for (let f = 0; f < p.floors; f++) {
    const z0 = f * p.floorHeight_m;
    const zTop = (f + 1) * p.floorHeight_m;
    const level = f + 1;

    if (p.showColumns) {
      gridX.forEach((x, i) => {
        gridY.forEach((y, j) => {
          box(
            elements, "column",
            `C-L${level}-X${i + 1}Y${j + 1}`,
            `Column L${level} (grid X${i + 1}, Y${j + 1})`,
            [x - col / 2, y - col / 2, z0],
            [x + col / 2, y + col / 2, zTop],
            { length_m: p.floorHeight_m },
          );
        });
      });
    }

    if (p.showBeams) {
      // Beams along X at every grid-Y line, per bay.
      gridY.forEach((y, j) => {
        for (let i = 0; i < p.baysX; i++) {
          box(
            elements, "beam",
            `BX-L${level}-Y${j + 1}-B${i + 1}`,
            `Beam (X-dir) L${level} Y${j + 1} bay ${i + 1}`,
            [gridX[i], y - bw / 2, zTop - bd],
            [gridX[i + 1], y + bw / 2, zTop],
            { length_m: p.baySpacingX_m },
          );
        }
      });
      // Beams along Y at every grid-X line, per bay.
      gridX.forEach((x, i) => {
        for (let j = 0; j < p.baysY; j++) {
          box(
            elements, "beam",
            `BY-L${level}-X${i + 1}-B${j + 1}`,
            `Beam (Y-dir) L${level} X${i + 1} bay ${j + 1}`,
            [x - bw / 2, gridY[j], zTop - bd],
            [x + bw / 2, gridY[j + 1], zTop],
            { length_m: p.baySpacingY_m },
          );
        }
      });
    }

    if (p.showSlabs) {
      for (let i = 0; i < p.baysX; i++) {
        for (let j = 0; j < p.baysY; j++) {
          box(
            elements, "slab",
            `S-L${level}-X${i + 1}Y${j + 1}`,
            `Slab L${level} (bay X${i + 1}, Y${j + 1})`,
            [gridX[i], gridY[j], zTop - slab],
            [gridX[i + 1], gridY[j + 1], zTop],
            { area_m2: p.baySpacingX_m * p.baySpacingY_m },
          );
        }
      }
    }
  }
  return elements;
}

export interface ModelSummary {
  columns: number;
  beams: number;
  slabs: number;
  totalBeamLength_m: number;
  totalColumnHeight_m: number;
  totalSlabArea_m2: number;
}

export function summarizeModel(elements: StructuralElement[]): ModelSummary {
  const summary: ModelSummary = {
    columns: 0, beams: 0, slabs: 0,
    totalBeamLength_m: 0, totalColumnHeight_m: 0, totalSlabArea_m2: 0,
  };
  for (const el of elements) {
    if (el.type === "column") {
      summary.columns++;
      summary.totalColumnHeight_m += el.length_m ?? 0;
    } else if (el.type === "beam") {
      summary.beams++;
      summary.totalBeamLength_m += el.length_m ?? 0;
    } else {
      summary.slabs++;
      summary.totalSlabArea_m2 += el.area_m2 ?? 0;
    }
  }
  summary.totalBeamLength_m = Math.round(summary.totalBeamLength_m * 1000) / 1000;
  summary.totalColumnHeight_m = Math.round(summary.totalColumnHeight_m * 1000) / 1000;
  summary.totalSlabArea_m2 = Math.round(summary.totalSlabArea_m2 * 100) / 100;
  return summary;
}

// ── Orthographic projection ───────────────────────────────────────────────────

const FACE_DEFS: { normal: Vec3; corners: [number, number, number][] }[] = [
  { normal: [0, 0, 1], corners: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]] },   // top
  { normal: [0, 0, -1], corners: [[0, 0, 0], [0, 1, 0], [1, 1, 0], [1, 0, 0]] },  // bottom
  { normal: [1, 0, 0], corners: [[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]] },   // +X
  { normal: [-1, 0, 0], corners: [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]] },  // -X
  { normal: [0, 1, 0], corners: [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1]] },   // +Y
  { normal: [0, -1, 0], corners: [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]] },  // -Y
];

function dot(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function cornerPoint(el: StructuralElement, c: [number, number, number]): Vec3 {
  return [
    el.min[0] + c[0] * (el.max[0] - el.min[0]),
    el.min[1] + c[1] * (el.max[1] - el.min[1]),
    el.min[2] + c[2] * (el.max[2] - el.min[2]),
  ];
}

function shade(type: ElementType, normal: Vec3): string {
  const [r, g, b] = BASE_RGB[type];
  const factor = 0.52 + 0.55 * Math.max(0, dot(normal, LIGHT));
  const clamp = (v: number) => Math.min(255, Math.round(v * factor));
  return `rgb(${clamp(r)},${clamp(g)},${clamp(b)})`;
}

/**
 * Project the model to visible faces for the given view angles.
 * Returned faces are sorted far→near for painter's-algorithm drawing.
 */
export function buildFaces(
  elements: StructuralElement[],
  azimuthDeg: number,
  elevationDeg: number,
): ProjectedFace[] {
  const a = (azimuthDeg * Math.PI) / 180;
  const e = (elevationDeg * Math.PI) / 180;
  const right: Vec3 = [-Math.sin(a), Math.cos(a), 0];
  const up: Vec3 = [-Math.cos(a) * Math.sin(e), -Math.sin(a) * Math.sin(e), Math.cos(e)];
  const viewer: Vec3 = [Math.cos(a) * Math.cos(e), Math.sin(a) * Math.cos(e), Math.sin(e)];

  const faces: ProjectedFace[] = [];
  for (const el of elements) {
    for (const def of FACE_DEFS) {
      if (dot(def.normal, viewer) <= 0.001) continue; // back-facing
      const pts3d = def.corners.map((c) => cornerPoint(el, c));
      const points = pts3d.map((p) => ({ x: dot(p, right), y: dot(p, up) }));
      const depth = pts3d.reduce((sum, p) => sum + dot(p, viewer), 0) / pts3d.length;
      faces.push({
        elementId: el.id,
        label: el.label,
        type: el.type,
        points,
        fill: shade(el.type, def.normal),
        depth,
      });
    }
  }
  faces.sort((f1, f2) => f1.depth - f2.depth);
  return faces;
}
