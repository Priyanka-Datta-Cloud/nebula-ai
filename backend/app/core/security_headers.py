"""Security response headers. Applied to every response. See docs/SECURITY.md for the OWASP
items each header addresses.

Note on CSP: NEBULA's backend serves a pure JSON/SSE API, not HTML — so a strict CSP here
protects against this API ever being embedded/framed maliciously, not against XSS in served
HTML (there is none). The frontend (Next.js) is a separate concern with its own headers,
tracked in docs/SECURITY.md as a follow-up since Next.js config, not this file, is the right
place for it."""

from starlette.requests import Request


async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    # Only meaningful over HTTPS; harmless to set unconditionally, real deploys behind TLS
    # benefit immediately with no extra config.
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return response
