"""Proves memory content is actually encrypted at the DB level, not just in a unit test of
the encryption module in isolation — reads the raw column value via SQL, bypassing the ORM's
auto-decryption, and checks it's ciphertext."""

import pytest
from sqlalchemy import text

from app.services.memory_service import MemoryService


@pytest.mark.asyncio
async def test_memory_content_is_encrypted_at_rest(db_session):
    service = MemoryService(db_session)
    memory = await service.create(domain="personal", category="fact", content="my SSN is not really this but pretend")
    await db_session.flush()

    raw_row = (
        await db_session.execute(text("SELECT content FROM memories WHERE id = :id"), {"id": memory.id})
    ).fetchone()

    assert raw_row.content != "my SSN is not really this but pretend"
    assert raw_row.content.startswith("v1:")

    # ...but reading it back through the ORM transparently decrypts it.
    reloaded = await service.list(domain="personal")
    assert reloaded[0].content == "my SSN is not really this but pretend"
