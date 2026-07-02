#!/usr/bin/env bash
# Exact, ordered backend setup. Run from the NEBULA/ root or backend/.
set -euo pipefail
cd "$(dirname "$0")/../backend"

echo "==> Creating virtualenv"
python3 -m venv .venv
source .venv/bin/activate

echo "==> Installing dependencies"
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f .env ]; then
  echo "==> Creating .env from .env.example (EDIT THIS: set GEMINI_API_KEY and JWT_SECRET_KEY)"
  cp .env.example .env
fi

echo "==> Applying database migrations"
alembic upgrade head

echo "==> Backend setup complete. Run: bash scripts/run_backend.sh"
