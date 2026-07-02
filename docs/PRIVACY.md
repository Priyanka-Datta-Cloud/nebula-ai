# PRIVACY.md

## What's encrypted, and why

`memories.content` and `preferences.value` are encrypted at rest (Fernet, via
`core/encryption.py`) — the two columns most likely to contain sensitive personal information
(what the assistant knows and remembers about you). `preferences.key` and everything else in
the schema (task titles, conversation titles, message content) is **not** encrypted this pass
— see "What's not encrypted yet" below for why that's a scoping decision, not an oversight.

## What encryption at rest does and doesn't protect against

**Does protect**: someone who gets a copy of the database file, a backup, or a snapshot
cannot read memory content or preference values without the encryption key. This is real
protection against the most common actual data-breach scenario (leaked backups, stolen disks,
misconfigured storage buckets).

**Does not protect**: the running NEBULA process itself holds the key and must decrypt data
to serve requests — a compromise of the running application (not just its storage) still
exposes plaintext. It also does not mean **the AI provider never sees plaintext** — it does.
Gemini receives the decrypted memory content as part of the system prompt on every chat turn,
because that's how the assistant "remembers" things. Encryption-at-rest and
"the AI never sees your data" are different, unrelated properties; NEBULA implements the
former, not the latter (an assistant with genuine long-term memory that the model can draw on
inherently requires the model to see that memory in some form).

## Key management

`ENCRYPTION_KEY` (env var) is the active key. Ciphertext is stored with a version prefix
(`v1:<token>`), so a future key rotation can introduce `v2` while `v1` remains readable for
old rows until they're re-encrypted. **The rotation job itself — walking every encrypted row
and re-encrypting under a new key — is not built in this pass.** Building it without a real
second key to rotate to and a real operational reason (a suspected key compromise, a
compliance-driven rotation schedule) would be untested, unexercised code — the versioned
envelope format is the real, load-bearing part; the rotation job is a follow-up once there's
an actual key to rotate to.

Production refuses to start without `ENCRYPTION_KEY` set (`core/config.py`) — the same
fail-fast pattern as `JWT_SECRET_KEY`.

## Migrating existing plaintext data

If NEBULA has ever run with plaintext `memories.content`/`preferences.value` (it hasn't, in
this project's actual history — every pass so far has been syntax-checked only, never
executed against real data), adopting encryption needs a specific order:
1. Run the schema migration (`0004_memory_importance_and_encryption_prep.py`) with the OLD
   code still deployed (still reads/writes plaintext).
2. Run `scripts/encrypt_existing_data.py` once — re-encrypts every existing row in place,
   using raw SQL so it doesn't trip over the ORM's own auto-decryption (see that script's
   docstring for why that matters).
3. Only then deploy code using `EncryptedString` for these columns.

For a fresh database, all three steps collapse to "run the migration, start the app" — see
docs/DEPLOYMENT.md.

## Data export

`GET /api/privacy/export` — returns every conversation, memory, task, and preference the
authenticated user owns, as JSON, fully decrypted. This is a real export (queries every table
the user has data in), not a token gesture. Requires strict auth (`get_current_user`) —
unlike most data routes, this is never reachable even in permissive/dev mode, since it's
inherently an identity-bound operation.

## Account deletion

`DELETE /api/privacy/account` — requires re-entering the password (not just holding a valid
session token) and an explicit `confirm: true`, since this is irreversible. Deletes the
`User` row; `Conversation`/`Memory`/`Task`/`Preference` rows cascade via `ON DELETE CASCADE`
(enforced at the DB level — see docs/DATABASE.md "SQLite foreign key enforcement" for a real
bug this surfaced and fixed). `AuditLog` rows use `ON DELETE SET NULL`, not CASCADE — the
record that an account existed and did X is a security record, not something the deletion
request should erase. This is a design choice, not legal advice; consult real counsel for
actual GDPR/CCPA/etc. compliance obligations before relying on this for regulatory purposes.

## Memory controls

- **View**: `GET /api/memory`
- **Edit**: `PATCH /api/memory/{id}`
- **Delete**: `DELETE /api/memory/{id}`
- **Disable entirely**: set the `memory_enabled` preference to `false`
  (`PUT /api/preferences/memory_enabled`, body `{"value": "false"}`). When disabled, the
  `save_memory` tool is blocked at the permission-gate level (`ai/memory_pipeline.py`
  `MemoryPermissionGate`) — the model can still try to call it, but the call fails with a
  clear message fed back to the model, and nothing is written. This is enforced server-side,
  not just hidden in the UI.

All four are ownership-checked (see docs/ARCHITECTURE_AUDIT.md follow-up) — a user can only
view/edit/delete their own memories.

## What's not encrypted yet (and why)

- **Task titles/descriptions, conversation titles, message content**: could contain sensitive
  information too, but encrypting message content specifically would break the ranked-memory
  relevance scoring's ability to do plain-text search unless carefully scoped — a real
  follow-up, not encrypted this pass to keep the change reviewable and testable in one piece
  (memory + preferences, the two places explicit "remember this" data lives).
- **Field-level searchable encryption** (so you could query encrypted content without
  decrypting every row) is a materially harder problem (deterministic or homomorphic
  encryption schemes, each with real tradeoffs) — not attempted here.
