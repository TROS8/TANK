$ErrorActionPreference = "Stop"

Write-Host "Running Ruff..."
& .\.venv\Scripts\python.exe -m ruff check src tests

Write-Host "Running Black (check)..."
& .\.venv\Scripts\python.exe -m black --check src tests

Write-Host "Running MyPy..."
& .\.venv\Scripts\python.exe -m mypy src

Write-Host "Running Pytest..."
& .\.venv\Scripts\python.exe -m pytest

Write-Host "QA pipeline completed."

