"""Add upload_metadata to drawings + Stage A provenance columns to federated_quantities

Revision ID: 0004
Revises: 290b7209b478
Create Date: 2026-12-28

Two schema gaps between the ORM models and the production database:

1. ``drawings.upload_metadata`` (PR #89) — Dev Concepts upload dialogue
   payload (sheet subtype, level/zone, geometry rules, defaults, layer map).
2. ``federated_quantities`` provenance columns (PR #85 Stage A):
   ``quantity_suggestion_id``, ``source_pool``, ``source_ref``, ``item_key`` —
   which review pool a federated row came from + its immutable source
   reference, so promotion is idempotent and traceable.

Columns are added only when absent, so the migration is safe to run on a
database that already had them applied manually (prod drift protection).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "290b7209b478"
branch_labels = None
depends_on = None


def _column_exists(table: str, column: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    # ── drawings.upload_metadata ──────────────────────────────────────────────
    if not _column_exists("drawings", "upload_metadata"):
        op.add_column(
            "drawings",
            sa.Column(
                "upload_metadata",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=True,
            ),
        )

    # ── federated_quantities provenance (Stage A) ────────────────────────────
    fq_cols = {
        "quantity_suggestion_id": sa.Column(
            "quantity_suggestion_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("quantity_suggestions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        "source_pool": sa.Column("source_pool", sa.String(length=30), nullable=True),
        "source_ref": sa.Column("source_ref", sa.String(length=64), nullable=True),
        "item_key": sa.Column("item_key", sa.String(length=150), nullable=True),
    }
    for name, column in fq_cols.items():
        if not _column_exists("federated_quantities", name):
            op.add_column("federated_quantities", column)


def downgrade() -> None:
    if _column_exists("drawings", "upload_metadata"):
        op.drop_column("drawings", "upload_metadata")
    for name in ("item_key", "source_ref", "source_pool", "quantity_suggestion_id"):
        if _column_exists("federated_quantities", name):
            op.drop_column("federated_quantities", name)
