#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

if [ ! -d ".venv" ]; then
  python -m venv .venv
fi
source .venv/bin/activate

pip install -e . fastapi uvicorn langsmith pyyaml

if [ -f ".env" ]; then
  export $(grep -E '^[A-Za-z_][A-Za-z0-9_]*=' .env | xargs)
fi

HOST="${BACKEND_HOST:-127.0.0.1}"
PORT="${BACKEND_PORT:-8000}"

# 启动前端 dev server（后台）
cd examples/stock_agent/admin-ui
pnpm dev --host 127.0.0.1 --port 5173 &
ADMIN_PID=$!

# 后端占住主进程
cd "$REPO_DIR"
echo "Backend:  http://$HOST:$PORT"
echo "Admin UI: http://127.0.0.1:5173"
trap "kill $ADMIN_PID" EXIT
exec uvicorn examples.stock_agent.server:app --host "$HOST" --port "$PORT"