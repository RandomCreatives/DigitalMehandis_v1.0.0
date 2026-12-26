from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.constants import BAR_DIAMETERS


class BBSBarCreate(BaseModel):
    member_name: str
    bar_diameter_mm: int
    bar_shape: str
    quantity: int
    clear_length_m: float
    hook_length_mm: int = 0
    bend_deduction_mm: int = 0
    cover_top_mm: int = 50
    cover_bottom_mm: int = 50
    section: str | None = None
    notes: str | None = None
    standard: str = "EBCS_3"


class BBSBarUpdate(BaseModel):
    member_name: str | None = None
    bar_diameter_mm: int | None = None
    bar_shape: str | None = None
    quantity: int | None = None
    clear_length_m: float | None = None
    hook_length_mm: int | None = None
    cover_top_mm: int | None = None
    cover_bottom_mm: int | None = None
    section: str | None = None
    notes: str | None = None


class BBSBarOut(BaseModel):
    id: UUID
    project_id: UUID
    bar_mark: str | None
    member_name: str
    bar_diameter_mm: int
    bar_shape: str
    quantity: int
    clear_length_m: float
    hook_length_mm: int
    cover_top_mm: int
    cover_bottom_mm: int
    lap_length_mm: int | None
    cutting_length_m: float | None = None
    weight_per_unit_kg: float | None = None
    total_weight_kg: float | None = None
    section: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CuttingListItem(BaseModel):
    diameter_mm: int
    cutting_length_m: float
    total_qty: int
    total_weight_kg: float


class DiameterSummaryItem(BaseModel):
    diameter_mm: int
    total_qty: int
    total_weight_kg: float


class BBSSectionSchedule(BaseModel):
    section: str
    rows: list[BBSBarOut]
    subtotal_kg: float
    total_qty: int


class BBSScheduleOut(BaseModel):
    """Ethiopian-format Bar Bending Schedule (grouped + subtotalled)."""

    sections: list[BBSSectionSchedule]
    by_diameter: list[DiameterSummaryItem]
    grand_total_kg: float
    total_qty: int


# ── Beam detailing (Structural POC, clean-room implementation) ────────────────

class BeamDetailingRequest(BaseModel):
    """Validated beam input. Bar sizes/counts are engineer/QS inputs;
    nothing here derives or approves a structural design."""

    member_name: str = Field(min_length=1, max_length=50, examples=["B1"])
    clear_span_m: float = Field(gt=0, le=30)
    width_mm: int = Field(gt=0, le=5000)
    depth_mm: int = Field(gt=0, le=5000)
    cover_mm: int = Field(gt=0, le=500)
    bottom_bar_diameter_mm: int
    bottom_bar_count: int = Field(ge=1, le=12)
    top_bar_diameter_mm: int
    top_bar_count: int = Field(ge=0, le=12)
    stirrup_diameter_mm: int
    stirrup_spacing_mm: int = Field(gt=0, le=1000)
    section: str = "SUPERSTRUCTURE"
    standard: str = "EBCS_3"

    @field_validator(
        "bottom_bar_diameter_mm", "top_bar_diameter_mm", "stirrup_diameter_mm"
    )
    @classmethod
    def _diameter_supported(cls, value: int) -> int:
        if value not in BAR_DIAMETERS:
            raise ValueError(
                f"Unsupported diameter {value}mm; use one of {BAR_DIAMETERS}"
            )
        return value

    @field_validator("section")
    @classmethod
    def _section_valid(cls, value: str) -> str:
        value = value.upper()
        if value not in {"SUBSTRUCTURE", "SUPERSTRUCTURE"}:
            raise ValueError("section must be SUBSTRUCTURE or SUPERSTRUCTURE")
        return value

    @model_validator(mode="after")
    def _geometry_fits(self) -> "BeamDetailingRequest":
        if 2 * self.cover_mm >= min(self.width_mm, self.depth_mm):
            raise ValueError(
                "cover_mm must be less than half the smaller section dimension"
            )
        inner_width = self.width_mm - 2 * (self.cover_mm + self.stirrup_diameter_mm)
        for label, count, diameter in (
            ("bottom", self.bottom_bar_count, self.bottom_bar_diameter_mm),
            ("top", self.top_bar_count, self.top_bar_diameter_mm),
        ):
            if count == 0:
                continue
            # Side-by-side fit inside the links, allowing at least one bar
            # diameter clear gap between bars (detailing check, not design).
            required = count * diameter + (count - 1) * diameter
            if required > inner_width:
                raise ValueError(
                    f"{label} bars do not fit inside the links: need {required}mm, "
                    f"only {inner_width}mm available inside the stirrups"
                )
        return self


class BeamBarLine(BaseModel):
    role: str  # BOTTOM | TOP | STIRRUP
    bar_diameter_mm: int
    quantity: int
    bar_shape: str
    clear_length_m: float
    hook_length_mm: int
    perimeter_mm: float | None = None
    cutting_length_m: float
    weight_per_unit_kg: float
    total_weight_kg: float
    lap_length_mm: int | None = None


class DrawingPrimitive(BaseModel):
    type: str  # rect | line | text
    x1: float
    y1: float
    x2: float | None = None
    y2: float | None = None
    text: str | None = None
    role: str | None = None


class BeamDrawing(BaseModel):
    width: int
    height: int
    primitives: list[DrawingPrimitive]


class BeamDetailingOut(BaseModel):
    member_name: str
    clear_span_m: float
    width_mm: int
    depth_mm: int
    cover_mm: int
    section: str
    standard: str
    lines: list[BeamBarLine]
    total_weight_kg: float
    stirrup_count: int
    stirrup_positions_mm: list[float]
    warnings: list[str]
    drawing: BeamDrawing
    dxf_content: str
    disclaimer: str


class BeamDetailingSaveOut(BaseModel):
    message: str
    bars_created: int
    bars: list[BBSBarOut]
    beam: BeamDetailingOut
