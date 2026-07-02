"""Auth endpoints. Fully functional today via API clients (curl, Postman, tests) — the
frontend login UI is a deliberately separate, not-yet-built piece of work. See docs/AUTH.md."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.audit_service import (
    EVENT_LOGIN_FAILURE,
    EVENT_LOGIN_SUCCESS,
    EVENT_REGISTER,
    AuditService,
)
from app.services.auth_service import AuthService, EmailAlreadyRegisteredError, InvalidCredentialsError

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    audit = AuditService(db)
    try:
        user = await service.register(body.email, body.password, body.display_name)
    except EmailAlreadyRegisteredError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    await audit.record(EVENT_REGISTER, user_id=user.id, ip_address=_client_ip(request))
    await db.commit()
    return TokenResponse(access_token=service.issue_token(user))


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    audit = AuditService(db)
    try:
        user = await service.authenticate(body.email, body.password)
    except InvalidCredentialsError:
        # No user_id on a failed attempt — see docs/AUTH.md on why this doesn't reveal
        # whether the email exists (audit detail is intentionally generic, not the raw email).
        await audit.record(EVENT_LOGIN_FAILURE, ip_address=_client_ip(request))
        await db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    await audit.record(EVENT_LOGIN_SUCCESS, user_id=user.id, ip_address=_client_ip(request))
    await db.commit()
    return TokenResponse(access_token=service.issue_token(user))


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
