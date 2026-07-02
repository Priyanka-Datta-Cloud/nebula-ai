"""Single source of truth for env-derived config. Nothing else reads os.environ directly.

Validation philosophy: fail fast and loudly at startup, not three layers deep at request
time. A misconfigured production deploy should refuse to boot with a clear message, not
serve a 500 on the first real request."""

import secrets
import warnings
from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_DEFAULT_SECRET = "dev-only-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    environment: Literal["development", "production", "test"] = "development"

    ai_provider: str = "gemini"

    gemini_api_key: str = ""
    # gemini-2.0-flash was shut down 2026-06-01 — fixed to a current GA model. See
    # docs/AI_CORE.md "Intelligence routing" for gemini_model_fast/gemini_model_advanced,
    # which the router picks between; this field is the fallback when routing is bypassed.
    gemini_model: str = "gemini-3-flash"
    gemini_model_fast: str = "gemini-2.5-flash-lite"
    gemini_model_advanced: str = "gemini-3.1-pro"
    gemini_timeout_seconds: float = 60.0
    gemini_max_retries: int = 2

    database_url: str = "sqlite+aiosqlite:///./nebula.db"

    cors_origins: str = "http://localhost:3000"

    # JWT signing secret. Must be overridden in production — see model_validator below.
    jwt_secret_key: str = _INSECURE_DEFAULT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24  # 24h

    # Simple in-process rate limiting (see docs/SECURITY.md for why this is the honest MVP
    # version rather than a distributed limiter).
    rate_limit_requests_per_minute: int = 30

    # Encryption at rest for memory content / preference values — see core/encryption.py.
    encryption_key: str = ""

    # Whether data routes (chat, memory, tasks, preferences) reject unauthenticated requests
    # outright, vs. the current optional-auth fallback. Defaults to enforced in production and
    # permissive in development/test — see docs/AUTH.md "Environment-gated enforcement" for
    # why: the frontend has no login UI yet, so enforcing this in dev would brick local
    # testing, but shipping an anonymous-write-access API to production is a real risk this
    # default closes without needing every deploy to remember to set it explicitly.
    require_auth: bool | None = None

    @property
    def auth_enforced(self) -> bool:
        if self.require_auth is not None:
            return self.require_auth
        return self.environment == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def sync_database_url(self) -> str:
        """Alembic needs a sync driver. Strips the async driver suffix off DATABASE_URL
        rather than requiring a second env var that could drift out of sync with it."""
        return self.database_url.replace("+aiosqlite", "").replace("+asyncpg", "")

    @field_validator("gemini_api_key")
    @classmethod
    def _warn_on_missing_gemini_key(cls, value: str) -> str:
        if not value:
            warnings.warn(
                "GEMINI_API_KEY is not set. The app will boot, but any chat request will "
                "fail with a clear error until it's configured in .env.",
                stacklevel=2,
            )
        return value

    @model_validator(mode="after")
    def _enforce_production_secrets(self) -> "Settings":
        if self.environment == "production":
            if self.jwt_secret_key == _INSECURE_DEFAULT_SECRET:
                raise ValueError(
                    "Refusing to start: ENVIRONMENT=production but JWT_SECRET_KEY is still the "
                    "insecure default. Set a real secret, e.g.:\n"
                    f"  JWT_SECRET_KEY={secrets.token_urlsafe(48)}"
                )
            if not self.encryption_key:
                raise ValueError(
                    "Refusing to start: ENVIRONMENT=production but ENCRYPTION_KEY is not set. "
                    "Generate one with:\n"
                    "  python -c \"from cryptography.fernet import Fernet; "
                    'print(Fernet.generate_key().decode())"'
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Cached so .env is only parsed once per process."""
    return Settings()
