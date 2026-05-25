param(
  [string]$OutDir = "artifacts/qa"
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $python)) {
  throw "No se encontro .venv en $root. Crea el entorno primero."
}

$env:PYTHONPATH = "src"
$outPath = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $outPath | Out-Null

function Invoke-Step {
  param([string]$Name, [string[]]$Command)
  Write-Host "[QA] $Name..."
  & $Command[0] $Command[1..($Command.Length-1)]
  if ($LASTEXITCODE -ne 0) {
    throw "Paso QA fallo: $Name (exit $LASTEXITCODE)"
  }
}

Invoke-Step "Ruff" @($python, "-m", "ruff", "check", "src", "tests")
Invoke-Step "Black --check" @($python, "-m", "black", "--check", "src", "tests")
Invoke-Step "Mypy" @($python, "-m", "mypy", "src")
Invoke-Step "Pytest" @($python, "-m", "pytest", "tests", "-q")

$jsonOut = Join-Path $outPath "wall_report.json"
$pdfOut = Join-Path $outPath "wall_report.pdf"

Write-Host "[QA] Generando reporte ejemplo..."
& $python -m interfaces.cli.run_wall_case --out $jsonOut --pdf-out $pdfOut --has-lateral-fill --has-waterstop --norm ACI_BASE
if ($LASTEXITCODE -ne 0) {
  throw "Paso QA fallo: generacion de reporte ejemplo (exit $LASTEXITCODE)"
}

Write-Host "[QA] OK"
Write-Host "JSON: $jsonOut"
Write-Host "PDF : $pdfOut"
