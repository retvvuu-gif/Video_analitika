$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\frontend"

if (-not (Test-Path "node_modules")) {
    Write-Host "Устанавливаю зависимости Frontend..."
    npm.cmd install
}

Write-Host "Запуск Frontend (Nuxt 4 SPA) на http://localhost:3000"
npm.cmd run dev
