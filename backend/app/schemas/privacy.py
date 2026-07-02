"""Request/response contracts for privacy vault endpoints."""

from pydantic import BaseModel


class DeleteAccountRequest(BaseModel):
    # Requiring the password again (not just a valid session token) means a hijacked/left-open
    # session can't be used to destroy the account without also knowing the password.
    password: str
    confirm: bool = False
