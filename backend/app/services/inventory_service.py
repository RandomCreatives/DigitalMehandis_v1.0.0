"""Drawing element inventory — what drawing is this, and what's on it?

Stage: AR + ST only (2026-12-28). When a drawing is uploaded, the system
must differentiate ARCHITECTURAL vs STRUCTURAL and report a census of
elements: structural (foundations, floor slabs, columns, beams, shear
walls, staircases) — the input to BBS in Sub/Super — and architectural
(walls, windows, doors, rooms) — the inputs to the areal tasks
(blockwork, finishing, glazing).

Counting follows the labeled-documents principle: layers, block names,
mark texts and closed shapes are the labeled data taken off the drawing;
each element reports its count + method + evidence, never a silent
number. Counts are candidate census (to be confirmed by QS review),
not approved quantities.
"""
from __future__ import annotations

import re
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_phase3 import DXFLayer, DXFBlock, DXFEntity

# ── Vocabulary ────────────────────────────────────────────────────────────────

# Element families: structural first (BBS-facing), then architectural (areal tasks).
VOCAB: dict[str, dict] = {
    # ── Structural ──
    "foundation_pads": {
        "block": r"(?:FOUNDATION|FOUND|FOOTING|FOOT|BASE|PAD)[_-]?(?:PAD|PLAN|FOOT|FOUNDATION|FOUND|FOOTING|BASE|FOOT|PAD)|^FOUNDATION$|^FOOTING$",
        "layer": r"^(?:FOUNDATION|FOUND|FOOTING|FOOT|BASE|PAD)[_-]?(?:PAD|PLAN|FOOT|FOUNDATION|FOUND|FOOTING|BASE)|^FOUNDATION$|^FOOTING$",
        "text": r"^[Ff]\d+[-.]",
        "shapes": True,
    },
    "columns": {
        "block": r"^(?:COL|COLUMN|K|C)[_-]?\d*(?:[_-]?\d+)*$|^(?:COL|COLUMN)",
        "layer": r"^(?:COL|COLUMN)",
        "text": r"^[CK]\d+[-.]?\d*$",
        "shapes": True,
    },
    "beams": {
        "block": r"^(?:B[Ee]AM|B)[_-]?\d*(?:[_-]?\d+)*$|^(?:B[Ee]AM)",
        "layer": r"^(?:B[Ee]AM|GRID_BEAM)",
        "text": r"^B\d+[-.]?\d*$",
        "shapes": True,
    },
    "slabs": {
        "block": r"^(?:SLAB|FLOOR|ROOF)[_-]?(?:SLAB|FLOOR|ROOF)?|^SLAB|^FLOOR",
        "layer": r"^(?:SLAB|FLOOR|ROOF)[_-]?(?:SLAB|FLOOR|ROOF)?|^ROOF$",
        "text": r"^S\d+$|^SL\d+$",
        "shapes": True,
    },
    "shear_walls": {
        "block": r"^(?:SHEAR|SW)[_-]?(?:WALL|W)?|^(?:SHEAR|SW)",
        "layer": r"^(?:SHEAR|SW)[_-]?(?:WALL|W)?|^(?:SHEAR|SW)",
        "text": r"^SW\d+$",
        "shapes": True,
    },
    "staircases": {
        "block": r"^(?:STAIR|ST)[_-]?(?:CASE|FLIGHT|STAIR)?|^(?:STAIR|ST)",
        "layer": r"^(?:STAIR|ST)[_-]?(?:CASE|FLIGHT|STAIR)?|^(?:STAIR|ST)",
        "text": r"^STAIR\d*$|^ST\d+$",
        "shapes": True,
    },
    # ── Architectural ──
    "walls_external": {
        "block": r"^(?:EXT|EXTERNAL)[_-]?WALL|^E[_-]?WALL|^EXT[_-]?W",
        "layer": r"^(?:EXT|EXTERNAL)[_-]?WALL|^E[_-]?WALL",
        "text": r"^E[Ww]\d+$",
        "shapes": True,
        "lines": True,
    },
    "walls_internal": {
        "block": r"^(?:INT|INTERNAL)[_-]?WALL|^I[_-]?WALL|^INT[_-]?W",
        "layer": r"^(?:INT|INTERNAL)[_-]?WALL|^I[_-]?WALL",
        "text": r"^I[Ww]\d+$",
        "shapes": True,
        "lines": True,
    },
    "windows": {
        "block": r"^(?:WIN|WINDOW|GLASS)[_-]?(?:DOW|W)?|^(?:WIN|WINDOW|GLASS)",
        "layer": r"^(?:WIN|WINDOW|GLASS)[_-]?(?:DOW|W)?|^(?:WIN|WINDOW|GLASS)",
        "text": r"^W\d+[-.]?\d*$",
        "shapes": True,
    },
    "doors": {
        "block": r"^(?:DOOR|DR)[_-]?\d*(?:[_-]?\d+)*$|^(?:DOOR|DR)",
        "layer": r"^(?:DOOR|DR)[_-]?\d*(?:[_-]?\d+)*$|^(?:DOOR|DR)",
        "text": r"^D\d+[-.]?\d*$",
        "shapes": True,
    },
    "rooms": {
        "block": r"^(?:ROOM|SPACE)[_-]?\d*$|^(?:ROOM|SPACE)",
        "layer": r"^(?:ROOM|SPACE)[_-]?\d*$|^(?:ROOM|SPACE)",
        "text": r"^R\d+$",
        "shapes": False,
    },
}

