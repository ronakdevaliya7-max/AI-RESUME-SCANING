Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Starting AI Resume Screening Project..." -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

# Start backend FastAPI in a new window
Write-Host "[1/2] Launching Backend Server on http://localhost:8000..." -ForegroundColor Yellow
Start-Process cmd -ArgumentList "/k cd Hackathon\backend && ..\..\.venv\Scripts\python -m uvicorn main:app --reload" -WindowStyle Normal

# Wait 2 seconds for backend to start up
Start-Sleep -Seconds 2

# Start frontend React/Vite in a new window (which will auto-open browser)
Write-Host "[2/2] Launching Frontend Server and opening browser..." -ForegroundColor Yellow
Start-Process cmd -ArgumentList "/k cd Hackathon\frontend && npm run dev" -WindowStyle Normal

Write-Host "Project is starting up! Monitor the new terminal windows for logs." -ForegroundColor Green
