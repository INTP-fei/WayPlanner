$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$databaseDir = Join-Path $projectRoot 'database'
$mysqldPath = (Get-Command mysqld -ErrorAction Stop).Source
$mysqlBase = Split-Path -Parent (Split-Path -Parent $mysqldPath)
if (-not (Test-Path -LiteralPath (Join-Path $databaseDir 'mysql-data/mysql'))) {
    Push-Location -LiteralPath $databaseDir
    try { & $mysqldPath --no-defaults "--basedir=$mysqlBase" --datadir=./mysql-data --initialize-insecure --console; if ($LASTEXITCODE -ne 0) {throw 'MySQL initialize failed'} } finally {Pop-Location}
}
# Relative datadir avoids MySQL's Windows non-ASCII absolute path startup issue.
Push-Location -LiteralPath $databaseDir
try { & $mysqldPath --no-defaults "--basedir=$mysqlBase" --datadir=./mysql-data --port=3307 --bind-address=127.0.0.1 --mysqlx=0 --console } finally {Pop-Location}