DISCIPLINE_AR = "ARCHITECTURAL"
DISCIPLINE_ST = "STRUCTURAL"
DISCIPLINE_MIXED = "MIXED"
DISCIPLINE_UNCLEAR = "UNCLEAR"

_ST_FILENAME = re.compile(r"(^|[_-])(ST|STR|STRUCT)([_-]|$)", re.I)
_AR_FILENAME = re.compile(r"(^|[_-])(AR|ARC|ARCH)([_-]|$)", re.I)
_ST_TEXT = re.compile(
    r"\b(structural|st\.|struct\.|foundation|footing|rebar|shear wall|column plan|"
    r"bar bending|b\.b\.s|bbs)\b", re.I)
_AR_TEXT = re.compile(
    r"\b(architectural|arch\.|ar\.|floor plan|elevation|section \d|finishing|"
    r"layout plan)\b", re.I)


def _compile(*patterns: str) -> list[re.Pattern]:
    return [re.compile(p, re.I) for p in patterns if p]


def _count_by_blocks(block_summaries: dict[str, int], patterns: list[re.Pattern]) -> int:
    total, matched = 0, []
    for name, count in block_summaries.items():
        if any(p.search(name) for p in patterns):
            total += count
            matched.append(name)
    return total, matched


def _count_by_entities(entities: list[DXFEntity], patterns: list[re.Pattern]) -> tuple[int, list[str]]:
    total = 0
    layers_matched: list[str] = []
    for e in entities:
        name = e.block_name or e.layer_name or ""
        if name and any(p.search(name) for p in patterns):
            total += 1
            if e.layer_name and e.layer_name not in layers_matched:
                layers_matched.append(e.layer_name)
    return total, layers_matched


def _unique_marks(texts: list[str | None], patterns: list[re.Pattern]) -> tuple[int, list[str]]:
    found: set[str] = set()
    for t in texts:
        if not t:
            continue
        if any(p.search(t.strip()) for p in patterns):
            found.add(t.strip())
    return len(found), sorted(found)


