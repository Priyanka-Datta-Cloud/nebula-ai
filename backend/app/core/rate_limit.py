"""In-process sliding-window rate limiter. Keyed by authenticated user id when a valid Bearer
token is present, falling back to client IP for anonymous requests — so one user can't exhaust
another's quota by spoofing IPs behind the same NAT, and anonymous traffic is still bounded.

Honest limitation: this is per-process, in-memory state. It's correct and sufficient for a
single-instance deployment (which is what NEBULA is today — see docs/DEPLOYMENT.md), but does
NOT enforce a shared limit across multiple horizontally-scaled instances. That needs a shared
store (Redis) keyed the same way — noted here so it isn't mistaken for a distributed limiter
it isn't. See docs/SECURITY.md."""

import time
from collections import defaultdict, deque

from fastapi import Request
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.security import decode_access_token


class SlidingWindowRateLimiter:
    def __init__(self, requests_per_minute: int) -> None:
        self.limit = requests_per_minute
        self.window_seconds = 60.0
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _key_for(self, request: Request) -> str:
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
            user_id = decode_access_token(token)
            if user_id:
                return f"user:{user_id}"
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"

    def check(self, request: Request) -> bool:
        """Returns True if the request is allowed, False if it should be rejected. Evicts
        timestamps outside the sliding window on every call rather than a background task —
        simpler, and fine at NEBULA's current traffic scale."""
        key = self._key_for(request)
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > self.window_seconds:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(now)
        return True


_limiter: SlidingWindowRateLimiter | None = None


def get_rate_limiter() -> SlidingWindowRateLimiter:
    global _limiter
    if _limiter is None:
        settings = get_settings()
        _limiter = SlidingWindowRateLimiter(settings.rate_limit_requests_per_minute)
    return _limiter


async def rate_limit_middleware(request: Request, call_next):
    # Health checks are exempt — a monitoring probe hitting every few seconds shouldn't
    # compete with real user traffic for the same budget.
    if request.url.path.startswith("/api/health"):
        return await call_next(request)

    limiter = get_rate_limiter()
    if not limiter.check(request):
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please slow down and try again shortly."},
            headers={"Retry-After": "60"},
        )
    return await call_next(request)
