"""Preference: surrogate id primary key + UNIQUE(user_id, key), replacing `key` as the sole
primary key.

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-01

Why: `Preference.key` as a standalone primary key made it structurally impossible for two
different users to ever have a preference with the same key — the second user's row would
violate the PK's uniqueness constraint. A composite (user_id, key) primary key was considered
and rejected: PostgreSQL requires every primary-key column to be NOT NULL, which conflicts
with `user_id` needing to stay nullable for unauthenticated/local use (auth enforcement isn't
switched on yet — see docs/AUTH.md). Surrogate id + UNIQUE(user_id, key) is the standard,
cross-database-safe pattern for "unique per nullable owner". See docs/DATABASE.md.

This migration assumes a fresh or single-owner (all-NULL-user_id) `preferences` table, which
matches every environment this project has actually run in so far (auth enforcement hasn't
shipped, so no row has ever had a non-NULL user_id in practice). If this is ever run against a
database with real multi-user preference data already in `preferences`, back it up first —
the upgrade path below preserves existing (key, value, user_id) data by copying it into the
new table shape, but only tested against the single-owner case.
"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "preferences_new",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True
        ),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", sa.String(2000), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "key", name="uq_preferences_user_id_key"),
    )

    # Copy existing data across, generating a surrogate id per row. Uses the DB's UUID
    # generation where available; falls back to a portable approach otherwise.
    connection = op.get_bind()
    existing_rows = connection.execute(
        sa.text("SELECT key, user_id, value, updated_at FROM preferences")
    ).fetchall()

    if existing_rows:
        import uuid

        connection.execute(
            sa.table(
                "preferences_new",
                sa.column("id"),
                sa.column("user_id"),
                sa.column("key"),
                sa.column("value"),
                sa.column("updated_at"),
            ).insert(),
            [
                {
                    "id": str(uuid.uuid4()),
                    "user_id": row.user_id,
                    "key": row.key,
                    "value": row.value,
                    "updated_at": row.updated_at,
                }
                for row in existing_rows
            ],
        )

    op.drop_table("preferences")
    op.rename_table("preferences_new", "preferences")
    op.create_index("ix_preferences_user_id", "preferences", ["user_id"])


def downgrade() -> None:
    op.create_table(
        "preferences_old",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column(
            "user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True
        ),
        sa.Column("value", sa.String(2000), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # Downgrading can lose data if multiple users share a key (that's the exact scenario this
    # migration exists to support) — last-write-wins per key, matching the pre-migration
    # behavior's actual (buggy) semantics rather than silently failing.
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT key, user_id, value, updated_at FROM preferences ORDER BY updated_at ASC")
    ).fetchall()
    deduped_by_key = {row.key: row for row in rows}  # last write per key wins, oldest-first order

    op.drop_table("preferences")
    op.rename_table("preferences_old", "preferences")

    if deduped_by_key:
        connection.execute(
            sa.table(
                "preferences",
                sa.column("key"),
                sa.column("user_id"),
                sa.column("value"),
                sa.column("updated_at"),
            ).insert(),
            [
                {
                    "key": row.key,
                    "user_id": row.user_id,
                    "value": row.value,
                    "updated_at": row.updated_at,
                }
                for row in deduped_by_key.values()
            ],
        )
