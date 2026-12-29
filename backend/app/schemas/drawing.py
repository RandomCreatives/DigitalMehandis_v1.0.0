from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class DrawingOut(BaseModel):
    id: UUID
    project_id: UUID
    filename: str
    file_size_mb: float | None
    category: str | None
    page_count: int | None
    scale: str | None
    title_block_text: str | None
    user_notes: str | None
    upload_metadata: dict | None = None
    converted_dxf_path: str | None = None
    conversion_status: str | None = None
    conversion_error: str | None = None
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class DrawingUpdate(BaseModel):
    category: str | None = None
    user_notes: str | None = None
    scale: str | None = None

class DrawingMetadataUpdate(BaseModel):
    """Dev Concepts parameters captured at the Define Parameter step.

    Storing them on the drawing lets extraction run later (Import & Extract)
    with the same metadata-aware takeoff as an auto-processed upload.
    """
    upload_metadata: dict | None = None

class DXFLayerOut(BaseModel):
    id: UUID
    layer_name: str
    entity_count: int
    classified_as: str | None
    confidence: float
    strategy_used: str | None
    is_ignored: bool
    user_override: str | None

    model_config = {"from_attributes": True}

class DXFBlockOut(BaseModel):
    id: UUID
    block_name: str
    count: int
    classified_as: str | None
    confidence: float

    model_config = {"from_attributes": True}

class DXFLayerUpdate(BaseModel):
    user_override: str | None = None
    is_ignored: bool | None = None

class DXFBlockUpdate(BaseModel):
    user_override: str | None = None # We should add user_override to DXFBlock model too

class ConversionRequest(BaseModel):
    """Manual overrides for the takeoff multipliers.

    All fields are optional: when omitted (or None), the conversion service
    reads the values from the drawing's upload_metadata (the Dev Concepts
    dialogue) instead. Pass a value explicitly only to override what the
    dialogue captured.
    """
    wall_height: float | None = None
    slab_thickness: float | None = None
    floor_count: float | None = None
    beam_width: float | None = None
    beam_depth: float | None = None

class QuantitySuggestionOut(BaseModel):
    id: UUID
    project_id: UUID
    drawing_id: UUID
    discipline: str
    task_key: str
    task_label: str | None
    source_layer: str | None
    source_block: str | None
    entity_count: int
    raw_value: float
    final_value: float
    unit: str
    multiplier: float
    formula_applied: str | None
    boq_location: str | None = None
    suggested_rate_id: UUID | None
    confidence: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}

class QuantitySuggestionReview(BaseModel):
    status: str # APPROVED, REJECTED, EDITED
    final_quantity: float | None = None
    notes: str | None = None
