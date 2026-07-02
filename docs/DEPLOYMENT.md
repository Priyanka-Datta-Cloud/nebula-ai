# DEPLOYMENT.md

## Local development

### Backend
```bash
cd NEBULA/backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then fill in GEMINI_API_KEY and a real JWT_SECRET_KEY
alembic upgrade head               # apply the initial schema migration
uvicorn app.main:app --reload --port 8000
```

Run the test suite: `pytest` (see docs/TESTING.md).

### Frontend
```bash
cd NEBULA/frontend
npm install
cp .env.local.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000/api
npm run dev
```

Run tests: `npm run test` (Vitest + RTL). E2E: `npx playwright install && npm run test:e2e`
(needs both servers running — see docs/TESTING.md).

Visit `http://localhost:3000`.

## Getting a Gemini API key

1. https://aistudio.google.com/apikey
2. Create a key, paste it into `backend/.env` as `GEMINI_API_KEY=...`
3. Never commit `.env` — it's gitignored by default.

## Production (Phase 9 — not yet built)

Planned, not implemented:
- Backend: containerize (Dockerfile to be added), deploy to Fly.io/Render/Cloud Run
- Frontend: Vercel (native Next.js support)
- Database: managed Postgres (Neon/Supabase/RDS) — swap `DATABASE_URL`, no code change
- Add auth, rate limiting, CORS lockdown, structured logging/observability before any public
  deployment — see SECURITY.md for the explicit list of what's missing today.
