"""Auto-extract BBS bars from DXF rebar callouts.

Safety rules (learned the hard way — the previous MVP persisted
``bar_shape="00"`` with a fabricated 3.0 m length, which crashed
``BBSCalculator.enrich_bar`` and invented quantities):

- Never persist a bar whose shape is outside ``BAR_SHAPES``.
- Never fabricate a clear length. A longitudinal bar is created only when a
  nearby member polyline yields a plausible length; otherwise the callout is
  skipped (and logged) rather than guessed.
- Link callouts (``Y8@150``) are parsed but not turned into bars yet: a
  closed-link quantity needs the member perimeter and a spacing-based count,
  which belongs to the member-aware detailing step (ET-rules chaining).
- Diameter-only callouts (``Ø12``) are skipped because the bar count is
  unknown.
- Unsupported diameters (outside ``BAR_DIAMETERS``) are skipped so no bar
  ever gets a zero unit weight silently.

Drawing-unit assumption: persisted DXF entity coordinates are in drawing
units; structural DXFs are assumed millimetres (consistent with the
500-unit proximity limit). Lengths are divided by 1000 and flagged in the
bar notes for QS verification. Implausible results (< 0.1 m or > 100 m)
are rejected.
"""

import logging
import math
import re
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import BAR_DIAMETERS
from app.db.models import BBSBar
from app.db.models_phase3 import DXFEntity
from app.utils.bbs_calculator import BBSCalculator

logger = logging.getLogger(__name__)

SUPPORTED_DIAMETERS = set(BAR_DIAMETERS)
UNITS_PER_METRE = 1000.0  # drawing units assumed to be millimetres
PROXIMITY_LIMIT_UNITS = 500.0  # in assumed drawing units (mm)
MIN_CLEAR_LENGTH_M = 0.1
MAX_CLEAR_LENGTH_M = 100.0


