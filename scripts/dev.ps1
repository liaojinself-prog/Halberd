# 开发环境一键脚本（Windows PowerShell）
# 用法: powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".venv")) {
    Write-Host "==> creating venv" -ForegroundColor Cyan
    python -m venv .venv
}

$py = ".\.venv\Scripts\python.exe"
Write-Host "==> installing deps" -ForegroundColor Cyan
& $py -m pip install --upgrade pip -q
& $py -m pip install -e ".[dev]" -q

Write-Host "==> generating synthetic data" -ForegroundColor Cyan
& $py -m halberd gen-data --days 1200 --out data\synth.csv

Write-Host "==> running tests" -ForegroundColor Cyan
& $py -m pytest -q

Write-Host "==> demo backtest" -ForegroundColor Cyan
& $py -m halberd backtest --config configs\example.yaml

Write-Host "done." -ForegroundColor Green
