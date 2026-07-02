"""NEBULA backend entrypoint. Run with: uvicorn app.main:app --reload --port 8000"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.core.database import init_db
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import rate_limit_middleware
from app.core.security_headers import security_headers_middleware

configure_logging()
logger = get_logger("nebula.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info(
        "nebula_starting",
        extra={
            "environment": settings.environment,
            "ai_provider": settings.ai_provider,
            "auth_enforced": settings.auth_enforced,
        },
    )
    await init_db()
    yield
    logger.info("nebula_shutting_down")


app = FastAPI(title="NEBULA API", version="0.1.0", lifespan=lifespan)

settings = get_settings()

# Middleware runs in reverse registration order for requests (last added = outermost), so
# rate limiting (cheapest check, should reject fastest) is added last to run first.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    # Narrowed from "*" — see docs/SECURITY.md "CORS configuration review". NEBULA's frontend
    # only ever needs these; a wildcard here would let any origin's JS make authenticated
    # requests using a token it stole another way, which credentials=True makes worse, not
    # better, if paired with allow_origins=["*"] (browsers actually reject that combination,
    # but relying on the browser enforcing it for you is not a security design).
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.middleware("http")(security_headers_middleware)
app.middleware("http")(rate_limit_middleware)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Last line of defense: any exception that escapes a route's own error handling gets
    logged with full detail server-side, but the client only ever sees a generic message —
    never a stack trace, file path, or exception string. See docs/SECURITY.md."""
    logger.exception("unhandled_exception", extra={"path": request.url.path})
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred."})


app.include_router(api_router)


@app.get("/")
async def root():
    return {"name": "NEBULA API", "status": "ok"}
