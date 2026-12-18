# TrueScholar — One-Command Startup Script (Windows PowerShell)
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  TrueScholar AI Reliability Verification Engine" -ForegroundColor Cyan
Write-Host "  Team Pacers | HackWithAMYPO 2026 Grand Finale" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "`n[1/2] Starting FastAPI Verification Engine on http://127.0.0.1:8001 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001"

Write-Host "[2/2] Starting React Explainability Dashboard on http://127.0.0.1:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\dashboard'; npm.cmd run dev"

Write-Host "`nBoth services launched! Open http://127.0.0.1:5173 in your browser." -ForegroundColor Yellow
Write-Host "API Docs (Swagger): http://127.0.0.1:8001/docs" -ForegroundColor Yellow