def _detect_discipline(
    filename: str, category: str | None, title_block: str | None,
    layer_names: list[str], block_names: list[str],
) -> dict:
    """Differentiate what drawing this is: AR, ST, MIXED, UNCLEAR.

    Evidence-based: filename hint → title block → content layers/blocks.
    Content always wins over filename (a mislabeled file must not mislead).
    """
    votes = {DISCIPLINE_AR: 0, DISCIPLINE_ST: 0}
    evidence: list[str] = []

    def _vote(disc: str, why: str, weight: int = 1) -> None:
        votes[disc] += weight
        evidence.append(f"{disc}: {why}")

    if _ST_FILENAME.search(filename or ""):
        _vote(DISCIPLINE_ST, "filename hint", 2)
    if _AR_FILENAME.search(filename or ""):
        _vote(DISCIPLINE_AR, "filename hint", 2)
    if (category or "").upper() in {"STRUCTURAL", "ARCHITECTURAL"}:
        _vote({"STRUCTURAL": DISCIPLINE_ST, "ARCHITECTURAL": DISCIPLINE_AR}[category.upper()],
              "upload category", 2)
    if title_block:
        if _ST_TEXT.search(title_block):
            _vote(DISCIPLINE_ST, "title block text")
        if _AR_TEXT.search(title_block):
            _vote(DISCIPLINE_AR, "title block text")

    st_content = _ST_TEXT.search(" ".join(layer_names + block_names))
    ar_content = _AR_TEXT.search(" ".join(layer_names + block_names))
    if st_content:
        _vote(DISCIPLINE_ST, f"content layers/blocks ({st_content.group(0)!r})", 3)
    if ar_content:
        _vote(DISCIPLINE_AR, f"content layers/blocks ({ar_content.group(0)!r})", 3)

    st_vocab = sum(1 for n in layer_names + block_names
                   if re.search(r"(?:COL|BEAM|SLAB|FOOT|FOUND|SHEAR|STAIR)", n, re.I))
    ar_vocab = sum(1 for n in layer_names + block_names
                   if re.search(r"(?:WALL|WINDOW|DOOR|ROOM|FLOOR_PLAN)", n, re.I))
    if st_vocab and not ar_vocab:
        _vote(DISCIPLINE_ST, f"element vocabulary ({st_vocab} structural layer/block names)", 2)
    elif ar_vocab and not st_vocab:
        _vote(DISCIPLINE_AR, f"element vocabulary ({ar_vocab} architectural layer/block names)", 2)

    # Content evidence is tracked separately from filename/category hints.
    # Content always wins: MIXED only when the content itself is mixed; a
    # one-sided content signal beats a conflicting filename/category.
    content_st = bool(st_content or (st_vocab and not ar_vocab))
    content_ar = bool(ar_content or (ar_vocab and not st_vocab))
    if content_st and content_ar:
        disc = DISCIPLINE_MIXED
    elif content_st:
        disc = DISCIPLINE_ST
    elif content_ar:
        disc = DISCIPLINE_AR
    else:
        if votes[DISCIPLINE_ST] == 0 and votes[DISCIPLINE_AR] == 0:
            return {"discipline": DISCIPLINE_UNCLEAR, "confidence": 0.0,
                    "evidence": evidence or ["no signals found"]}
        disc = DISCIPLINE_ST if votes[DISCIPLINE_ST] > 0 else DISCIPLINE_AR

    total = votes[DISCIPLINE_ST] + votes[DISCIPLINE_AR]
    conf = min(1.0, max(votes[DISCIPLINE_ST], votes[DISCIPLINE_AR]) / total)
    return {"discipline": disc, "confidence": round(conf, 2), "evidence": evidence}


