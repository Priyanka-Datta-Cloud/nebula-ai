"""FastAPI dependencies for auth. `get_current_user_optional` resolves a user if a valid
Bearer token is present and returns None otherwise, rather than rejecting the request.
`get_current_user` is the strict version — always requires auth, used for endpoints that
should never be reachable anonymously (e.g. `/auth/me`).

`get_current_user_scoped` is what data routes (chat/memory/tasks/preferences) use: it enforces
auth when `settings.auth_enforced` is true (production by default) and falls back to optional
behavior otherwise (development/test, so the still-missing frontend login UI doesn't brick
local testing). See docs/AUTH.md "Environment-gated enforcement"."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user_repository import UserRepository

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    user_id = decode_access_token(credentials.credentials)
    if not user_id:
        return None
    return await UserRepository(db).get(user_id)


async def get_current_user(
    user: User | None = Depends(get_current_user_optional),
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_user_scoped(
    user: User | None = Depends(get_current_user_optional),
) -> User | None:
    """Use this on data routes. Enforces auth in production (or wherever REQUIRE_AUTH=true is
    set); permissive elsewhere. This is the single seam that flips NEBULA from "anonymous
    local use" to "real per-user isolation" — see docs/AUTH.md."""
    settings = get_settings()
    if settings.auth_enforced and user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
