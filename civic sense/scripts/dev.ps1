$Root = Split-Path -Parent $PSScriptRoot
Write-Host "Starting CivicPulse AI Service (8001), Backend (8000), and Frontend (5173)..."

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\ai_service'; uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\backend'; uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; npm run dev"
