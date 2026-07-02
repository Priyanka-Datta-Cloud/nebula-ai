"""Request/response contracts for memory endpoints."""

from datetime import datetime

from pydantic import BaseModel


class MemoryCreate(BaseModel):
    domain: str = "personal"
    category: str
    content: str


class MemoryUpdate(BaseModel):
    category: str | None = None
    content: str | None = None


class MemoryOut(BaseModel):
    id: str
    domain: str
    category: str
    content: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
