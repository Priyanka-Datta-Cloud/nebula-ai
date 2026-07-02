"""Request/response contracts for preference endpoints."""

from pydantic import BaseModel


class PreferenceSet(BaseModel):
    value: str


class PreferenceOut(BaseModel):
    key: str
    value: str

    model_config = {"from_attributes": True}
