#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../frontend"

echo "==> Installing dependencies"
npm install

if [ ! -f .env.local ]; then
  echo "==> Creating .env.local from .env.local.example"
  cp .env.local.example .env.local
fi

echo "==> Frontend setup complete. Run: bash scripts/run_frontend.sh"
