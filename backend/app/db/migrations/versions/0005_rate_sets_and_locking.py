"""Rate sets: provenance, locking, and the repair trail

Makes the rate library trustworthy enough to price a tender from:

* ``rate_sources.source_date`` -- when the booklet was published, so
  "why did this number change?" always has an answer.
* ``rate_sources.is_locked`` / ``locked_at`` / ``locked_reason`` -- a tender
  priced on Q3 rates must not silently repoint to Q4.
* ``rate_items.repairs`` -- which OCR/repair steps produced the amount
  (e.g. "'I'->'1'", "space used as decimal point"), so any price can be
  audited back to the characters the scanner produced.
* ``rate_items.source_file`` -- which source spreadsheet a row came from.

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("rate_sources") as batch_op:
        batch_op.add_column(sa.Column("source_date", sa.Date(), nullable=True))
        batch_op.add_column(
            sa.Column("is_locked", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
        batch_op.add_column(
            sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("locked_reason", sa.String(255), nullable=True))

    with op.batch_alter_table("rate_items") as batch_op:
        batch_op.add_column(sa.Column("repairs", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("source_file", sa.String(255), nullable=True))

    # Existing books are all the same MoWUD Q3 2018 publication.
    op.execute(
        "UPDATE rate_sources SET source_date = '2018-03-31' "
        "WHERE source_date IS NULL AND title LIKE '%2018%'"
    )


def downgrade() -> None:
    with op.batch_alter_table("rate_items") as batch_op:
        batch_op.drop_column("source_file")
        batch_op.drop_column("repairs")

    with op.batch_alter_table("rate_sources") as batch_op:
        batch_op.drop_column("locked_reason")
        batch_op.drop_column("locked_at")
        batch_op.drop_column("is_locked")
        batch_op.drop_column("source_date")
