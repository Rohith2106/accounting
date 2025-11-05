# Start script for Accounting AI Backend (PowerShell)
# Run this from the project root directory

Write-Host "Starting Accounting AI Backend..." -ForegroundColor Green
Write-Host ""
Write-Host "Activating virtual environment from backend/.venv..." -ForegroundColor Yellow

& "backend\.venv\Scripts\Activate.ps1"

Write-Host ""
Write-Host "Starting uvicorn server..." -ForegroundColor Yellow
python -m uvicorn backend.main:app --reload

