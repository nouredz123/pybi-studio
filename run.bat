@echo off
cd /d %~dp0
python -m pip install -q -r backend\requirements.txt
if not exist frontend\node_modules (cd frontend && call npm install --no-audit --no-fund && cd ..)
start "PyBI API" cmd /k "cd backend && python -m uvicorn main:app --port 8000"
cd frontend && call npm run build && call npm run start
