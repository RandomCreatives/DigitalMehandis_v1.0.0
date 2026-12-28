"""Add boq_location to quantity_suggestions

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-28

The Dev Concepts upload dialogue captures level.name / level.zone. The
conversion service (PR #93) stamps that as a boq_location on every
quantity suggestion so each line traces to where it sits on site.

Idempotent: the column is added only when absent.
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def _column_exists(table: str, column: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    if not _column_exists("quantity_suggestions", "boq_location"):
        op.add_column(
            "quantity_suggestions",
            sa.Column("boq_location", sa.String(length=100), nullable=True),
        )


def downgrade() -> None:
    if _column_exists("quantity_suggestions", "boq_location"):
        op.drop_column("quantity_suggestions", "boq_location")
