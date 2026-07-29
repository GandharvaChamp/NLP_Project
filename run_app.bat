@echo off
title Hinglish Ticket Router Services

echo ===================================================
echo Starting Hinglish Ticket Router Services
echo ===================================================

:: 1. Start FastAPI Backend API
echo [1/2] Launching FastAPI Backend...
if exist ".venv\Scripts\activate.bat" (
    start "FastAPI Backend (Port 8000)" cmd /k "call .venv\Scripts\activate.bat && uvicorn api:app --reload --port 8000"
) else (
    start "FastAPI Backend (Port 8000)" cmd /k "uvicorn api:app --reload --port 8000"
)

:: 2. Start React Frontend
echo [2/2] Launching React Frontend...
if exist "frontend" (
    start "React Frontend (Port 5173)" cmd /k "cd frontend && npm run dev"
) else (
    echo [ERROR] "frontend" directory not found!
)

echo ===================================================
echo Both services launched in separate windows!
echo - Close the opened terminal windows to stop services.
echo ===================================================
pause
