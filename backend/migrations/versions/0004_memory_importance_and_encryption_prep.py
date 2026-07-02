"""Add memories.importance (Phase 3 memory engine); widen preferences.value to TEXT to hold
encrypted ciphertext (Phase 2 privacy vault — Fernet tokens are longer than typical plaintext
preference values and VARCHAR(2000) isn't guaranteed to fit them for long values).

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-01

IMPORTANT — read before running this against a database with real data:
This migration only changes schema. It does NOT encrypt existing plaintext `memories.content`
or `preferences.value` data. If this project has ever been run against real data (it hasn't,
in this sandboxed build — every prior pass here was syntax-checked only, never executed), the
correct order is:
  1. Run this migration (schema only, old code still reads/writes plaintext).
  2. Run `scripts/encrypt_existing_data.py` to re-encrypt every existing row in place.
  3. Only then deploy code that uses EncryptedString for these columns (which raises
     EncryptionError on read for any value that isn't in the versioned ciphertext format —
     by design, to prevent silently treating undecryptable data as valid).
For a fresh database (no existing rows), none of this matters — steps 1-3 collapse to just
running this migration and starting the app normally. See docs/PRIVACY.md.
"""

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("memories", sa.Column("importance", sa.Integer, nullable=False, server_default="3"))
    with op.batch_alter_table("preferences") as batch_op:
        batch_op.alter_column("value", type_=sa.Text, existing_type=sa.String(2000))


def downgrade() -> None:
    with op.batch_alter_table("preferences") as batch_op:
        batch_op.alter_column("value", type_=sa.String(2000), existing_type=sa.Text)
    op.drop_column("memories", "importance")
