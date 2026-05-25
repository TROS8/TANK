# M06 - CLI Step

## Objetivo

Proveer una interfaz de linea de comandos que ejecute el flujo completo `M01 -> M05` y exporte JSON.

## Archivo

- `src/interfaces/cli/run_wall_case.py`

## Ejecucion

```powershell
.\.venv\Scripts\python.exe -m interfaces.cli.run_wall_case --out wall_report.json --has-lateral-fill --has-waterstop
```

## Parametros clave

- `--out`
- `--wall-height`
- `--water-max`
- `--water-min`
- `--panel-length`
- `--thickness`
- `--fc`
- `--fy`
- `--cover-inner`
- `--cover-outer`
- `--ext-gwt`
- `--surcharge`
- `--has-lateral-fill`
- `--has-waterstop`
- `--joint-type`
- `--top-support`
- `--exposure`

## Salida

- Archivo JSON con reporte tecnico completo.
- Resumen en consola con estado global y por criterio.

