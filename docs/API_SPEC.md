# API_SPEC.md

Base URL (dev): `http://localhost:8000/api`

## Auth (Phase 3)

### `POST /auth/register`
Body: `{email, password, display_name?}`. `password` min 8 chars. Returns `{access_token, token_type}`.
`409` if the email is already registered.

### `POST /auth/login`
Body: `{email, password}`. Returns `{access_token, token_type}`. `401` on any invalid
credential (same error for unknown email and wrong password — see docs/AUTH.md).

### `GET /auth/me`
Requires `Authorization: Bearer <token>`. Returns `{id, email, display_name}`. `401` if
missing/invalid/expired token.

**Note**: existing endpoints below (`chat`, `memory`, `tasks`, `preferences`) accept an
*optional* Bearer token today — if present and valid, data is scoped to that user; if absent,
behavior is unchanged from before auth existed. See docs/AUTH.md for why enforcement isn't
switched on yet.

## Health (Phase 5)

### `GET /health`
Always `200 {"status": "ok"}` if the process is running — basic liveness check.

### `GET /health/provider`
Actually pings the configured AI provider. Returns `{"provider": "gemini", "healthy": bool}`.
Separate from `/health` so a provider outage doesn't make load balancers think the API itself
is down.

## Chat

### `POST /chat`
Send a message, get a streamed response (Server-Sent Events).

Request:
```json
{ "conversation_id": "uuid | null", "message": "string" }
```
If `conversation_id` is null, a new conversation is created and its id is sent as the first
SSE event.

Response (SSE stream), event types:
```
event: conversation
data: {"conversation_id": "uuid"}

event: token
data: {"text": "partial text chunk"}

event: tool_call
data: {"name": "save_memory", "arguments": {...}, "result": "saved"}

event: done
data: {"message_id": "uuid"}
```

### `GET /chat/conversations`
List conversations (id, title, updated_at), most recent first.

### `GET /chat/conversations/{id}`
Full message history for a conversation.

## Memory

### `GET /memory?domain=personal`
List memories, optionally filtered by domain/category.

### `POST /memory`
Manually create a memory. Body: `{domain, category, content}`.

### `PATCH /memory/{id}`
Edit a memory's content/category.

### `DELETE /memory/{id}`
Delete a memory.

## Tasks

### `GET /tasks?status=todo`
List tasks, optional status filter.

### `POST /tasks`
Body: `{title, description?, priority, due_date?}`.

### `PATCH /tasks/{id}`
Update status/priority/fields.

### `DELETE /tasks/{id}`

## Preferences

### `GET /preferences`
Returns all key-value preferences.

### `PUT /preferences/{key}`
Body: `{value}` — upserts.

## Errors

Standard FastAPI/Pydantic validation errors (422) for bad input. `404` for missing
conversation/memory/task ids. `401` for missing/invalid auth on `/auth/me`.

Chat SSE errors (Phase 5): the `error` event's `message` is always a sanitized, user-facing
string — never a raw exception. `AIRouter`/`GeminiProvider` raise a typed `ProviderError`
subclass (see `ai/providers/errors.py`) internally; the chat route maps each type to a safe
message before it reaches the client. (An earlier version of this endpoint forwarded
`str(exc)` directly — fixed in the Phase 5 hardening pass; see docs/SECURITY.md.)
