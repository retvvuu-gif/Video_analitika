$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\backend"

if (-not (Test-Path ".venv\Scripts\uvicorn.exe")) {
    Write-Host "Создаю виртуальное окружение и ставлю зависимости..."
    python -m venv .venv
    .\.venv\Scripts\pip.exe install -r requirements.txt
}

Write-Host "Запуск Backend API на http://localhost:8000 (документация: http://localhost:8000/docs)"
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
