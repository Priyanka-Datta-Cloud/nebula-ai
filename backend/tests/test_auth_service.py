"""Auth service tests: registration, login, password hashing, token issuance.
See docs/AUTH.md for the design this validates."""

import pytest

from app.core.security import decode_access_token
from app.services.auth_service import AuthService, EmailAlreadyRegisteredError, InvalidCredentialsError


@pytest.mark.asyncio
async def test_register_creates_user_with_hashed_password(db_session):
    service = AuthService(db_session)
    user = await service.register("alice@example.com", "correct-horse-battery")

    assert user.email == "alice@example.com"
    assert user.hashed_password != "correct-horse-battery"  # never stored in plain text


@pytest.mark.asyncio
async def test_register_duplicate_email_rejected(db_session):
    service = AuthService(db_session)
    await service.register("bob@example.com", "password123")

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.register("bob@example.com", "different-password")


@pytest.mark.asyncio
async def test_login_with_correct_credentials(db_session):
    service = AuthService(db_session)
    await service.register("carol@example.com", "supersecret1")

    user = await service.authenticate("carol@example.com", "supersecret1")
    assert user.email == "carol@example.com"


@pytest.mark.asyncio
async def test_login_with_wrong_password_rejected(db_session):
    service = AuthService(db_session)
    await service.register("dave@example.com", "correctpassword")

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate("dave@example.com", "wrongpassword")


@pytest.mark.asyncio
async def test_login_with_unknown_email_rejected(db_session):
    """Same exception as wrong-password — see docs/AUTH.md on why that's intentional."""
    service = AuthService(db_session)
    with pytest.raises(InvalidCredentialsError):
        await service.authenticate("nobody@example.com", "whatever")


@pytest.mark.asyncio
async def test_issued_token_decodes_to_user_id(db_session):
    service = AuthService(db_session)
    user = await service.register("erin@example.com", "password1234")

    token = service.issue_token(user)
    decoded_user_id = decode_access_token(token)

    assert decoded_user_id == user.id


def test_invalid_token_decodes_to_none():
    assert decode_access_token("not-a-real-token") is None
