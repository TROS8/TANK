# M10 - PDF Exporter

## Objetivo

Generar un PDF tecnico legible a partir del reporte consolidado (`M05`) sin recalcular ingenieria.

## Archivos

- `src/wall/reporting/pdf_exporter.py`
- `src/interfaces/cli/run_wall_case.py` (`--pdf-out`)
- `tests/integration/test_wall_pdf_exporter.py`
- `tests/integration/test_cli_run_wall_case.py`

## Contenido PDF (MVP)

- Estado global y por criterio.
- Demanda gobernante (`M` y `V`).
- Armado adoptado por cara.
- Recomendaciones tecnicas.
- Fecha de generacion.

## Uso CLI

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m interfaces.cli.run_wall_case --out wall_report.json --pdf-out wall_report.pdf --has-lateral-fill --has-waterstop
```

## Estado

Completado para salida PDF tecnica base.

