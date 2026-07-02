"""One-time data migration: encrypts existing plaintext `memories.content` and
`preferences.value` rows in place, using the versioned envelope format core/encryption.py
expects. Run this ONCE, after the schema migration (0004) and BEFORE deploying code that
reads these columns through EncryptedString — see that migration's docstring for the exact
ordering and why it matters.

Deliberately uses raw SQL (`text()`), not the ORM models. The ORM models in this repo already
declare these columns as `EncryptedString`, which auto-decrypts on every SELECT — meaning an
ORM-based read of a plaintext legacy row would raise EncryptionError before this script's own
logic ever ran. Raw SQL bypasses the type decorator entirely, which is the correct tool for a
data migration script anyway (no surprise ORM-level coercion).

For a fresh database with no existing rows (true for every environment this project has
actually run in so far), this script is a no-op. It exists for the real-world case where
NEBULA has been running with plaintext data and needs to adopt encryption without data loss.

Usage:
    cd backend && source .venv/bin/activate
    python scripts/encrypt_existing_data.py

Idempotent: rows already in the versioned ciphertext format (starting with "v1:") are skipped.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.encryption import encrypt  # noqa: E402

_KEY_VERSION_PREFIX = "v1:"


def _looks_already_encrypted(value: str) -> bool:
    return value.startswith(_KEY_VERSION_PREFIX)


async def main() -> None:
    async with SessionLocal() as session:
        memory_rows = (await session.execute(text("SELECT id, content FROM memories"))).fetchall()
        migrated_memories = 0
        for row in memory_rows:
            if row.content is None or _looks_already_encrypted(row.content):
                continue
            await session.execute(
                text("UPDATE memories SET content = :content WHERE id = :id"),
                {"content": encrypt(row.content), "id": row.id},
            )
            migrated_memories += 1

        pref_rows = (await session.execute(text("SELECT id, value FROM preferences"))).fetchall()
        migrated_prefs = 0
        for row in pref_rows:
            if row.value is None or _looks_already_encrypted(row.value):
                continue
            await session.execute(
                text("UPDATE preferences SET value = :value WHERE id = :id"),
                {"value": encrypt(row.value), "id": row.id},
            )
            migrated_prefs += 1

        await session.commit()

    print(f"Encrypted {migrated_memories} memory rows and {migrated_prefs} preference rows.")


if __name__ == "__main__":
    asyncio.run(main())
