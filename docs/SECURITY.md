# SECURITY.md

## Status after the Phase 3-5 hardening pass

Auth now has a real, functional backend (see docs/AUTH.md): registration, login, JWT
issuance/verification, bcrypt password hashing. **It is not yet enforced** on data routes —
they accept an optional token and fall back to unscoped access if none is sent, because the
frontend has no login UI yet and turning on enforcement today would lock everyone out. This
is a deliberate, documented gap, not an oversight — see docs/AUTH.md "What's NOT built yet".

## A real finding from this pass, fixed

The original chat SSE error handler forwarded `str(exc)` directly to the client — which,
depending on the failure, could have included Gemini API error response bodies. This
contradicted this very document's original claim that "provider errors are sanitized before
reaching the client." It's fixed now: `AIRouter`/`GeminiProvider` raise typed `ProviderError`
subclasses (`ai/providers/errors.py`), and the chat route maps each type to a generic,
pre-written user-facing message — no exception content ever reaches the response body.
This is exactly the kind of gap an audit is for — noted here so it doesn't quietly recur.

## Secrets

- `GEMINI_API_KEY`, `JWT_SECRET_KEY`, and all future provider keys live only in `.env`
  (gitignored), read via `pydantic-settings`. Never hardcoded, never logged.
- `core/config.py` **refuses to start** if `ENVIRONMENT=production` and `JWT_SECRET_KEY` is
  still the insecure default — a misconfigured prod deploy fails at boot, not silently later.
- `.env.example` documents required vars with placeholder values, safe to commit.
- The frontend never talks to Gemini directly — it only talks to the NEBULA backend, which
  holds the key server-side. The key is never exposed to the browser.
- Passwords are bcrypt-hashed (`passlib`) — never stored, logged, or returned in plain text.

## What's deliberately NOT implemented yet (and why that's stated here, not hidden)

- **Auth is not enforced** — see above. Tracked as the literal next step in docs/AUTH.md.
- **No rate limiting on our own API** — a misbehaving/malicious client could still exhaust
  your Gemini quota or DB connections today. `GeminiProvider` now retries the *provider's*
  429s correctly (Phase 5), but nothing yet throttles incoming requests to NEBULA itself.
  Planned for Phase 7 (not this pass) via `slowapi` or equivalent, keyed by user once auth
  enforcement lands (IP-based limiting alone is weak and easy to route around).
- **No security headers** (CSP, X-Frame-Options, etc.) — also Phase 7.
- **No audit log of security-relevant events** (logins, failed auth attempts, permission
  changes) — structured logging exists now (Phase 5) but isn't yet specialized for audit use.
- **No input sanitization beyond Pydantic validation** — sufficient for local/trusted use,
  not sufficient for adversarial multi-user input until Phase 7 hardening.
- **CORS** is currently open to `localhost` origins only (see `backend/app/main.py`) —
  tighten explicitly before deploying anywhere else.

## What IS handled now

- SQL injection: not applicable in the raw sense — all queries go through SQLAlchemy's ORM
  (now via the repository layer) with parameter binding, never raw string-interpolated SQL.
- Secrets never committed: `.gitignore` excludes `.env`, `*.db`.
- Provider errors are caught, typed, logged with context, and sanitized before reaching the
  client (see the fix above and docs/API_SPEC.md).
- User enumeration resistance on login: wrong password and unknown email return the identical
  `401` (see docs/AUTH.md).
- JWTs expire (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, default 24h) rather than being valid forever.
