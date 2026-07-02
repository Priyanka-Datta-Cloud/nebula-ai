# DATABASE.md

## Engine

SQLAlchemy ORM, async (`sqlalchemy[asyncio]` + `aiosqlite` for dev). `DATABASE_URL` env var
controls the dialect — local dev defaults to `sqlite+aiosqlite:///./nebula.db`. Switching to
Postgres in production is `DATABASE_URL=postgresql+asyncpg://user:pass@host/db` — no model
or query changes required, since SQLAlchemy abstracts dialect differences and the schema
below uses only cross-dialect-safe types.

## Schema (Phase 1–4)

```
conversations
  id            UUID (pk)
  title         text
  created_at    datetime
  updated_at    datetime

messages
  id              UUID (pk)
  conversation_id UUID (fk -> conversations.id)
  role            text        # "user" | "assistant" | "tool"
  content         text
  tool_name       text null   # set when role="tool"
  created_at      datetime

memories
  id            UUID (pk)
  domain        text          # "personal" | "business" | "dev" | "creative"
  category      text          # "preference" | "fact" | "goal" | "project"
  content       text
  created_at    datetime
  updated_at    datetime

tasks
  id            UUID (pk)
  title         text
  description   text null
  status        text          # "todo" | "in_progress" | "done"
  priority      text          # "low" | "medium" | "high"
  due_date      date null
  conversation_id UUID null (fk -> conversations.id)   # where it originated, if any
  created_at    datetime
  updated_at    datetime

preferences
  id            UUID (pk)
  user_id       UUID null (fk -> users.id, ON DELETE CASCADE)
  key           text
  value         text
  updated_at    datetime
  UNIQUE(user_id, key)
```

### A real bug this schema fixes

`preferences.key` was originally the table's sole primary key. That made it structurally
impossible for two different users to ever have a preference with the same key — a second
user's row would violate the primary key's uniqueness. A composite `(user_id, key)` primary
key was the first fix attempted, but PostgreSQL requires every primary-key column to be
`NOT NULL`, which conflicts with `user_id` needing to stay nullable for unauthenticated/local
use (auth enforcement isn't switched on yet — see docs/AUTH.md). The fix that actually works
across both SQLite and PostgreSQL: a surrogate `id` primary key plus a `UNIQUE(user_id, key)`
constraint — see `migrations/versions/0002_preference_composite_key.py` for the migration,
including its upgrade/downgrade data-preservation logic.

## Migration strategy

**Alembic is now live** (`backend/migrations/`). `migrations/env.py` reads
`settings.sync_database_url` so it never needs a separately-maintained connection string.
`0001_initial_schema.py` is the baseline, written by hand against the models above since this
project's dev sandbox has no network access to run `alembic revision --autogenerate` — verify
it against the models before trusting it in a real environment, and prefer autogenerate for
every migration after this one:

```bash
alembic revision --autogenerate -m "add memory embeddings"
alembic upgrade head
```

`Base.metadata.create_all()` in `core/database.py` (`init_db()`) still runs on startup for
zero-friction local dev — it's a no-op against a DB that Alembic already migrated, since
`create_all` skips existing tables. In any environment with real data, run
`alembic upgrade head` as part of deploy, not `init_db()`.

## SQLite foreign key enforcement (real bug, fixed)

SQLite does **not** enforce `FOREIGN KEY` constraints by default — every `ON DELETE CASCADE`
and `ON DELETE SET NULL` declared throughout the model layer would silently do nothing
without `PRAGMA foreign_keys=ON` set per connection. This was caught while writing
`test_privacy_service.py`'s account-deletion test (which expects owned memories to actually
disappear when the user is deleted) — without the fix, that test would fail: the `User` row
would delete, but `Memory`/`Task`/`Conversation`/`Preference` rows referencing it would remain
as orphans. Fixed in `core/database.py` via a SQLAlchemy `"connect"` event listener that runs
the pragma on every new SQLite connection. PostgreSQL enforces foreign keys natively and
doesn't need this fix — it only activates for SQLite connections.

## Indexes (applied at table creation)

- `messages.conversation_id` — every chat load filters by this
- `memories.domain, memories.updated_at` — supports the recency-based retriever (MEMORY.md)
- `tasks.status` — dashboard/task views filter by status
