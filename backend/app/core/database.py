"""SQLAlchemy async engine/session. Swapping DATABASE_URL to Postgres needs no other change."""

from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, echo=False)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
    """SQLite does NOT enforce FOREIGN KEY constraints by default — ON DELETE CASCADE/SET
    NULL, declared throughout the model layer (see models/*.py), silently do nothing without
    this pragma. PostgreSQL enforces FKs natively and ignores this pragma (the `if` guard
    below is belt-and-suspenders — it only fires for SQLite connections in practice, since
    other DBAPIs don't have a `.execute()` method with this exact SQLite-only pragma syntax
    working the same way, but the type check is what actually gates it). Found while writing
    a test that expected account-deletion cascades to work — see test_privacy_service.py."""
    if "sqlite" in type(dbapi_connection).__module__:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields a session, ensures it's closed after the request."""
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    """Creates tables if they don't exist. Phase 1-4 strategy — see docs/DATABASE.md
    for why this isn't Alembic yet."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
