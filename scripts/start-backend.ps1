$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath (Join-Path $projectRoot 'backend')
try { & (Join-Path $projectRoot '.venv/Scripts/python.exe') -u run.py } finally {Pop-Location}
