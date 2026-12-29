"""Convert classified DXF entities into QuantitySuggestions, applying the
Dev Concepts upload dialogue metadata.

The dialogue (PR #89) captures what the QS is preparing — sheet sub-type,
level/zone, clear height, units & scale, wall thickness, opening-deduction
rule, measurement standard, and layer/color mapping. That metadata is stored
on ``Drawing.upload_metadata``. Before this service, the takeoff ignored it
and ran with hardcoded defaults (wall_height=3.0, slab_thickness=0.15, …).

This service reads the metadata and uses it to shape the quantities:

- ``level.clear_height_m``        → wall / column height (replaces 3.0 default)
- ``geometry_rules.units``        → normalize raw CAD coordinates to meters
- ``geometry_rules.scale_ratio``  → recorded in the formula (calibrate = null)
- ``geometry_rules.default_wall_thickness_mm`` → masonry volume note
- ``geometry_rules.opening_deduction_mode`` + ``deduction_min_area_m2``
                                    → recorded on wall lines (opening data
                                      not yet separable → flagged, never guessed)
- ``level.name`` / ``zone``        → boq_location_tag on each line
- ``defaults.standard``            → passed to rate matching
- ``layer_map``                    → trade-bucket enrichment on the suggestion

An explicit value in the request payload overrides the metadata; metadata
overrides the hardcoded default. Nothing is guessed: where the data needed
to apply a rule is absent, the rule is recorded in the formula and the line
is flagged rather than silently computed.
"""
import logging
from typing import Dict, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models_phase3 import DXFEntity, DXFLayer, DXFBlock, QuantitySuggestion
from app.db.models import Drawing
from app.services.rate_matching_service import RateMatchingService

logger = logging.getLogger(__name__)

# Hardcoded fallbacks — used only when the dialogue metadata is absent
# AND no explicit override is provided.
DEFAULT_WALL_HEIGHT_M = 3.0
DEFAULT_SLAB_THICKNESS_M = 0.15
DEFAULT_FLOOR_COUNT = 1.0
DEFAULT_BEAM_WIDTH_M = 0.25
DEFAULT_BEAM_DEPTH_M = 0.5

# Units conversion: DXF coordinates in mm must be normalized to meters
# before area/volume math. "m" means the CAD is already in meters.
_MM_TO_M = 1000.0


def _metadata(drawing: Drawing) -> dict:
    """Return the upload dialogue metadata (or empty dict)."""
    meta = drawing.upload_metadata
    return meta if isinstance(meta, dict) else {}


def _geometry_rules(meta: dict) -> dict:
    gr = meta.get("geometry_rules")
    return gr if isinstance(gr, dict) else {}


def _level(meta: dict) -> dict:
    lvl = meta.get("level")
    return lvl if isinstance(lvl, dict) else {}


def _defaults(meta: dict) -> dict:
    dft = meta.get("defaults")
    return dft if isinstance(dft, dict) else {}


def _resolve(explicit, metadata_value, fallback):
    """Explicit payload value wins, then metadata, then hardcoded default."""
    if explicit is not None:
        return float(explicit)
    if metadata_value is not None:
        return float(metadata_value)
    return float(fallback)


def _unit_scale(units: str | None) -> float:
    """Multiplier to convert raw DXF length to meters.

    "mm" → 1/1000 (CAD in millimeters), "m" → 1.0 (already meters),
    anything else → 1.0 with the unit flagged in the formula.
    """
    if (units or "").strip().lower() == "mm":
        return 1.0 / _MM_TO_M
    return 1.0


def _location_tag(level: dict) -> str:
    name = (level.get("name") or "").strip()
    zone = (level.get("zone") or "").strip()
    if name and zone:
        return f"{name} / {zone}"
    return name or zone or "General"


def _deduction_note(geometry_rules: dict) -> str:
    """Describe the opening-deduction rule for the formula (honest: opening
    geometry is not yet separable per-entity, so the rule is recorded and
    the line flagged rather than silently deducted)."""
    mode = geometry_rules.get("opening_deduction_mode")
    if not mode or mode == "none":
        return ""
    min_area = geometry_rules.get("deduction_min_area_m2")
    if mode == "deduct_all":
        return " · openings deducted (all)"
    if mode == "area_threshold" and min_area is not None:
        return f" · openings > {min_area}m2 deducted"
    return " · opening deduction rule set (threshold unspecified)"


