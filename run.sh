#!/usr/bin/env bash
# Starts the Python API (port 8000) and the Next.js interface (port 3000).
set -e
cd "$(dirname "$0")"
python3 -m pip install -q -r backend/requirements.txt
(cd frontend && [ -d node_modules ] || npm install --no-audit --no-fund)
(cd backend && python3 -m uvicorn main:app --port 8000) &
API=$!
trap "kill $API 2>/dev/null" EXIT
cd frontend && npm run build && npm run start
