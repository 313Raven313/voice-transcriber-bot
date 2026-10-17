param([switch]$Test, [switch]$Migrate)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12 (64-bit) from python.org, then retry.' }
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$hash = (Get-FileHash 'requirements.txt' -Algorithm SHA256).Hash
$stamp = '.venv\requirements.sha256'
if (-not (Test-Path $stamp) -or (Get-Content $stamp -Raw).Trim() -ne $hash) {
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Check internet access.' }
    Set-Content $stamp $hash
}
if ($Test) {
    & $python -m unittest discover -s tests -v
    exit $LASTEXITCODE
}
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
# Import the old settings automatically from a project folder selected by the user.
& $python setup_env.py
if ($LASTEXITCODE -ne 0) { throw 'Configuration cancelled or invalid.' }
if ($Migrate) {
    & $python -m alembic upgrade head
    exit $LASTEXITCODE
}
& $python run.py
if ($LASTEXITCODE -ne 0) { throw 'Bot stopped with an error. See the message above.' }
