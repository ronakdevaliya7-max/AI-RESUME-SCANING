@echo off
echo ===================================================
echo Starting AI Resume Screening Project...
echo ===================================================

:: Start backend FastAPI
echo [1/2] Launching Backend Server on http://localhost:8000 ...
start "Backend API (FastAPI)" cmd /k "cd Hackathon\backend && ..\..\.venv\Scripts\python -m uvicorn main:app --reload"

:: Wait a moment for backend to initialize
timeout /t 2 /nobreak >nul

:: Start frontend React/Vite (which will auto-open browser)
echo [2/2] Launching Frontend Server and opening browser...
start "Frontend Dev (Vite)" cmd /k "cd Hackathon\frontend && npm run dev"

echo Project is starting up! Check the new windows for logs.
