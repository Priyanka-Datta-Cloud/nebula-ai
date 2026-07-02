# AUTH.md

## What's built (Phase 3, this pass)

A fully functional backend auth system:

- `POST /api/auth/register` — email + password (min 8 chars) + optional display name. Returns
  a JWT immediately (register-then-login-for-free, standard UX pattern).
- `POST /api/auth/login` — email + password. Returns a JWT. Invalid email and invalid password
  return the *same* error (`401 Invalid email or password`) — this is deliberate, to prevent
  user enumeration, not an oversight.
- `GET /api/auth/me` — requires a valid Bearer token, returns the current user.
- Passwords hashed with bcrypt (`passlib`), never stored or logged in plain text.
- JWTs signed with `JWT_SECRET_KEY` (HS256). `core/config.py` **refuses to start** in
  `ENVIRONMENT=production` if that key is still the insecure default — a misconfigured prod
  deploy fails at boot, not silently in production.

## What's NOT built yet (and why that's the correct scope for this pass)

- **No frontend login/register UI.** Building a login form now would mean either (a) it's
  disconnected from real state management (token storage, refresh, protected routes,
  redirect-after-login) and is a fake feature, or (b) it's built properly, which is a
  significant, separately-scoped frontend effort deserving its own pass. The backend is fully
  ready for it — see "Wiring the frontend" below for exactly what that pass will touch.
- **Auth is not enforced on existing routes.** `chat`, `memory`, `tasks`, `preferences` use
  `get_current_user_optional` — they resolve a user if a valid token is sent, and fall back
  to `user_id=None` (today's behavior) if not. This is intentional: the current frontend
  sends no token, so requiring auth today would break every existing feature — a regression
  explicitly against the rules for this pass. `get_current_user` (strict, 401s if
  unauthenticated) already exists and is ready to swap in per-route once the frontend can
  authenticate.
- **`Preference.key` is still the primary key, not `(user_id, key)`.** Multi-user preference
  isolation needs that composite key change. Deferred to the same pass that turns on auth
  enforcement, since it's a breaking schema change best done alongside it, with its own
  Alembic migration.

## Data model

`User(id, email, hashed_password, display_name, is_active, created_at)`.
`Conversation`, `Memory`, `Task`, `Preference` all gained a nullable, indexed `user_id` FK
this pass (`ON DELETE CASCADE`). Nullable so existing local/anonymous data isn't orphaned by
the migration, and so unauthenticated use keeps working exactly as before.

## Wiring the frontend (the literal next step, not done here)

1. Login/register forms → `lib/api.ts` gets `login()`/`register()` calling the new endpoints.
2. Store the JWT — httpOnly cookie is preferred over `localStorage` for XSS resistance; needs
   a small backend change (set-cookie on login) to do properly, noted here so it's not
   forgotten.
3. `lib/api.ts`'s fetch calls attach `Authorization: Bearer <token>`.
3. Swap `get_current_user_optional` → `get_current_user` on routes once the above is live, so
   auth becomes actually required rather than optionally honored.
4. Migrate `Preference.key` to a composite `(user_id, key)` primary key.

## Testing

`tests/test_auth_service.py` (added this pass) covers: successful registration, duplicate
email rejection, correct login, wrong password rejection, unknown email rejection (same error
as wrong password), and token round-trip (issue → decode → matches user id).
