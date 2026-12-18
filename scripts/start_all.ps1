# TrueScholar Unified (PS2 + PS7) — One-Command Startup Script (Windows PowerShell)
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "  TrueScholar Unified Platform (PS2 + PS7)" -ForegroundColor Cyan
Write-Host "  Team Pacers | HackWithAMYPO 2026 Grand Finale" -ForegroundColor Cyan
Write-Host "=========================================================" -ForegroundColor Cyan

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "`n[1/3] Starting PS2 AI Reliability Verifier (Sneha) on http://127.0.0.1:8001 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001"

Write-Host "[2/3] Starting PS7 Local RAG & Portal Backend (Harshini) on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; .\.venv\Scripts\python.exe -m uvicorn ps7_backend.main:app --host 127.0.0.1 --port 8000"

Write-Host "[3/3] Starting Unified React Trust Dashboard on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\dashboard'; npm.cmd run dev"

Write-Host "`nAll 3 services launched!" -ForegroundColor Yellow
Write-Host "  Unified App (UI):     http://localhost:5173" -ForegroundColor White
Write-Host "  PS2 Verifier Swagger: http://127.0.0.1:8001/docs" -ForegroundColor White
Write-Host "  PS7 RAG Swagger:      http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "`nDemo Logins:" -ForegroundColor Yellow
Write-Host "  Student: student@truescholar.edu / student123" -ForegroundColor White
Write-Host "  Faculty: faculty@truescholar.edu / faculty123" -ForegroundColor White
Write-Host "  Admin:   admin@truescholar.edu   / admin123" -ForegroundColor White
