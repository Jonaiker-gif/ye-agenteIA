#!/usr/bin/env bash
set -euo pipefail
python -m uvicorn backend.app:app --host 127.0.0.1 --port 7777 &
backend_pid=$!
node agent-ui/server.js &
frontend_pid=$!
trap 'kill "$backend_pid" "$frontend_pid" 2>/dev/null || true' EXIT INT TERM
set +e
wait -n "$backend_pid" "$frontend_pid"
status=$?
exit "$status"