class BBSExtractionService:
    @staticmethod
    async def extract_bbs_from_drawing(drawing_id: UUID, project_id: UUID, db: AsyncSession) -> int:
        """Create BBS bars from longitudinal rebar callouts near member polylines.

        Returns the number of bars created. Callouts that cannot be turned
        into a trustworthy bar (links, diameter-only, unsupported diameter,
        no nearby member, implausible length) are skipped, never guessed.
        """
        texts = (await db.execute(
            select(DXFEntity).where(
                DXFEntity.drawing_id == drawing_id,
                DXFEntity.entity_type.in_(["TEXT", "MTEXT"]),
            )
        )).scalars().all()

        members = (await db.execute(
            select(DXFEntity).where(
                DXFEntity.drawing_id == drawing_id,
                DXFEntity.entity_type.in_(["LWPOLYLINE", "POLYLINE"]),
            )
        )).scalars().all()

        existing = await db.scalar(
            select(func.count()).select_from(BBSBar).where(BBSBar.project_id == project_id)
        )
        next_mark = int(existing or 0) + 1

        bars_created = 0
        for text_entity in texts:
            content = (text_entity.text_content or "").strip()
            data = BBSExtractionService._parse_callout(content)
            if not data:
                continue

            if data["diameter"] not in SUPPORTED_DIAMETERS:
                logger.info("Skipping callout %r: unsupported diameter Ø%s", content, data["diameter"])
                continue

            if data["kind"] == "link":
                logger.info(
                    "Skipping link callout %r: closed-link quantities need member "
                    "perimeter/detailing (deferred to structural detailing step)",
                    content,
                )
                continue

            if not data.get("count"):
                logger.info("Skipping callout %r: bar count unknown (diameter-only)", content)
                continue

            member = BBSExtractionService._find_nearest(text_entity, members, limit=PROXIMITY_LIMIT_UNITS)
            length_m = BBSExtractionService._member_length_m(member) if member else None
            if length_m is None:
                logger.info(
                    "Skipping callout %r: no nearby member with a plausible length",
                    content,
                )
                continue

            member_name = member.layer_name or "Unknown Member"
            db.add(BBSBar(
                project_id=project_id,
                bar_mark=f"B{next_mark}",
                member_name=f"{member_name} (Auto)",
                bar_diameter_mm=data["diameter"],
                bar_shape="STRAIGHT",
                quantity=data["count"],
                clear_length_m=round(length_m, 3),
                lap_length_mm=BBSCalculator.calculate_lap_length(data["diameter"], "EBCS_3"),
                section="SUPERSTRUCTURE",
                notes=(
                    f"Auto-extracted from text '{content}' (handle {text_entity.handle}); "
                    f"length from nearest {member.entity_type} on layer '{member.layer_name}', "
                    f"drawing units assumed mm; section assumed SUPERSTRUCTURE — QS to verify "
                    f"before BBS sync."
                ),
            ))
            next_mark += 1
            bars_created += 1

        await db.commit()
        return bars_created

    @staticmethod
    def _parse_callout(text: str) -> Optional[Dict[str, Any]]:
        """Parse a rebar callout.

        Returns ``{"kind": "longitudinal", "count": int|None, "diameter": int}``,
        ``{"kind": "link", "count": None, "diameter": int, "spacing": int}``,
        or ``None`` when no callout pattern matches.
        """
        if not text:
            return None

        # 4%%c16 — AutoCAD diameter code
        m = re.search(r"(\d+)\s*%%c\s*(\d+)", text)
        if m:
            return {"kind": "longitudinal", "count": int(m.group(1)), "diameter": int(m.group(2))}

        # Y8@150 / Ø8@150 — transverse bars/links at spacing (checked before
        # count+diameter so "@150" is never misread as a bar diameter)
        m = re.search(r"[YyTtØφ]\s*(\d+)\s*@\s*(\d+)", text)
        if m:
            return {
                "kind": "link",
                "count": None,
                "diameter": int(m.group(1)),
                "spacing": int(m.group(2)),
            }

        # 4Y16 / 2T12 — count + diameter
        m = re.search(r"(\d+)\s*[YyTt]\s*(\d+)", text)
        if m:
            return {"kind": "longitudinal", "count": int(m.group(1)), "diameter": int(m.group(2))}

        # Ø16 — diameter only (count unknown)
        m = re.search(r"[Øφ]\s*(\d+)", text)
        if m:
            return {"kind": "longitudinal", "count": None, "diameter": int(m.group(1))}

        return None

    @staticmethod
    def _points_of(member: DXFEntity) -> List[Tuple[float, float]]:
        points: List[Tuple[float, float]] = []
        geometry = member.geometry_json or {}
        for p in geometry.get("points") or []:
            try:
                points.append((float(p[0]), float(p[1])))
            except (TypeError, ValueError, IndexError):
                continue
        return points

    @staticmethod
    def _member_length_m(member: Optional[DXFEntity]) -> Optional[float]:
        """Plausible clear length (metres) of a member polyline.

        Open polylines use their total path length; closed outlines (e.g. a
        beam drawn as a rectangle in plan) use the longest edge, which
        approximates the member span/depth. Drawing units are assumed mm.
        Returns ``None`` when no plausible length can be derived.
        """
        if member is None:
            return None

        points = BBSExtractionService._points_of(member)
        length_units: Optional[float] = None

        if len(points) >= 2:
            edges = [
                math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1])
                for i in range(len(points) - 1)
            ]
            if (member.geometry_json or {}).get("is_closed"):
                closing = math.hypot(points[0][0] - points[-1][0], points[0][1] - points[-1][1])
                length_units = max(edges + [closing])
            else:
                length_units = sum(edges)
        elif member.length:
            length_units = float(member.length)

        if not length_units:
            return None

        length_m = length_units / UNITS_PER_METRE
        if length_m < MIN_CLEAR_LENGTH_M or length_m > MAX_CLEAR_LENGTH_M:
            return None
        return length_m

    @staticmethod
    def _find_nearest(
        text_entity: DXFEntity,
        members: List[DXFEntity],
        limit: float,
    ) -> Optional[DXFEntity]:
        """Nearest member entity to a text entity (distance to nearest vertex)."""
        if text_entity.position_x is None or text_entity.position_y is None:
            return None

        tx, ty = float(text_entity.position_x), float(text_entity.position_y)
        best_member: Optional[DXFEntity] = None
        best_distance = limit

        for member in members:
            candidates = BBSExtractionService._points_of(member)
            if not candidates:
                if member.position_x is None or member.position_y is None:
                    continue
                candidates = [(float(member.position_x), float(member.position_y))]

            distance = min(math.hypot(tx - x, ty - y) for x, y in candidates)
            if distance < best_distance:
                best_distance = distance
                best_member = member

        return best_member
