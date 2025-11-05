@echo off
REM Start script for Accounting AI Backend
REM Run this from the project root directory

echo Starting Accounting AI Backend...
echo.
echo Activating virtual environment from backend/.venv...
call backend\.venv\Scripts\activate.bat

echo.
echo Starting uvicorn server...
python -m uvicorn backend.main:app --reload