async def analyze_drawing(drawing, db: AsyncSession) -> dict:
    """Build the element census for one drawing from stored DXF data."""
    layer_res = await db.execute(
        select(DXFLayer).where(DXFLayer.drawing_id == drawing.id))
    layers = list(layer_res.scalars().all())
    block_res = await db.execute(
        select(DXFBlock).where(DXFBlock.drawing_id == drawing.id))
    blocks = list(block_res.scalars().all())
    ent_res = await db.execute(
        select(DXFEntity).where(DXFEntity.drawing_id == drawing.id))
    entities = list(ent_res.scalars().all())

    if not entities and not blocks and not layers:
        return {
            "drawing_id": str(drawing.id),
            "filename": drawing.filename,
            "status": "NO_DXF_DATA",
            "detail": (
                "No DXF data stored for this drawing. DXF files are analyzed "
                "automatically; DWG files are view-only until server-side DWG "
                "extraction lands, so they cannot be inventoried yet."
            ),
        }

    layer_names = [l.layer_name for l in layers]
    block_names = [b.block_name for b in blocks]
    block_summary = {b.block_name: b.count for b in blocks}
    texts = [e.text_content for e in entities if e.text_content]

    discipline = _detect_discipline(
        drawing.filename, drawing.category, drawing.title_block_text,
        layer_names, block_names)

    elements: dict[str, dict] = {}
    for elem, spec in VOCAB.items():
        block_pats = _compile(spec["block"])
        layer_pats = _compile(spec["layer"])
        text_pats = _compile(spec["text"])

        by_block, blk_evidence = _count_by_blocks(block_summary, block_pats)
        by_shape, shp_evidence = _count_by_entities(
            [e for e in entities if e.entity_type in ("LWPOLYLINE", "POLYLINE", "CIRCLE")],
            layer_pats + block_pats)
        by_text, txt_evidence = _unique_marks(texts, text_pats)

        if by_block:
            method, count, evidence = "block_inserts", by_block, [f"block:{n}" for n in blk_evidence]
        elif by_shape:
            method, count, evidence = "closed_shapes_on_layers", by_shape, [f"layer:{n}" for n in shp_evidence]
        elif by_text:
            method, count, evidence = "mark_texts", by_text, [f"mark:{n}" for n in txt_evidence[:12]]
        else:
            method, count, evidence = "none_detected", 0, []

        elements[elem] = {
            "count": count,
            "method": method,
            "evidence": evidence,
            "status": "CANDIDATE" if count else "NOT_DETECTED",
        }

    # Levels (floors) from text marks: G+1, +2, F1, BASEMENT, ROOF etc.
    level_res = await db.execute(
        select(DXFEntity.text_content).where(
            DXFEntity.drawing_id == drawing.id,
            DXFEntity.text_content.is_not(None)))
    levels: list[str] = []
    for (t,) in level_res.all():
        if t and re.search(r"\b(G\+?\d|BASEMENT|GROUND|ROOF|FLOOR\s*\d|\+\d)\b", t, re.I):
            clean = t.strip()
            if clean not in levels:
                levels.append(clean)

    mapped_layers = sum(1 for l in layers if l.classified_as)
    return {
        "drawing_id": str(drawing.id),
        "filename": drawing.filename,
        "discipline": discipline["discipline"],
        "discipline_confidence": discipline["confidence"],
        "discipline_evidence": discipline["evidence"],
        "elements": elements,
        "levels_detected": levels,
        "totals": {
            "layers": len(layers),
            "blocks": len(blocks),
            "entities": len(entities),
            "mapped_layers": mapped_layers,
        },
        "note": (
            "Candidate census for QS review — counts feed the BBS (structural) "
            "and areal tasks (blockwork/finishing/glazing). Not approved quantities."
        ),
    }


async def persist_inventory(drawing_id: UUID, inventory: dict, db: AsyncSession):
    """Store/replace the inventory row for a drawing (idempotent)."""
    from app.db.models_phase3 import DrawingInventory

    res = await db.execute(
        select(DrawingInventory).where(DrawingInventory.drawing_id == drawing_id))
    existing = res.scalar_one_or_none()
    counts = {k: v["count"] for k, v in inventory.get("elements", {}).items()}
    if existing is None:
        existing = DrawingInventory(drawing_id=drawing_id)
        db.add(existing)
    existing.discipline = inventory.get("discipline")
    existing.discipline_confidence = inventory.get("discipline_confidence")
    existing.discipline_evidence_json = inventory.get("discipline_evidence", [])
    existing.counts_json = counts
    existing.elements_json = inventory.get("elements", {})
    existing.levels_json = inventory.get("levels_detected", [])
    existing.totals_json = inventory.get("totals", {})
    existing.status = inventory.get("status", "COMPLETED")
    existing.detail = inventory.get("detail")
