# Python environment for the labs (Windows PowerShell). Install Python 3.12 from python.org first
# (tick "Add python.exe to PATH"). Run:  powershell -ExecutionPolicy Bypass -File setup_python_env.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..\06_python_labs")
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:LLM_PROVIDER = "mock"
& .\.venv\Scripts\python.exe -m pytest -q tests
Write-Host "Ready. Activate with: 06_python_labs\.venv\Scripts\Activate.ps1"
