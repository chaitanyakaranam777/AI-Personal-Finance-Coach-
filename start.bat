@echo off
echo ===================================
echo    FinCoach AI - Starting Up
echo ===================================
echo.

echo [1/2] Starting Backend (FastAPI)...
start "FinCoach Backend" cmd /k "cd /d %~dp0backend && pip install -r requirements.txt && python -m uvicorn app.main:app --reload --port 8000"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Frontend (React/Vite)...
start "FinCoach Frontend" cmd /k "cd /d %~dp0frontend && npm install && npm run dev"

echo.
echo ===================================
echo  Backend:  http://localhost:8000
echo  Frontend: http://localhost:5173
echo ===================================
echo.
echo To seed database with dataset:
echo   cd backend
echo   python seed_data.py your@email.com yourpassword
echo.
pause