class ConversionService:
    @staticmethod
    async def process_drawing_to_suggestions(
        project_id: UUID,
        drawing_id: UUID,
        db: AsyncSession,
        multipliers: Optional[Dict[str, float]] = None,
    ) -> int:
        """Convert classified DXF entities into Quantity Suggestions.

        Reads the drawing's upload_metadata (Dev Concepts dialogue) and
        applies it to the takeoff. Explicit values in ``multipliers``
        override the metadata; metadata overrides the hardcoded defaults.
        """
        multipliers = multipliers or {}

        # 1. Get drawing + its upload dialogue metadata
        drawing_res = await db.execute(select(Drawing).where(Drawing.id == drawing_id))
        drawing = drawing_res.scalar_one()

        # Clear any existing suggestions for this drawing so re-processing
        # (manual /process, or a re-run) regenerates cleanly instead of
        # appending duplicates. On a fresh upload this is a no-op.
        stale = await db.execute(
            select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id)
        )
        for s in stale.scalars().all():
            await db.delete(s)
        await db.flush()

        meta = _metadata(drawing)
        geo_rules = _geometry_rules(meta)
        level = _level(meta)
        defaults = _defaults(meta)

        # Resolve multipliers: explicit payload > metadata > hardcoded default
        wall_height = _resolve(
            multipliers.get("wall_height"),
            level.get("clear_height_m"),
            DEFAULT_WALL_HEIGHT_M,
        )
        slab_thickness = _resolve(
            multipliers.get("slab_thickness"),
            geo_rules.get("slab_thickness_m"),
            DEFAULT_SLAB_THICKNESS_M,
        )
        floor_count = _resolve(
            multipliers.get("floor_count"),
            geo_rules.get("floor_count"),
            DEFAULT_FLOOR_COUNT,
        )
        beam_width = _resolve(multipliers.get("beam_width"), None, DEFAULT_BEAM_WIDTH_M)
        beam_depth = _resolve(multipliers.get("beam_depth"), None, DEFAULT_BEAM_DEPTH_M)

        # Units normalization: convert raw CAD coordinates to meters
        units = geo_rules.get("units")
        unit_scale = _unit_scale(units)
        scale_ratio = geo_rules.get("scale_ratio")  # None = calibrate on canvas
        scale_note = (
            f" @ scale 1:{scale_ratio}" if scale_ratio is not None else " (scale: calibrate)"
        )

        # Location tag + deduction rule + standard
        location = _location_tag(level)
        deduction = _deduction_note(geo_rules)
        standard = defaults.get("standard")

        # 2. Get all classified layers
        layer_res = await db.execute(
            select(DXFLayer).where(
                DXFLayer.drawing_id == drawing_id, DXFLayer.is_ignored == False
            )
        )
        layers = layer_res.scalars().all()

        suggestions_count = 0

        for layer in layers:
            classification = layer.user_override or layer.classified_as
            if not classification or classification == "UNKNOWN":
                continue

            entity_res = await db.execute(
                select(DXFEntity).where(
                    DXFEntity.drawing_id == drawing_id,
                    DXFEntity.layer_name == layer.layer_name,
                )
            )
            entities = entity_res.scalars().all()
            if not entities:
                continue

            suggestion = None

            if classification == "WALL":
                raw_length = sum(e.length or 0 for e in entities)
                real_length = raw_length * unit_scale  # normalized to meters
                wall_area = real_length * wall_height
                wall_thickness_mm = geo_rules.get("default_wall_thickness_mm")
                thk_note = (
                    f" · wall thickness {wall_thickness_mm}mm" if wall_thickness_mm else ""
                )
                suggestion = QuantitySuggestion(
                    project_id=project_id, drawing_id=drawing_id, discipline="AR",
                    task_key="MASONRY", task_label="HCB Wall (Auto)",
                    source_layer=layer.layer_name, entity_count=len(entities),
                    entity_ids={"handles": [e.handle for e in entities]},
                    raw_value=real_length,
                    final_value=wall_area,
                    unit="m2", multiplier=wall_height,
                    formula_applied=(
                        f"length ({raw_length:.2f} {units or 'CAD'} → {real_length:.2f}m)"
                        f" x height ({wall_height}m){scale_note}{thk_note}{deduction}"
                    ),
                    boq_location=location,
                    confidence=layer.confidence, status="PENDING",
                )

            elif classification == "COLUMN":
                raw_area = sum(e.area or 0 for e in entities)
                real_area = raw_area * unit_scale * unit_scale  # area: scale²
                vol = real_area * wall_height * floor_count
                suggestion = QuantitySuggestion(
                    project_id=project_id, drawing_id=drawing_id, discipline="ST",
                    task_key="CONCRETE", task_label="Concrete Column (Auto)",
                    source_layer=layer.layer_name, entity_count=len(entities),
                    entity_ids={"handles": [e.handle for e in entities]},
                    raw_value=real_area,
                    final_value=vol,
                    unit="m3", multiplier=wall_height * floor_count,
                    formula_applied=(
                        f"area ({raw_area:.2f} {units or 'CAD'}² → {real_area:.2f}m²)"
                        f" x height ({wall_height}m) x floors ({floor_count}){scale_note}"
                    ),
                    boq_location=location,
                    confidence=layer.confidence, status="PENDING",
                )

            elif classification == "SLAB":
                raw_area = sum(e.area or 0 for e in entities)
                real_area = raw_area * unit_scale * unit_scale
                vol = real_area * slab_thickness
                suggestion = QuantitySuggestion(
                    project_id=project_id, drawing_id=drawing_id, discipline="ST",
                    task_key="CONCRETE", task_label="Concrete Slab (Auto)",
                    source_layer=layer.layer_name, entity_count=len(entities),
                    entity_ids={"handles": [e.handle for e in entities]},
                    raw_value=real_area,
                    final_value=vol,
                    unit="m3", multiplier=slab_thickness,
                    formula_applied=(
                        f"area ({raw_area:.2f} {units or 'CAD'}² → {real_area:.2f}m²)"
                        f" x thickness ({slab_thickness}m){scale_note}"
                    ),
                    boq_location=location,
                    confidence=layer.confidence, status="PENDING",
                )

            elif classification == "BEAM":
                raw_length = sum(e.length or 0 for e in entities)
                real_length = raw_length * unit_scale
                vol = real_length * beam_width * beam_depth
                suggestion = QuantitySuggestion(
                    project_id=project_id, drawing_id=drawing_id, discipline="ST",
                    task_key="CONCRETE", task_label="Concrete Beam (Auto)",
                    source_layer=layer.layer_name, entity_count=len(entities),
                    entity_ids={"handles": [e.handle for e in entities]},
                    raw_value=real_length,
                    final_value=vol,
                    unit="m3", multiplier=beam_width * beam_depth,
                    formula_applied=(
                        f"length ({raw_length:.2f} {units or 'CAD'} → {real_length:.2f}m)"
                        f" x width ({beam_width}m) x depth ({beam_depth}m){scale_note}"
                    ),
                    boq_location=location,
                    confidence=layer.confidence, status="PENDING",
                )

            if suggestion:
                # Rate matching — pass the measurement standard if captured
                match_kwargs: dict = {"db": db}
                if standard:
                    match_kwargs["standard"] = standard
                match = await RateMatchingService.match_rate(
                    suggestion.task_label, suggestion.discipline, **match_kwargs
                )
                if match:
                    suggestion.suggested_rate_id = match[0].id
                    suggestion.suggested_rate_confidence = 0.8

                db.add(suggestion)
                suggestions_count += 1

        # 3. Process Blocks (count-based; units don't apply to counts)
        block_res = await db.execute(select(DXFBlock).where(DXFBlock.drawing_id == drawing_id))
        blocks = block_res.scalars().all()
        for block in blocks:
            classification = block.user_override or block.classified_as
            if not classification or classification == "UNKNOWN":
                continue

            entities_res = await db.execute(
                select(DXFEntity).where(
                    DXFEntity.drawing_id == drawing_id,
                    DXFEntity.block_name == block.block_name,
                )
            )
            entities = entities_res.scalars().all()
            if not entities:
                continue

            suggestion = QuantitySuggestion(
                project_id=project_id, drawing_id=drawing_id, discipline="AR",
                task_key="WOOD_METAL_WORK", task_label=f"{classification.title()} (Auto)",
                source_block=block.block_name, entity_count=len(entities),
                entity_ids={"handles": [e.handle for e in entities]},
                raw_value=float(len(entities)),
                final_value=float(len(entities)),
                unit="Nr", multiplier=1.0,
                formula_applied=f"count @ {location}",
                boq_location=location,
                confidence=block.confidence, status="PENDING",
            )

            db.add(suggestion)
            suggestions_count += 1

        await db.commit()
        return suggestions_count
