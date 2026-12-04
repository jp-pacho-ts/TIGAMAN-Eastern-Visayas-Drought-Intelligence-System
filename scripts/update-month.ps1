# Monthly update: new CHIRPS/ONI months -> SPI-3 (frozen calibration) -> database -> forecasts.
# Safe to run any day; it adds only months that are published and not stored yet.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\update-month.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$bundle = Join-Path $root "services\api\models\tigaman-v1"
$csv = Join-Path $root "ml\data\updates\latest.csv"
if (Test-Path $csv) { Remove-Item $csv }

Push-Location (Join-Path $root "ml")
try {
    uv run --no-project -q -p 3.12 --with-requirements requirements-update.txt python -m src.update --bundle $bundle --out $csv
    if ($LASTEXITCODE -ne 0) { throw "ml update failed ($LASTEXITCODE)" }
} finally { Pop-Location }

if (-not (Test-Path $csv)) { Write-Output "Nothing new to load."; exit 0 }

Push-Location (Join-Path $root "services\api")
try {
    $env:DISABLE_SQLALCHEMY_CEXT = "1"
    uv run python -m app.load_ml_data --update $csv
    if ($LASTEXITCODE -ne 0) { throw "database update failed ($LASTEXITCODE)" }
} finally { Pop-Location }
