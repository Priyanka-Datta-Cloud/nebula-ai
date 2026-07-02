"""User registration and authentication business logic. This is the real backend foundation
requested — no frontend login screen ships in this pass, but everything below is fully
functional and testable in isolation from any UI. See docs/AUTH.md."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = UserRepository(db)

    async def register(self, email: str, password: str, display_name: str = "") -> User:
        existing = await self.repo.get_by_email(email)
        if existing:
            raise EmailAlreadyRegisteredError(email)
        user = User(
            email=email.lower().strip(),
            hashed_password=hash_password(password),
            display_name=display_name,
        )
        return await self.repo.add(user)

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.repo.get_by_email(email.lower().strip())
        if not user or not verify_password(password, user.hashed_password):
            # Deliberately identical error for "no such user" and "wrong password" — this is
            # a security property (user enumeration prevention), not a bug.
            raise InvalidCredentialsError()
        if not user.is_active:
            raise InvalidCredentialsError()
        return user

    def issue_token(self, user: User) -> str:
        return create_access_token(subject=user.id)
