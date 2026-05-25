# M12 - QA Pipeline

## Objetivo

Unificar en un solo comando la verificacion diaria del proyecto.

## Archivos

- `scripts/qa.ps1`
- `scripts/qa.py`

## Que ejecuta

1. `ruff check src tests`
2. `black --check src tests`
3. `mypy src`
4. `pytest tests -q`
5. Generacion de reporte ejemplo JSON+PDF via CLI

## Uso recomendado (Windows)

```powershell
.\scripts\qa.ps1
```

## Uso alterno (Python)

```powershell
.\.venv\Scripts\python.exe .\scripts\qa.py
```

## Salidas

- `artifacts/qa/wall_report.json`
- `artifacts/qa/wall_report.pdf`

## Estado

Completado.

