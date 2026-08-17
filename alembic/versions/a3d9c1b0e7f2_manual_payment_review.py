"""manual payment review: add screenshot_file_id, drop provider refs

Revision ID: a3d9c1b0e7f2
Revises: f7c2a90e5b41
Create Date: 2026-08-12 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a3d9c1b0e7f2"
down_revision: Union[str, Sequence[str], None] = "f7c2a90e5b41"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "payment",
        sa.Column("screenshot_file_id", sa.String(length=255), nullable=True),
    )
    op.drop_column("payment", "provider_ref")
    op.drop_column("payment", "pay_url")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        "payment",
        sa.Column("pay_url", sa.Text(), nullable=True),
    )
    op.add_column(
        "payment",
        sa.Column("provider_ref", sa.String(length=255), nullable=True),
    )
    op.drop_column("payment", "screenshot_file_id")