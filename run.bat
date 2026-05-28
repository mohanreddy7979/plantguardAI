@echo off
echo ==============================================================
echo   Starting AI Plant Disease Detection Backend Server...
echo ==============================================================
echo.
uvicorn backend.app.main:app --reload
pause
