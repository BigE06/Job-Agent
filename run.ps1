# Run dev or smoke quickly on Windows
param([ValidateSet("dev","smoke")][string]$task = "dev")

if ($task -eq "dev") {
  Write-Host "Starting API on :8000 (CTRL+C to stop)..." -ForegroundColor Cyan
  if (Test-Path .\.venv\Scripts\activate.ps1) { . .\.venv\Scripts\activate.ps1 }
  $env:APP_DEBUG = "1"
  uvicorn app.main:app --reload --port 8000
}

if ($task -eq "smoke") {
  if (Test-Path .\.venv\Scripts\activate.ps1) { . .\.venv\Scripts\activate.ps1 }
  .\tools\smoke.ps1
}
