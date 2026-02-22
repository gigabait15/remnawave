"""edit column

Revision ID: cabbcb71d22d
Revises: 205c78261e9d
Create Date: 2026-02-22 14:06:00.212795

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "cabbcb71d22d"
down_revision: Union[str, Sequence[str], None] = "205c78261e9d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Namespace for deterministic integer→UUID (same int → same UUID).
_NAMESPACE = "00000000-0000-0000-0000-000000000000"


def upgrade() -> None:
    """Upgrade schema: INTEGER remna_user_id → UUID (deterministic)."""
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.alter_column(
        "clients",
        "remna_user_id",
        existing_type=sa.INTEGER(),
        type_=sa.UUID(),
        existing_nullable=False,
        postgresql_using=f"uuid_generate_v5('{_NAMESPACE}'::uuid, remna_user_id::text)",
    )


def downgrade() -> None:
    """Downgrade schema: UUID → INTEGER (lossy, first 8 hex chars as int)."""
    op.alter_column(
        "clients",
        "remna_user_id",
        existing_type=sa.UUID(),
        type_=sa.INTEGER(),
        existing_nullable=False,
        postgresql_using="(('x' || substr(replace(remna_user_id::text, '-', ''), 1, 8))::bit(32))::integer",
    )
