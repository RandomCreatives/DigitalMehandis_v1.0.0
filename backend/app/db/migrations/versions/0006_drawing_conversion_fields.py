"""Add DWG→DXF conversion tracking columns to drawings

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-21

DWG uploads are converted to DXF server-side (GNU libredwg) so they can
enter the same extraction/takeoff pipeline as DXF files. These columns
track the conversion: where the produced DXF lives (reused by manual
re-processing), the outcome of the last attempt, and any actionable
error for the user (e.g. DWG R2021 files that libredwg cannot read).

Idempotent: each column is added only when absent.
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def _column_exists(table: str, column: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    specs = [
        ("converted_dxf_path", sa.String(length=500)),
        ("conversion_status", sa.String(length=50)),
        ("conversion_error", sa.Text()),
    ]
    for column, type_ in specs:
        if not _column_exists("drawings", column):
            op.add_column("drawings", sa.Column(column, type_, nullable=True))


def downgrade() -> None:
    for column, _ in [
        ("conversion_error", None),
        ("conversion_status", None),
        ("converted_dxf_path", None),
    ]:
        if _column_exists("drawings", column):
            op.drop_column("drawings", column)
