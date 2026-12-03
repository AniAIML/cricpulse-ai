@echo off
echo Starting CricPulse AI Backend (port 8010) and Web Frontend (port 3000)...
start "CricPulse Backend" cmd /k "cd /d %~dp0..\backend && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8010"
start "CricPulse Web" cmd /k "cd /d %~dp0..\apps\web && npm run dev"
