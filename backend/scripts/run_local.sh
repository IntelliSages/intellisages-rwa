#!/usr/bin/env bash
# Start the whole app locally: Postgres, the API on :8000, and the frontend on :3000.
# From the repo root:  bash backend/scripts/run_local.sh      (Ctrl+C stops both)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT/backend"

sudo service postgresql start >/dev/null 2>&1 || true
set -a; source .env; set +a
[ -f "$ROOT/.venv/bin/activate" ] && source "$ROOT/.venv/bin/activate"

HOST="$(echo "$DATABASE_URL" | sed -E 's#.*@([^/:?]+).*#\1#')"
if [[ "$HOST" != "localhost" && "$HOST" != "127.0.0.1" ]]; then
  echo "DATABASE_URL points at $HOST, not this machine. Fix backend/.env first, or you would run against production." >&2
  exit 1
fi

pkill -f "uvicorn app.main" 2>/dev/null || true
fuser -k 8000/tcp 2>/dev/null || true
sleep 1
python -m alembic -c alembic.ini upgrade head 2>&1 | tail -1
python -m uvicorn app.main:app --port 8000 >/tmp/rwa-api.log 2>&1 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT
for i in $(seq 1 30); do curl -fs http://127.0.0.1:8000/healthz >/dev/null 2>&1 && break; sleep 1; done
curl -fs http://127.0.0.1:8000/healthz >/dev/null || { echo "API did not start. See /tmp/rwa-api.log" >&2; exit 1; }
echo "API ready: $(curl -s 'http://127.0.0.1:8000/api/v1/catalogue/tokenized-products?limit=1' | python3 -c 'import sys,json; print(json.load(sys.stdin)["total"])') products"
echo "Open http://localhost:3000/tokenized-rwa-screener"

cd "$ROOT"
RWA_API_BASE_URL=http://127.0.0.1:8000 npm run dev
