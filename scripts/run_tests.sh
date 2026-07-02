#!/usr/bin/env bash
# Runs the full test matrix: backend pytest, frontend Vitest, Playwright E2E.
# Playwright needs both servers already running (see run_backend.sh / run_frontend.sh).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Backend: pytest"
(cd backend && source .venv/bin/activate && pytest -v)

echo "==> Frontend: Vitest"
(cd frontend && npm run test)

echo "==> Frontend: Playwright E2E (requires backend on :8000 and frontend on :3000 already running)"
(cd frontend && npx playwright install --with-deps chromium && npm run test:e2e)

echo "==> All test suites completed."
