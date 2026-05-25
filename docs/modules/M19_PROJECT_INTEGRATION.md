# M19 - Integracion De Elementos

## Objetivo

Consolidar en una sola evaluacion el estado de muro, losa y tapa.

## Archivos

- `src/core/project_report.py`
- `src/interfaces/api/app.py` (`POST /project/evaluate`)
- `src/interfaces/web/static/index.html` (boton proyecto)
- `src/interfaces/web/static/app.js` (llamada integrada)

## Salida integrada

- `status_global` de proyecto.
- `criteria` por modulo (`muro`, `losa`, `tapa`).
- `steel_proxy` (suma preliminar de As requerida).
- `modules` con reportes detallados por elemento.

## Estado

Completado.

