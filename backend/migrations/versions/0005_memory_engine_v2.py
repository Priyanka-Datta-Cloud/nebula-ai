"""Memory Engine V2: add confidence, source, agent_shareable to memories.

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-01
"""

from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("memories", sa.Column("confidence", sa.Float, nullable=False, server_default="1.0"))
    op.add_column(
        "memories", sa.Column("source", sa.String(20), nullable=False, server_default="user_explicit")
    )
    op.add_column(
        "memories", sa.Column("agent_shareable", sa.Boolean, nullable=False, server_default=sa.true())
    )


def downgrade() -> None:
    op.drop_column("memories", "agent_shareable")
    op.drop_column("memories", "source")
    op.drop_column("memories", "confidence")
